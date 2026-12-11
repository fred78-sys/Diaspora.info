from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from app.worker.celery_app import celery_app
from app.database import SessionLocal
from app.models import Source, CollectionRun, RawCollectedItem, Story, StorySource
from app.collectors.rss import fetch_feed
from app.config import settings
import secrets

@celery_app.task(name="app.worker.tasks.collect_one_source", autoretry_for=(Exception,),
                 retry_backoff=True, retry_backoff_max=900, retry_jitter=True, max_retries=4)
def collect_one_source(source_id: int):
    import redis
    lock_client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=3, socket_timeout=3)
    lock_key = f"diaspora:source:{source_id}:collection-lock"
    lock_token = secrets.token_urlsafe(24)
    if not lock_client.set(lock_key, lock_token, nx=True, ex=120):
        lock_client.close()
        return {"source_id": source_id, "status": "already_running"}
    db = None
    run = None
    try:
        db = SessionLocal()
        source = db.get(Source, source_id)
        if not source or not source.active or source.verification_status != "approved" or source.source_type not in {"rss", "atom"}:
            return {"source_id": source_id, "status": "skipped"}
        run = CollectionRun(source_id=source.id, status="running")
        source.last_attempt_at = datetime.now(timezone.utc)
        db.add(run); db.commit(); db.refresh(run)
        items = fetch_feed(source.url)
        new_count = 0
        for item in items:
            exists = db.scalar(select(RawCollectedItem).where(
                RawCollectedItem.source_id == source.id,
                RawCollectedItem.content_fingerprint == item["fingerprint"]))
            if exists:
                continue
            permitted_summary = item["summary"] if source.reuse_permissions in {"licensed_excerpt", "licensed_full_text"} else None
            raw = RawCollectedItem(source_id=source.id, external_id=item["external_id"],
                canonical_url=item["canonical_url"], content_fingerprint=item["fingerprint"],
                title=item["title"], summary=permitted_summary, published_at=item["published_at"])
            db.add(raw); db.flush()
            # A collected item is a lead, never a published article. Only metadata and
            # short feed descriptions are stored; editors must review and write/approve copy.
            slug = f"lead-{raw.id}-{item['fingerprint'][:10]}"
            story = Story(slug=slug, headline=item["title"], summary=permitted_summary or
                "Editorial summary pending. Review the original source before publication.",
                status="needs_verification", content_type="news", requires_human_review=True)
            db.add(story); db.flush()
            db.add(StorySource(story_id=story.id, source_id=source.id,
                source_url=item["canonical_url"], relationship_type="discovery_link", independent=False))
            new_count += 1
        source.last_success_at = datetime.now(timezone.utc)
        source.last_error = None
        run.status = "succeeded"; run.discovered_count = len(items); run.new_count = new_count
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        return {"source_id": source_id, "status": "succeeded", "discovered": len(items), "new": new_count}
    except Exception as exc:
        if db is None:
            raise
        db.rollback()
        source = db.get(Source, source_id)
        safe_error = str(exc)
        if source and source.url:
            safe_error = safe_error.replace(source.url, f"{source.name} feed")
        if source:
            source.last_error = safe_error[:1500]
            db.commit()
        if run:
            run.status = "failed"; run.error_message = safe_error[:1500]
            run.finished_at = datetime.now(timezone.utc); db.commit()
        raise
    finally:
        if db is not None:
            db.close()
        try:
            lock_client.eval("if redis.call('get', KEYS[1]) == ARGV[1] then return redis.call('del', KEYS[1]) else return 0 end", 1, lock_key, lock_token)
        except redis.RedisError:
            pass
        finally:
            lock_client.close()

@celery_app.task(name="app.worker.tasks.collect_enabled_sources")
def collect_enabled_sources():
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        sources = db.scalars(select(Source).where(Source.active.is_(True),
            Source.verification_status == "approved", Source.source_type.in_(["rss", "atom"]))).all()
        ids = []
        for source in sources:
            last_attempt = source.last_attempt_at or source.last_success_at
            if last_attempt and last_attempt.tzinfo is None:
                last_attempt = last_attempt.replace(tzinfo=timezone.utc)
            if last_attempt is None or last_attempt <= now - timedelta(minutes=source.collection_interval_minutes):
                ids.append(source.id)
    finally:
        db.close()
    for source_id in ids:
        collect_one_source.delay(source_id)
    return {"queued_sources": len(ids)}
