from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from httpx import AsyncClient

from app.config import get_settings


async def _register_user(client: AsyncClient, email: str = "alice@example.com", password: str = "SecurePass123"):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"name": "Alice Test", "email": email, "password": password},
    )
    return resp


async def test_register_login_me_and_logout(client: AsyncClient):
    reg = await _register_user(client)
    assert reg.status_code == 201
    data = reg.json()
    assert "access_token" in data
    assert data["user"]["email"] == "alice@example.com"
    assert data["user"]["preferences"]["save_scan_history"] is False

    token = data["access_token"]
    me = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Alice Test"

    # Duplicate email rejected
    dup = await _register_user(client)
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = await client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "WrongPassword1"})
    assert bad_login.status_code == 401

    # Valid login succeeds
    good_login = await client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "SecurePass123"})
    assert good_login.status_code == 200

    # Logout clears cookies and revokes refresh token
    csrf = client.cookies.get("fraudlens_csrf")
    logout_res = await client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf or ""})
    assert logout_res.status_code == 200


async def test_expired_token_rejected(client: AsyncClient):
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "user",
            "type": "access",
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=5)).timestamp()),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    res = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert res.status_code == 401


async def test_refresh_rotation_csrf_and_reuse_protection(client: AsyncClient):
    await _register_user(client, email="bob@example.com")
    old_refresh = client.cookies.get("fraudlens_refresh")
    old_csrf = client.cookies.get("fraudlens_csrf")
    assert old_refresh and old_csrf

    # Missing CSRF rejected
    no_csrf = await client.post("/api/v1/auth/refresh")
    assert no_csrf.status_code == 403

    # Valid refresh rotates token
    refreshed = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": old_csrf})
    assert refreshed.status_code == 200
    new_refresh = client.cookies.get("fraudlens_refresh")
    new_csrf = client.cookies.get("fraudlens_csrf")
    assert new_refresh and new_refresh != old_refresh

    # Replaying old refresh token fails and revokes user sessions
    client.cookies.set("fraudlens_refresh", old_refresh)
    client.cookies.set("fraudlens_csrf", new_csrf)
    replay = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": new_csrf})
    assert replay.status_code == 401

    # Even the previously valid rotated refresh token is now revoked due to reuse detection
    client.cookies.set("fraudlens_refresh", new_refresh)
    after_replay = await client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": new_csrf})
    assert after_replay.status_code == 401


async def test_account_deletion(client: AsyncClient):
    reg = await _register_user(client, email="delete_me@example.com")
    token = reg.json()["access_token"]
    del_res = await client.delete("/api/v1/auth/account", headers={"Authorization": f"Bearer {token}"})
    assert del_res.status_code == 200

    # User no longer exists
    me_after = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401
