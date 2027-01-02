"""Password hashing and short lived JWT access token operations."""
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from priceTellerBot.config import get_settings
from priceTellerBot.models import User

password_hasher = PasswordHasher()
ADMIN_ROLES = frozenset({"super_admin", "admin"})
LOGIN_ROLES = ADMIN_ROLES | {"market_reporter", "customer"}
KNOWN_ROLES = LOGIN_ROLES | {"customer"}

def hash_password(password: str) -> str:
    return password_hasher.hash(password)

def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        return password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False

def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or user.role not in KNOWN_ROLES or not verify_password(password, user.password_hash):
        return None
    return user

def create_access_token(user: User) -> tuple[str, int]:
    settings = get_settings()
    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY must be configured before issuing access tokens")
    seconds = settings.access_token_expire_minutes * 60
    now = datetime.now(timezone.utc)
    token = jwt.encode({"sub": str(user.id), "role": user.role, "type": "access", "iat": now, "exp": now + timedelta(seconds=seconds)}, settings.jwt_secret_key, algorithm="HS256")
    return token, seconds

def decode_access_token(token: str) -> int:
    secret = get_settings().jwt_secret_key
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured before validating access tokens")
    try:
        claims = jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp", "iat", "type"]})
        if claims.get("type") != "access":
            raise jwt.InvalidTokenError("Wrong token type")
        return int(claims["sub"])
    except (jwt.PyJWTError, ValueError, TypeError) as exc:
        raise HTTPException(status_code=401, detail={"code":"invalid_token", "message":"Access token is invalid or expired"}, headers={"WWW-Authenticate":"Bearer"}) from exc
