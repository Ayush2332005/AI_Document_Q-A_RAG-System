"""tests/api/test_auth_endpoints.py — Integration tests for /auth routes."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_register_success(client, sample_user_payload):
    resp = await client.post("/api/v1/auth/register", json=sample_user_payload)
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client, sample_user_payload):
    await client.post("/api/v1/auth/register", json=sample_user_payload)
    resp = await client.post("/api/v1/auth/register", json=sample_user_payload)
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_login_success(client, sample_user_payload):
    await client.post("/api/v1/auth/register", json=sample_user_payload)
    resp = await client.post("/api/v1/auth/login", json={
        "email": sample_user_payload["email"],
        "password": sample_user_payload["password"],
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client, sample_user_payload):
    await client.post("/api/v1/auth/register", json=sample_user_payload)
    resp = await client.post("/api/v1/auth/login", json={
        "email": sample_user_payload["email"],
        "password": "WrongPass999",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me_authenticated(client, sample_user_payload):
    reg = await client.post("/api/v1/auth/register", json=sample_user_payload)
    token = reg.json()["access_token"]
    resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == sample_user_payload["email"]


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401
