from httpx import AsyncClient

REG = {"name": "Dana", "email": "dana@example.com", "password": "password123"}


async def test_register_and_login(anon_client: AsyncClient):
    r = await anon_client.post("/api/auth/register", json=REG)
    assert r.status_code == 201
    assert r.json()["access_token"]

    dup = await anon_client.post("/api/auth/register", json=REG)
    assert dup.status_code == 409

    ok = await anon_client.post(
        "/api/auth/login", json={"email": REG["email"], "password": REG["password"]}
    )
    assert ok.status_code == 200
    token = ok.json()["access_token"]

    bad = await anon_client.post(
        "/api/auth/login", json={"email": REG["email"], "password": "wrong"}
    )
    assert bad.status_code == 401

    me = await anon_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == REG["email"]


async def test_protected_route_requires_auth(anon_client: AsyncClient):
    assert (await anon_client.get("/api/jobs")).status_code == 401
    assert (await anon_client.post("/api/jobs", json={})).status_code == 401
    assert (await anon_client.get("/api/auth/me")).status_code == 401


async def test_invalid_token_rejected(anon_client: AsyncClient):
    r = await anon_client.get("/api/jobs", headers={"Authorization": "Bearer not-a-token"})
    assert r.status_code == 401
