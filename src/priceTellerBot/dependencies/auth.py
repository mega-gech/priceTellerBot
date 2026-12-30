"""Authentication and role authorization dependencies."""
from collections.abc import Callable
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from priceTellerBot.db import get_db
from priceTellerBot.models import User
from priceTellerBot.services.auth import ADMIN_ROLES, decode_access_token

bearer = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, detail={"code":"authentication_required", "message":"A bearer access token is required"}, headers={"WWW-Authenticate":"Bearer"})
    user_id = decode_access_token(credentials.credentials)
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(401, detail={"code":"invalid_token", "message":"Token user is unavailable"}, headers={"WWW-Authenticate":"Bearer"})
    return user

def require_roles(*roles: str) -> Callable:
    allowed = frozenset(roles)
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(403, detail={"code":"insufficient_permissions", "message":"Your role cannot access this resource"})
        return user
    return dependency

require_admin = require_roles(*ADMIN_ROLES)
