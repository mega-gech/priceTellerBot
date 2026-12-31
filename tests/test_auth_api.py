from datetime import datetime, timedelta, timezone
import secrets
import jwt
from fastapi.testclient import TestClient
from priceTellerBot.config import get_settings
from priceTellerBot.db import get_db
from priceTellerBot.main import app
from priceTellerBot.models import User
from priceTellerBot.services.auth import hash_password

def override_session(session):
    def provide():
        yield session
    return provide

def setup_client(session, monkeypatch, role="admin"):
    settings = get_settings()
    monkeypatch.setattr(settings, "jwt_secret_key", secrets.token_urlsafe(32))
    monkeypatch.setattr(settings, "access_token_expire_minutes", 10)
    user = User(display_name="Test Admin", email="admin@example.test", password_hash=hash_password("correct horse battery"), role=role, is_admin=role in {"admin", "super_admin"}, is_active=True)
    session.add(user); session.commit()
    app.dependency_overrides[get_db] = override_session(session)
    return TestClient(app), user

def teardown_client():
    app.dependency_overrides.clear()

def test_successful_admin_login_and_current_user(session, monkeypatch):
    client, user = setup_client(session, monkeypatch)
    try:
        response = client.post("/api/v1/auth/login", json={"email":user.email,"password":"correct horse battery"})
        assert response.status_code == 200
        token = response.json()["access_token"]
        assert response.json()["token_type"] == "bearer"
        me = client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {token}"})
        assert me.status_code == 200 and me.json()["role"] == "admin"
        assert client.get("/api/v1/categories", headers={"Authorization":f"Bearer {token}"}).status_code == 200
    finally:
        teardown_client()

def test_incorrect_password_and_customer_cannot_login(session, monkeypatch):
    client, user = setup_client(session, monkeypatch)
    try:
        assert client.post("/api/v1/auth/login", json={"email":user.email,"password":"wrong"}).status_code == 401
        user.role = "customer"; session.commit()
        assert client.post("/api/v1/auth/login", json={"email":user.email,"password":"correct horse battery"}).status_code == 401
    finally:
        teardown_client()

def test_expired_and_invalid_access_tokens_are_rejected(session, monkeypatch):
    client, user = setup_client(session, monkeypatch)
    settings = get_settings()
    expired = jwt.encode({"sub":str(user.id),"type":"access","iat":datetime.now(timezone.utc)-timedelta(hours=1),"exp":datetime.now(timezone.utc)-timedelta(minutes=1)}, settings.jwt_secret_key, algorithm="HS256")
    try:
        for token in (expired, "not-a-jwt"):
            assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {token}"}).status_code == 401
    finally:
        teardown_client()

def test_valid_token_with_insufficient_role_is_forbidden(session, monkeypatch):
    client, user = setup_client(session, monkeypatch, role="market_reporter")
    try:
        # Reporter roles can authenticate, but have no access to the administrator catalog.
        token_response = client.post("/api/v1/auth/login", json={"email":user.email,"password":"correct horse battery"})
        assert token_response.status_code == 200
        token = token_response.json()["access_token"]
        assert client.get("/api/v1/auth/me", headers={"Authorization":f"Bearer {token}"}).status_code == 200
        assert client.get("/api/v1/categories", headers={"Authorization":f"Bearer {token}"}).status_code == 403
    finally:
        teardown_client()
