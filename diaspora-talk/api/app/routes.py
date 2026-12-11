from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Literal
from functools import lru_cache
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, HttpUrl, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import (User, Source, Story, EditorialDecision, AuditLog, Category,
                        CollectionRun, NewsletterSubscriber, StorySource, County, StoryRevision)
from app.auth import (verify_password, create_session, current_session, require_roles,
                      require_csrf, SESSION_COOKIE, DUMMY_PASSWORD_HASH)
from app.config import settings

router = APIRouter()
EDITORIAL_ROLES = {"administrator", "managing_editor", "editor"}
MANAGEMENT_ROLES = {"administrator", "managing_editor"}
REVIEW_STATUSES = {"discovered", "needs_verification", "awaiting_review", "approved"}
PENDING_STATUSES = REVIEW_STATUSES - {"approved"}

class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)

class SourceInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    url: HttpUrl
    source_type: Literal["rss", "atom", "manual"] = "rss"
    trust_classification: Literal["unreviewed", "established", "official", "community"] = "unreviewed"
    reuse_permissions: Literal["metadata_only", "licensed_excerpt", "licensed_full_text", "link_only"] = "metadata_only"
    attribution_requirements: str | None = Field(default=None, max_length=2000)
    terms_url: HttpUrl | None = None
    permission_evidence_url: HttpUrl | None = None
    collection_interval_minutes: int = Field(default=60, ge=15, le=10080)

class StorySourceInput(BaseModel):
    source_id: int
    source_url: HttpUrl
    relationship_type: Literal["primary", "corroborating", "background", "discovery_link"] = "primary"
    independent: bool = False

class DecisionInput(BaseModel):
    decision: str
    reason: str = Field(min_length=5, max_length=3000)
    public_notice: str | None = Field(default=None, max_length=1000)

class StoryInput(BaseModel):
    headline: str = Field(min_length=8, max_length=300)
    summary: str = Field(min_length=20, max_length=5000)
    body: str | None = Field(default=None, max_length=100000)
    slug: str | None = Field(default=None, max_length=240)
    content_type: Literal["news", "breaking", "entertainment", "celebrity", "opinion", "explainer", "sports"] = "news"
    category_id: int | None = None
    county_id: int | None = None
    is_high_impact: bool = False

class StoryEditInput(StoryInput):
    change_reason: str = Field(min_length=5, max_length=2000)

class NewsletterInput(BaseModel):
    email: EmailStr
    consent: bool

class NewsletterTokenInput(BaseModel):
    token: str = Field(min_length=32, max_length=200)

class AIAssistInput(BaseModel):
    task: str = Field(pattern="^(summary|headline|social)$")
    source_text: str = Field(min_length=40, max_length=20000)


def _role(user: User) -> str:
    return user.role.name if user.role else ""


def _snapshot_story(db: Session, story: Story, editor: User, reason: str) -> None:
    db.add(StoryRevision(story_id=story.id, editor_id=editor.id,
        headline=story.headline, summary=story.summary, body=story.body,
        status=story.status, content_type=story.content_type,
        category_id=story.category_id, county_id=story.county_id,
        is_high_impact=story.is_high_impact, correction_note=story.correction_note,
        change_reason=reason))

def _story_json(x: Story) -> dict:
    return {"id": x.id, "slug": x.slug, "headline": x.headline, "summary": x.summary,
            "body": x.body, "status": x.status, "content_type": x.content_type,
            "is_high_impact": x.is_high_impact, "requires_human_review": x.requires_human_review,
            "published_at": x.published_at.isoformat() if x.published_at else None,
            "created_at": x.created_at.isoformat() if x.created_at else None,
            "category_id": x.category_id, "category": x.category.name if x.category else None,
            "county_id": x.county_id, "county": x.county.name if x.county else None,
            "correction_note": x.correction_note,
            "corrected_at": x.corrected_at.isoformat() if x.corrected_at else None,
            "retraction_note": x.retraction_note,
            "retracted_at": x.retracted_at.isoformat() if x.retracted_at else None,
            "sources": [{"id": link.id, "source_id": link.source_id, "name": link.source.name,
                         "url": link.source_url, "relationship_type": link.relationship_type,
                         "independent": link.independent} for link in x.source_links]}


