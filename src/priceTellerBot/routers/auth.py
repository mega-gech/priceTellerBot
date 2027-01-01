"""Login and authenticated identity endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from priceTellerBot.db import get_db
from priceTellerBot.dependencies.auth import get_current_user
from priceTellerBot.models import User
from priceTellerBot.schemas.auth import CurrentUser, LoginRequest, TokenResponse
from priceTellerBot.services.auth import LOGIN_ROLES, authenticate, create_access_token

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/login", response_model=TokenResponse, summary="Log in as an administrator, reporter, or customer")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = authenticate(db, payload.email, payload.password)
    if user is None or user.role not in LOGIN_ROLES:
        raise HTTPException(401, detail={"code":"invalid_credentials", "message":"Email or password is incorrect"}, headers={"WWW-Authenticate":"Bearer"})
    token, expires_in = create_access_token(user)
    return TokenResponse(access_token=token, expires_in=expires_in)

@router.get("/me", response_model=CurrentUser, summary="Get the authenticated administrator")
def current_user(user: User = Depends(get_current_user)) -> User:
    return user
