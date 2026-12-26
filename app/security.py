import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import LoginSession, User, now


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 300_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt, digest = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 300_000).hex()
        return hmac.compare_digest(digest, candidate)
    except (ValueError, TypeError):
        return False


def token_digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: Session, user: User):
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(digest=token_digest(token), user_id=user.id, expires_at=now() + timedelta(hours=8)))
    db.commit()
    return token


bearer = HTTPBearer(auto_error=False)


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)):
    if credentials is None:
        raise HTTPException(401, "Login required")
    login = db.get(LoginSession, token_digest(credentials.credentials))
    if not login:
        raise HTTPException(401, "Invalid session")
    expiration = login.expires_at
    if expiration.tzinfo is None:
        expiration = expiration.replace(tzinfo=now().tzinfo)
    if expiration <= now():
        raise HTTPException(401, "Session expired")
    user = db.get(User, login.user_id)
    if not user:
        raise HTTPException(401, "User not found")
    return user


def require_role(user: User, *roles: str):
    if user.role not in roles:
        raise HTTPException(403, "This action is not allowed for your role")
