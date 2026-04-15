"""
Auth endpoint tests: register, login, /me, logout.
"""
import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    import uuid

    email = f"newuser_{uuid.uuid4().hex[:8]}@example.com"
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "StrongPass1"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == email
    assert "id" in data
    assert "hashed_password" not in data  # never leak the hash


async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@example.com", "password": "StrongPass1"}
    await client.post("/api/auth/register", json=payload)
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 400
    assert "already registered" in resp.json()["detail"].lower()


async def test_login_success(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"email": "logintest@example.com", "password": "MyPassword8"},
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "logintest@example.com", "password": "MyPassword8"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"email": "badpass@example.com", "password": "CorrectPass1"},
    )
    resp = await client.post(
        "/api/auth/login",
        json={"email": "badpass@example.com", "password": "WrongPassword"},
    )
    assert resp.status_code == 401


async def test_me_authenticated(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert "email" in resp.json()


async def test_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


async def test_logout(client: AsyncClient, auth_headers: dict):
    resp = await client.post("/api/auth/logout", headers=auth_headers)
    assert resp.status_code == 204


async def test_short_password_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={"email": "short@example.com", "password": "abc"},
    )
    assert resp.status_code == 422  # Pydantic validation
