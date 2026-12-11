from app.collectors.rss import canonicalize_url, fingerprint, validate_public_feed_url
import pytest

def test_canonical_url_drops_tracking_parameters():
    assert canonicalize_url("https://news.example/story/?utm_source=x&ref=home") == "https://news.example/story?ref=home"

def test_fingerprint_is_deterministic():
    assert fingerprint("A headline", "https://news.example/a") == fingerprint("A headline", "https://news.example/a")
    assert fingerprint("A headline", "https://news.example/a") != fingerprint("Another headline", "https://news.example/a")

def test_rejects_non_https_feed_urls():
    with pytest.raises(ValueError):
        validate_public_feed_url("http://example.com/feed.xml")

def test_rejects_localhost():
    with pytest.raises(ValueError):
        validate_public_feed_url("https://localhost/feed.xml")
