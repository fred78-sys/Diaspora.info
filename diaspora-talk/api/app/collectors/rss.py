"""Permission-conscious RSS/Atom collector. Stores feed metadata, not full articles."""
from __future__ import annotations
import hashlib, ipaddress, socket
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse
import feedparser
import httpx
from app.config import settings

USER_AGENT = settings.rss_user_agent

def validate_public_feed_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Only public HTTPS feed URLs are accepted.")
    host = parsed.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"}:
        raise ValueError("Localhost feed URLs are not allowed.")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)}
    except socket.gaierror as exc:
        raise ValueError("Feed hostname could not be resolved.") from exc
    if not addresses or any(not ipaddress.ip_address(addr).is_global for addr in addresses):
        raise ValueError("Feed host must resolve exclusively to public IP addresses.")

def canonicalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    # Drop common tracking parameters while retaining the source's canonical path.
    from urllib.parse import parse_qsl, urlencode
    query = [(k,v) for k,v in parse_qsl(parsed.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid", "mc_cid", "mc_eid"}]
    return urlunparse((parsed.scheme.lower(), parsed.netloc.lower(), parsed.path.rstrip("/"), "", urlencode(query), ""))

def fingerprint(title: str, url: str) -> str:
    normalized = " ".join(title.casefold().split()) + "|" + canonicalize_url(url)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

def parse_date(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed", "created_parsed"):
        value = entry.get(key)
        if value:
            import calendar
            return datetime.fromtimestamp(calendar.timegm(value), tz=timezone.utc)
    return None

def fetch_feed(url: str) -> list[dict]:
    validate_public_feed_url(url)
    with httpx.Client(timeout=15, follow_redirects=False, trust_env=False, headers={"User-Agent": USER_AGENT}) as client:
        chunks: list[bytes] = []
        total_bytes = 0
        with client.stream("GET", url) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                total_bytes += len(chunk)
                if total_bytes > 3_000_000:
                    raise ValueError("Feed response exceeds the 3 MB safety limit.")
                chunks.append(chunk)
        parsed = feedparser.parse(b"".join(chunks))
    items = []
    for entry in parsed.entries[:100]:
        link = entry.get("link")
        title = " ".join(str(entry.get("title", "")).split())
        if not link or not title:
            continue
        parsed_link = urlparse(str(link))
        if parsed_link.scheme.lower() != "https" or not parsed_link.hostname or parsed_link.username or parsed_link.password:
            continue
        try:
            if not ipaddress.ip_address(parsed_link.hostname).is_global:
                continue
        except ValueError:
            pass
        canonical = canonicalize_url(str(link))
        # Keep short feed-provided descriptions only; never fetch full publisher pages.
        description = entry.get("summary", "")
        import re
        description = re.sub(r"<[^>]+>", " ", str(description))
        description = " ".join(description.split())[:1200]
        items.append({"external_id": str(entry.get("id", ""))[:500] or None,
                      "canonical_url": canonical, "title": title[:500],
                      "summary": description or None, "published_at": parse_date(entry),
                      "fingerprint": fingerprint(title, canonical)})
    return items