def _login_rate_key(request) -> str:
    client_ip = request.client.host if request.client else "unknown"
    digest = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()
    return f"diaspora:login:ip:{digest}"

@lru_cache(maxsize=1)
def _login_rate_store():
    import redis
    return redis.Redis.from_url(settings.redis_url, socket_connect_timeout=2, socket_timeout=2)

def _enforce_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    store = None
    try:
        store = _login_rate_store()
        count = store.incr(key)
        if count == 1:
            store.expire(key, window_seconds)
        if count > limit:
            raise HTTPException(status_code=429, detail="Too many requests. Try again later.",
                                headers={"Retry-After": str(window_seconds)})
    except HTTPException:
        raise
    except Exception as exc:
        if settings.app_env.lower() == "production":
            raise HTTPException(status_code=503, detail="This service is temporarily unavailable.") from exc

@router.post("/auth/login")
def login(payload: LoginInput, request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        rate_store = _login_rate_store()
        rate_key = _login_rate_key(request)
        attempts = int(rate_store.get(rate_key) or 0)
        if attempts >= settings.login_rate_limit:
            raise HTTPException(status_code=429, detail="Too many sign-in attempts. Try again later.", headers={"Retry-After": str(settings.login_rate_window_seconds)})
    except HTTPException:
        raise
    except Exception as exc:
        if settings.app_env.lower() == "production":
            raise HTTPException(status_code=503, detail="Sign-in is temporarily unavailable.") from exc
        rate_store = None
        rate_key = ""
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    password_ok = verify_password(payload.password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if not user or not user.is_active or not password_ok:
        if rate_store is not None:
            try:
                attempts = rate_store.incr(rate_key)
                if attempts == 1:
                    rate_store.expire(rate_key, settings.login_rate_window_seconds)
            except Exception:
                if settings.app_env.lower() == "production":
                    raise HTTPException(status_code=503, detail="Sign-in is temporarily unavailable.")
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if rate_store is not None:
        try:
            rate_store.delete(rate_key)
        except Exception as exc:
            if settings.app_env.lower() == "production":
                raise HTTPException(status_code=503, detail="Sign-in is temporarily unavailable.") from exc
    csrf = create_session(response, user, db)
    return {"user": {"id": user.id, "email": user.email, "display_name": user.display_name,
                     "role": _role(user)}, "csrf_token": csrf}

@router.get("/auth/me")
def me(auth=Depends(current_session)):
    session, user = auth
    return {"id": user.id, "email": user.email, "display_name": user.display_name,
            "role": _role(user), "csrf_token": session.csrf_token}

@router.post("/auth/logout")
def logout(response: Response, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    session, _ = auth
    session.revoked_at = datetime.now(timezone.utc)
    db.add(session)
    db.commit()
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True,
                           secure=settings.app_env.lower() == "production", samesite="lax")
    return {"status": "signed_out"}

@router.get("/admin/overview")
def overview(auth=Depends(require_roles(*EDITORIAL_ROLES)), db: Session = Depends(get_db)):
    return {
        "stories_total": db.scalar(select(func.count(Story.id))) or 0,
        "published": db.scalar(select(func.count(Story.id)).where(Story.status == "published")) or 0,
        "pending_review": db.scalar(select(func.count(Story.id)).where(Story.status.in_(list(REVIEW_STATUSES - {"approved"})))) or 0,
        "active_sources": db.scalar(select(func.count(Source.id)).where(Source.active.is_(True))) or 0,
        "collection_failures": db.scalar(select(func.count(CollectionRun.id)).where(CollectionRun.status == "failed", CollectionRun.started_at >= datetime.now(timezone.utc)-timedelta(days=1))) or 0,
    }

@router.get("/admin/sources")
def list_sources(auth=Depends(require_roles(*EDITORIAL_ROLES)), db: Session = Depends(get_db)):
    rows = db.scalars(select(Source).order_by(Source.name)).all()
    return {"items": [{"id": x.id, "name": x.name, "url": x.url, "source_type": x.source_type,
        "trust_classification": x.trust_classification, "verification_status": x.verification_status,
        "reuse_permissions": x.reuse_permissions, "attribution_requirements": x.attribution_requirements,
        "terms_url": x.terms_url, "permission_evidence_url": x.permission_evidence_url,
        "active": x.active, "collection_interval_minutes": x.collection_interval_minutes,
        "last_success_at": x.last_success_at.isoformat() if x.last_success_at else None,
        "last_attempt_at": x.last_attempt_at.isoformat() if x.last_attempt_at else None,
        "last_error": x.last_error} for x in rows]}

@router.post("/admin/sources", status_code=201)
def create_source(payload: SourceInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    if payload.source_type not in {"rss", "atom", "manual"}:
        raise HTTPException(status_code=422, detail="Unsupported source type.")
    url = str(payload.url)
    if db.scalar(select(Source.id).where(Source.url == url)):
        raise HTTPException(status_code=409, detail="This feed URL is already registered.")
    if payload.terms_url and (payload.terms_url.scheme != "https" or payload.terms_url.username or payload.terms_url.password):
        raise HTTPException(status_code=422, detail="Publisher terms URL must use HTTPS and contain no embedded credentials.")
    if payload.permission_evidence_url and (payload.permission_evidence_url.scheme != "https" or payload.permission_evidence_url.username or payload.permission_evidence_url.password):
        raise HTTPException(status_code=422, detail="Permission evidence URL must use HTTPS and contain no embedded credentials.")
    try:
        from app.collectors.rss import validate_public_feed_url
        validate_public_feed_url(url)
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    source_data = payload.model_dump(exclude={"url", "active"})
    for field in ("terms_url", "permission_evidence_url"):
        if source_data.get(field) is not None:
            source_data[field] = str(source_data[field])
    source = Source(**source_data, url=url, active=False, verification_status="pending")
    db.add(source); db.flush()
    db.add(AuditLog(actor_id=user.id, action="source.created", resource_type="source",
                    resource_id=str(source.id), details=f"Created source {source.name}"))
    db.commit(); db.refresh(source)
    return {"id": source.id, "name": source.name, "active": source.active}

@router.patch("/admin/sources/{source_id}/active")
def set_source_active(source_id: int, active: bool, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found.")
    if active and source.verification_status != "approved":
        raise HTTPException(status_code=409, detail="Approve the source before activating collection.")
    if active and source.source_type == "manual":
        raise HTTPException(status_code=409, detail="Manual source records are references only and cannot be collected.")
    source.active = active
    db.add(AuditLog(actor_id=user.id, action="source.activated" if active else "source.paused",
                    resource_type="source", resource_id=str(source.id)))
    db.commit()
    return {"id": source.id, "active": source.active}

@router.patch("/admin/sources/{source_id}/verification")
def verify_source(source_id: int, status: str, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only administrators and managing editors can approve sources.")
    if status not in {"approved", "rejected", "pending"}:
        raise HTTPException(status_code=422, detail="Unsupported source verification status.")
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found.")
    if status == "approved":
        if not source.terms_url:
            raise HTTPException(status_code=422, detail="Record the publisher terms URL before approving this source.")
        if source.reuse_permissions in {"licensed_excerpt", "licensed_full_text"} and not source.permission_evidence_url:
            raise HTTPException(status_code=422, detail="Record permission evidence before approving licensed reuse.")
    source.verification_status = status
    if status != "approved":
        source.active = False
    db.add(AuditLog(actor_id=user.id, action=f"source.{status}", resource_type="source", resource_id=str(source.id)))
    db.commit()
    return {"id": source.id, "verification_status": source.verification_status, "active": source.active}

@router.get("/admin/collection-runs")
def collection_runs(limit: int = 30, auth=Depends(require_roles(*EDITORIAL_ROLES)), db: Session = Depends(get_db)):
    rows = db.scalars(select(CollectionRun).order_by(CollectionRun.started_at.desc()).limit(min(max(limit, 1), 100))).all()
    return {"items": [{"id": r.id, "source_id": r.source_id, "status": r.status,
        "discovered_count": r.discovered_count, "new_count": r.new_count,
        "error_message": r.error_message, "started_at": r.started_at.isoformat(),
        "finished_at": r.finished_at.isoformat() if r.finished_at else None} for r in rows]}

@router.get("/admin/stories")
def review_queue(status_filter: str = "pending", auth=Depends(require_roles(*EDITORIAL_ROLES)), db: Session = Depends(get_db)):
    query = select(Story).options(joinedload(Story.category), joinedload(Story.source_links).joinedload(StorySource.source))
    if status_filter == "pending":
        query = query.where(Story.status.in_(list(PENDING_STATUSES)))
    elif status_filter != "all":
        query = query.where(Story.status == status_filter)
    rows = db.scalars(query.order_by(Story.created_at.desc()).limit(150)).unique().all()
    return {"items": [_story_json(x) for x in rows]}

@router.post("/admin/stories", status_code=201)
def create_story(payload: StoryInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can create stories.")
    if payload.category_id and not db.get(Category, payload.category_id):
        raise HTTPException(status_code=422, detail="Unknown category.")
    if payload.county_id and not db.get(County, payload.county_id):
        raise HTTPException(status_code=422, detail="Unknown county.")
    import re, unicodedata
    raw_slug = unicodedata.normalize("NFKD", payload.slug or payload.headline).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "-", raw_slug).strip("-")[:220] or f"story-{int(datetime.now().timestamp())}"
    slug = base; suffix = 2
    while db.scalar(select(Story.id).where(Story.slug == slug)):
        slug = f"{base[:225]}-{suffix}"; suffix += 1
    story = Story(slug=slug, headline=payload.headline, summary=payload.summary,
        body=payload.body, content_type=payload.content_type, category_id=payload.category_id,
        is_high_impact=payload.is_high_impact, county_id=payload.county_id,
        requires_human_review=True, status="awaiting_review")
    db.add(story); db.flush()
    db.add(AuditLog(actor_id=user.id, action="story.created", resource_type="story", resource_id=str(story.id)))
    db.commit(); db.refresh(story)
    return _story_json(story)

@router.patch("/admin/stories/{story_id}")
def update_story(story_id: int, payload: StoryEditInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can edit stories.")
    story = db.get(Story, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found.")
    if story.status in {"published", "retracted"}:
        raise HTTPException(status_code=409, detail="Published or retracted stories cannot be edited as drafts.")
    if payload.category_id and not db.get(Category, payload.category_id):
        raise HTTPException(status_code=422, detail="Unknown category.")
    if payload.county_id and not db.get(County, payload.county_id):
        raise HTTPException(status_code=422, detail="Unknown county.")
    _snapshot_story(db, story, user, payload.change_reason)
    for field in ("headline", "summary", "body", "content_type", "category_id", "county_id", "is_high_impact"):
        setattr(story, field, getattr(payload, field))
    story.requires_human_review = True
    story.status = "awaiting_review"
    db.add(AuditLog(actor_id=user.id, action="story.edited", resource_type="story", resource_id=str(story.id), details=payload.change_reason))
    db.commit(); db.refresh(story)
    return _story_json(story)

@router.post("/admin/stories/{story_id}/sources", status_code=201)
def attach_story_source(story_id: int, payload: StorySourceInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can attach story sources.")
    story = db.get(Story, story_id)
    source = db.get(Source, payload.source_id)
    if not story or story.status == "retracted":
        raise HTTPException(status_code=404, detail="Story not found or no longer editable.")
    if story.status == "published" and _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only managing editors can change sources on published stories.")
    if not source:
        raise HTTPException(status_code=404, detail="Registered source not found.")
    if source.verification_status != "approved":
        raise HTTPException(status_code=409, detail="Approve the source record before attaching it to a story.")
    source_url = str(payload.source_url)
    if payload.source_url.scheme != "https" or payload.source_url.username or payload.source_url.password:
        raise HTTPException(status_code=422, detail="Story source links must use HTTPS and contain no embedded credentials.")
    if db.scalar(select(StorySource.id).where(StorySource.story_id == story.id, StorySource.source_url == source_url)):
        raise HTTPException(status_code=409, detail="This source link is already attached to the story.")
    link = StorySource(story_id=story.id, source_id=source.id, source_url=source_url,
                       relationship_type=payload.relationship_type, independent=payload.independent)
    db.add(link)
    db.add(AuditLog(actor_id=user.id, action="story.source_attached", resource_type="story", resource_id=str(story.id), details=f"Source {source.id}: {payload.relationship_type}"))
    db.commit(); db.refresh(link)
    return {"id": link.id, "source_id": source.id, "name": source.name, "url": link.source_url,
            "relationship_type": link.relationship_type, "independent": link.independent}

@router.delete("/admin/stories/{story_id}/sources/{link_id}")
def detach_story_source(story_id: int, link_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can detach story sources.")
    story = db.get(Story, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found.")
    if story.status == "published" and _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only managing editors can change attribution on published stories.")
    link = db.scalar(select(StorySource).where(StorySource.id == link_id, StorySource.story_id == story_id))
    if not link:
        raise HTTPException(status_code=404, detail="Story source link not found.")
    db.add(AuditLog(actor_id=user.id, action="story.source_detached", resource_type="story", resource_id=str(story_id), details=f"Source link {link.id}"))
    db.delete(link); db.commit()
    return {"status": "removed"}

@router.post("/admin/stories/{story_id}/decision")
def decide_story(story_id: int, payload: DecisionInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can decide stories.")
    story = db.get(Story, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found.")
    if story.status == "retracted":
        raise HTTPException(status_code=409, detail="Retracted stories cannot receive further editorial decisions.")
    if payload.decision not in {"approve", "reject", "needs_verification", "retract"}:
        raise HTTPException(status_code=422, detail="Unsupported editorial decision.")
    if payload.decision == "retract" and _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only administrators and managing editors can retract published stories.")
    if story.status == "published" and payload.decision != "retract":
        raise HTTPException(status_code=409, detail="Published stories must use the correction or retraction workflow.")
    if payload.decision == "retract":
        if story.status != "published":
            raise HTTPException(status_code=409, detail="Only published stories can be retracted.")
        _snapshot_story(db, story, user, payload.reason)
        story.retraction_note = payload.public_notice or "The newsroom has withdrawn this story following editorial review."
        story.retracted_at = datetime.now(timezone.utc)
    story.status = {"approve": "approved", "reject": "rejected", "needs_verification": "needs_verification", "retract": "retracted"}[payload.decision]
    db.add(EditorialDecision(story_id=story.id, editor_id=user.id, decision=payload.decision, reason=payload.reason))
    db.add(AuditLog(actor_id=user.id, action=f"story.{payload.decision}", resource_type="story", resource_id=str(story.id), details=payload.reason))
    db.commit()
    return {"id": story.id, "status": story.status}

@router.post("/admin/stories/{story_id}/correction")
def correct_published_story(story_id: int, payload: StoryEditInput, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only administrators and managing editors can correct published stories.")
    story = db.get(Story, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found.")
    if story.status != "published":
        raise HTTPException(status_code=409, detail="Only published stories can receive a public correction.")
    if payload.category_id and not db.get(Category, payload.category_id):
        raise HTTPException(status_code=422, detail="Unknown category.")
    if payload.county_id and not db.get(County, payload.county_id):
        raise HTTPException(status_code=422, detail="Unknown county.")
    _snapshot_story(db, story, user, payload.change_reason)
    for field in ("headline", "summary", "body", "content_type", "category_id", "county_id", "is_high_impact"):
        setattr(story, field, getattr(payload, field))
    story.correction_note = payload.change_reason
    story.corrected_at = datetime.now(timezone.utc)
    db.add(AuditLog(actor_id=user.id, action="story.corrected", resource_type="story", resource_id=str(story.id), details=payload.change_reason))
    db.commit(); db.refresh(story)
    return _story_json(story)

@router.get("/admin/stories/{story_id}/revisions")
def story_revisions(story_id: int, auth=Depends(require_roles(*EDITORIAL_ROLES)), db: Session = Depends(get_db)):
    if not db.get(Story, story_id):
        raise HTTPException(status_code=404, detail="Story not found.")
    rows = db.scalars(select(StoryRevision).where(StoryRevision.story_id == story_id).order_by(StoryRevision.created_at.desc())).all()
    return {"items": [{"id": r.id, "headline": r.headline, "summary": r.summary,
        "body": r.body, "status": r.status, "change_reason": r.change_reason,
        "created_at": r.created_at.isoformat()} for r in rows]}

@router.post("/admin/stories/{story_id}/publish")
def publish_story(story_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only administrators or managing editors can publish.")
    story = db.get(Story, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found.")
    if story.status != "approved":
        raise HTTPException(status_code=409, detail="Story must be approved before publication.")
    latest_decision = db.scalar(select(EditorialDecision).where(EditorialDecision.story_id == story.id).order_by(EditorialDecision.created_at.desc(), EditorialDecision.id.desc()).limit(1))
    if not latest_decision or latest_decision.decision != "approve":
        raise HTTPException(status_code=409, detail="The latest editorial decision must be approval.")
    story.status = "published"; story.published_at = datetime.now(timezone.utc)
    db.add(AuditLog(actor_id=user.id, action="story.published", resource_type="story", resource_id=str(story.id)))
    db.commit()
    return {"id": story.id, "status": story.status, "published_at": story.published_at.isoformat()}

@router.post("/admin/sources/{source_id}/collect")
def trigger_source_collection(source_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if _role(user) not in MANAGEMENT_ROLES:
        raise HTTPException(status_code=403, detail="Only administrators and managing editors can trigger collection.")
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found.")
    if not source.active or source.verification_status != "approved":
        raise HTTPException(status_code=409, detail="Source must be approved and active before collecting.")
    from app.worker.tasks import collect_one_source
    task = collect_one_source.delay(source_id)
    return {"queued": True, "task_id": task.id, "source_id": source_id}

@router.get("/articles")
def public_articles(page: int = 1, page_size: int = 20, category: str | None = None, county: str | None = None, content_type: str | None = None, db: Session = Depends(get_db)):
    page = max(1, page); page_size = min(max(1, page_size), 50)
    query = select(Story).options(joinedload(Story.category), joinedload(Story.county)).where(Story.status == "published")
    if category:
        query = query.join(Story.category).where(Category.slug == category)
    if county:
        query = query.join(Story.county).where(County.slug == county)
    if content_type:
        query = query.where(Story.content_type == content_type)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(Story.published_at.desc()).offset((page-1)*page_size).limit(page_size)).unique().all()
    return {"items": [{"id": x.id, "slug": x.slug, "headline": x.headline, "summary": x.summary,
        "content_type": x.content_type, "published_at": x.published_at.isoformat() if x.published_at else None,
        "category": x.category.name if x.category else None,
        "county": x.county.name if x.county else None} for x in rows], "page": page, "page_size": page_size, "total": total}

@router.get("/articles/{slug}")
def public_article(slug: str, db: Session = Depends(get_db)):
    story = db.scalar(select(Story).options(joinedload(Story.category), joinedload(Story.county), joinedload(Story.source_links).joinedload(StorySource.source)).where(Story.slug == slug))
    if story and story.status == "retracted":
        raise HTTPException(status_code=410, detail={"message": "This story has been retracted by the newsroom.", "reason": story.retraction_note})
    if not story or story.status != "published":
        raise HTTPException(status_code=404, detail="Article not found.")
    source_rows = story.source_links
    return {"id": story.id, "slug": story.slug, "headline": story.headline, "summary": story.summary,
        "body": story.body, "content_type": story.content_type,
        "published_at": story.published_at.isoformat() if story.published_at else None,
        "category": story.category.name if story.category else None,
        "county": story.county.name if story.county else None,
        "correction_note": story.correction_note,
        "corrected_at": story.corrected_at.isoformat() if story.corrected_at else None,
        "sources": [{"id": link.id, "source_id": link.source_id, "name": link.source.name,
                     "url": link.source_url, "relationship_type": link.relationship_type,
                     "independent": link.independent,
                     "attribution_requirements": link.source.attribution_requirements}
                    for link in source_rows]}

@router.get("/trending")
def trending_articles(limit: int = 8, db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=7)
    rows = db.scalars(select(Story).options(joinedload(Story.category)).where(
        Story.status == "published", Story.published_at >= since).order_by(Story.published_at.desc()).limit(min(max(limit, 1), 20))).unique().all()
    return {"items": [{"id": x.id, "slug": x.slug, "headline": x.headline, "summary": x.summary,
        "content_type": x.content_type, "category": x.category.name if x.category else None,
        "published_at": x.published_at.isoformat() if x.published_at else None} for x in rows],
        "basis": "Recent publication within the last seven days; not a measure of verified audience traffic."}

@router.get("/search")
def search_articles(q: str, page: int = 1, page_size: int = 20, db: Session = Depends(get_db)):
    term = " ".join(q.split())[:160]
    if len(term) < 2:
        raise HTTPException(status_code=422, detail="Search query must contain at least two characters.")
    page = max(1, page); page_size = min(max(1, page_size), 50); pattern = f"%{term}%"
    base = select(Story).where(Story.status == "published", or_(Story.headline.ilike(pattern), Story.summary.ilike(pattern), Story.body.ilike(pattern)))
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(Story.published_at.desc()).offset((page-1)*page_size).limit(page_size)).all()
    return {"query": term, "items": [{"id": x.id, "slug": x.slug, "headline": x.headline,
        "summary": x.summary, "content_type": x.content_type,
        "published_at": x.published_at.isoformat() if x.published_at else None} for x in rows], "page": page, "page_size": page_size, "total": total}

@router.get("/categories")
def public_categories(db: Session = Depends(get_db)):
    rows = db.scalars(select(Category).order_by(Category.name)).all()
    return {"items": [{"id": x.id, "name": x.name, "slug": x.slug, "description": x.description} for x in rows]}

@router.get("/counties")
def public_counties(db: Session = Depends(get_db)):
    rows = db.scalars(select(County).order_by(County.name)).all()
    return {"items": [{"id": x.id, "name": x.name, "slug": x.slug} for x in rows]}

@router.post("/admin/ai/assist")
def ai_assist(payload: AIAssistInput, auth=Depends(require_csrf)):
    _, user = auth
    if _role(user) not in EDITORIAL_ROLES:
        raise HTTPException(status_code=403, detail="Only editorial staff can use AI assistance.")
    from app.services.ai import get_ai_provider, AIUnavailable
    try:
        suggestion = get_ai_provider().suggest(task=payload.task, source_text=payload.source_text)
    except AIUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"output": suggestion.output, "provider": suggestion.provider, "notice": suggestion.notice,
            "verified": False, "publishable": False}

@router.post("/newsletter/subscribe", status_code=202)
def newsletter_subscribe(payload: NewsletterInput, request: Request, db: Session = Depends(get_db)):
    if not payload.consent:
        raise HTTPException(status_code=422, detail="Explicit newsletter consent is required.")
    client_ip = request.client.host if request.client else "unknown"
    ip_hash = hashlib.sha256(client_ip.encode("utf-8")).hexdigest()
    email_hash = hashlib.sha256(payload.email.lower().encode("utf-8")).hexdigest()
    _enforce_rate_limit(f"diaspora:newsletter:ip:{ip_hash}", settings.newsletter_ip_limit, settings.newsletter_rate_window_seconds)
    _enforce_rate_limit(f"diaspora:newsletter:email:{email_hash}", settings.newsletter_email_limit, settings.newsletter_rate_window_seconds)
    from app.services.email import SMTPEmailProvider, EmailUnavailable
    if not settings.smtp_host or not settings.smtp_from_email:
        raise HTTPException(status_code=503, detail="Newsletter confirmation email is not configured yet.")
    email = payload.email.lower()
    existing = db.scalar(select(NewsletterSubscriber).where(NewsletterSubscriber.email == email))
    if existing and existing.verified and not existing.unsubscribed:
        return {"status": "already_subscribed", "message": "This address is already subscribed."}
    token = secrets.token_urlsafe(40)
    unsubscribe_token = secrets.token_urlsafe(40)
    now = datetime.now(timezone.utc)
    if not existing:
        existing = NewsletterSubscriber(email=email, verified=False, unsubscribed=False)
        db.add(existing)
    existing.verified = False
    existing.unsubscribed = False
    existing.confirmation_token_hash = hashlib.sha256(token.encode()).hexdigest()
    existing.confirmation_expires_at = now + timedelta(hours=24)
    existing.unsubscribe_token_hash = hashlib.sha256(unsubscribe_token.encode()).hexdigest()
    existing.verified_at = None
    existing.consented_at = now
    existing.unsubscribed_at = None
    db.commit()
    confirmation_url = f"{settings.public_site_url.rstrip('/')}/newsletter/confirm?token={token}"
    unsubscribe_url = f"{settings.public_site_url.rstrip('/')}/newsletter/unsubscribe?token={unsubscribe_token}"
    try:
        SMTPEmailProvider().send(recipient=email, subject="Confirm your Diaspora Talk newsletter subscription",
            text_body=f"Confirm your subscription within 24 hours: {confirmation_url}\n\nTo opt out instead, use: {unsubscribe_url}\n\nIf you did not request this, ignore this email.")
    except EmailUnavailable as exc:
        existing.confirmation_token_hash = None
        existing.confirmation_expires_at = None
        existing.unsubscribe_token_hash = None
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "confirmation_sent", "message": "Check your inbox for a confirmation link. Your subscription is not active until you confirm."}

@router.get("/newsletter/confirm")
def confirm_newsletter(token: str, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    subscriber = db.scalar(select(NewsletterSubscriber).where(NewsletterSubscriber.confirmation_token_hash == token_hash))
    expiry = subscriber.confirmation_expires_at if subscriber else None
    if expiry and expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if not subscriber or not expiry or expiry < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="This confirmation link is invalid or expired. Please subscribe again.")
    subscriber.verified = True
    subscriber.unsubscribed = False
    subscriber.verified_at = datetime.now(timezone.utc)
    subscriber.confirmation_token_hash = None
    subscriber.confirmation_expires_at = None
    db.commit()
    return {"status": "confirmed", "message": "Your Diaspora Talk newsletter subscription is confirmed."}

@router.post("/newsletter/unsubscribe")
def unsubscribe_newsletter(payload: NewsletterTokenInput, db: Session = Depends(get_db)):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    subscriber = db.scalar(select(NewsletterSubscriber).where(NewsletterSubscriber.unsubscribe_token_hash == token_hash))
    if not subscriber:
        raise HTTPException(status_code=400, detail="This unsubscribe link is invalid.")
    subscriber.unsubscribed = True
    subscriber.unsubscribed_at = datetime.now(timezone.utc)
    subscriber.verified = False
    subscriber.unsubscribe_token_hash = None
    db.commit()
    return {"status": "unsubscribed", "message": "You have been unsubscribed from Diaspora Talk newsletter updates."}
