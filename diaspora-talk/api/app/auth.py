import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from pwdlib import PasswordHash
from app.config import settings
from app.database import get_db
from app.models import User, UserSession

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))
SESSION_COOKIE = "diaspora_session"
SESSION_HOURS = 12

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hash.verify(password, stored_hash)
    except Exception:
        return False

def create_password_hash(password: str) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    return password_hash.hash(password)

def create_session(response: Response, user: User, db: Session) -> str:
    raw_token = secrets.token_urlsafe(48)
    csrf = secrets.token_urlsafe(32)
    session = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        csrf_token=csrf,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS),
    )
    db.add(session)
    db.commit()
    response.set_cookie(
        SESSION_COOKIE, raw_token, httponly=True, secure=settings.app_env.lower() == "production",
        samesite="lax", max_age=SESSION_HOURS * 3600, path="/"
    )
    response.headers["X-CSRF-Token"] = csrf
    return csrf

def current_session(request: Request, db: Session = Depends(get_db)):
    raw = request.cookies.get(SESSION_COOKIE)
    if not raw:
        raise HTTPException(status_code=401, detail="Authentication required.")
    session = db.query(UserSession).filter(
        UserSession.token_hash == hash_token(raw),
        UserSession.revoked_at.is_(None),
        UserSession.expires_at > datetime.now(timezone.utc)
    ).first()
    if not session:
        raise HTTPException(status_code=401, detail="Session expired or invalid.")
    user = db.get(User, session.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account is inactive.")
    return session, user

def require_roles(*allowed: str):
    def dependency(auth=Depends(current_session)):
        session, user = auth
        if not user.role or user.role.name not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient permissions.")
        return session, user
    return dependency

def require_csrf(request: Request, auth=Depends(current_session)):
    session, user = auth
    supplied = request.headers.get("X-CSRF-Token", "")
    if not secrets.compare_digest(supplied, session.csrf_token):
        raise HTTPException(status_code=403, detail="CSRF validation failed.")
    return session, user
