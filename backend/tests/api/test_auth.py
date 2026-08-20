"""
Authentication API tests.

Covers:
- Registration: success, duplicate email, short password, invalid email, email normalisation
- Login: success, wrong password, non-existent user
- /me: success, missing token, invalid token
"""
import pytest
from httpx import AsyncClient


# ── Registration ──────────────────────────────────────────────────────

async def test_register_success(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "alice@example.com",
        "password": "securepass123",
        "full_name": "Alice Smith",
    })
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["full_name"] == "Alice Smith"
    assert data["role"] == "analyst"
    assert data["is_active"] is True
    assert "id" in data
    assert "password" not in data
    assert "password_hash" not in data


async def test_register_duplicate_email(async_client: AsyncClient):
    payload = {
        "email": "dup@example.com",
        "password": "securepass123",
        "full_name": "User",
    }
    r1 = await async_client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code == 201
    r2 = await async_client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 422
    assert "already exists" in r2.json()["message"]


async def test_register_password_too_short(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "short@example.com",
        "password": "abc",           # < 8 chars
        "full_name": "User",
    })
    assert response.status_code == 422


async def test_register_invalid_email(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "not-an-email",
        "password": "securepass123",
        "full_name": "User",
    })
    assert response.status_code == 422


async def test_register_normalises_email_to_lowercase(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "UPPER@Example.COM",
        "password": "securepass123",
        "full_name": "User",
    })
    assert response.status_code == 201
    assert response.json()["email"] == "upper@example.com"


async def test_register_empty_full_name_rejected(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/register", json={
        "email": "noname@example.com",
        "password": "securepass123",
        "full_name": "",
    })
    assert response.status_code == 422


# ── Login ─────────────────────────────────────────────────────────────

async def _register_and_login(client: AsyncClient, email: str, password: str):
    """Helper: register a user and return the login response."""
    await client.post("/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Test User",
    })
    return await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": password,
    })


async def test_login_success(async_client: AsyncClient):
    response = await _register_and_login(
        async_client, "login@example.com", "securepass123"
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "login@example.com"
    assert "password" not in data["user"]
    assert "password_hash" not in data["user"]


async def test_login_wrong_password(async_client: AsyncClient):
    await async_client.post("/api/v1/auth/register", json={
        "email": "wrongpw@example.com",
        "password": "correctpassword",
        "full_name": "User",
    })
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "wrongpw@example.com",
        "password": "wrongpassword",
    })
    assert response.status_code == 401


async def test_login_nonexistent_email(async_client: AsyncClient):
    response = await async_client.post("/api/v1/auth/login", json={
        "email": "nobody@example.com",
        "password": "securepass123",
    })
    assert response.status_code == 401


async def test_login_error_message_does_not_reveal_email_validity(async_client: AsyncClient):
    """Both wrong email and wrong password must return the same message."""
    r_bad_email = await async_client.post("/api/v1/auth/login", json={
        "email": "nosuchuser@example.com",
        "password": "securepass123",
    })
    await async_client.post("/api/v1/auth/register", json={
        "email": "exists@example.com",
        "password": "securepass123",
        "full_name": "User",
    })
    r_bad_pass = await async_client.post("/api/v1/auth/login", json={
        "email": "exists@example.com",
        "password": "wrongpassword",
    })
    assert r_bad_email.json()["message"] == r_bad_pass.json()["message"]


# ── /me ───────────────────────────────────────────────────────────────

async def test_get_me_success(async_client: AsyncClient):
    login_resp = await _register_and_login(
        async_client, "me@example.com", "securepass123"
    )
    token = login_resp.json()["access_token"]

    response = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["email"] == "me@example.com"
    assert data["full_name"] == "Test User"
    assert "password_hash" not in data


async def test_get_me_without_token(async_client: AsyncClient):
    response = await async_client.get("/api/v1/auth/me")
    assert response.status_code == 401


async def test_get_me_with_invalid_token(async_client: AsyncClient):
    response = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer this.is.not.a.valid.jwt"},
    )
    assert response.status_code == 401


async def test_get_me_with_malformed_header(async_client: AsyncClient):
    response = await async_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "notbearer tokenvalue"},
    )
    assert response.status_code == 401
