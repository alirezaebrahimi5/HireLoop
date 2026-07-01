from httpx import AsyncClient

REG = {"name": "Dana", "email": "dana@example.com", "password": "password123"}


async def test_login_returns_access_and_refresh(anon_client: AsyncClient):
    await anon_client.post("/api/auth/register", json=REG)
    r = await anon_client.post(
        "/api/auth/login", json={"email": REG["email"], "password": REG["password"]}
    )
    body = r.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


async def test_refresh_issues_new_access_token(anon_client: AsyncClient):
    reg = (await anon_client.post("/api/auth/register", json=REG)).json()
    refreshed = await anon_client.post(
        "/api/auth/refresh", json={"refresh_token": reg["refresh_token"]}
    )
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]
    me = await anon_client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"})
    assert me.status_code == 200


async def test_access_token_not_accepted_as_refresh(anon_client: AsyncClient):
    reg = (await anon_client.post("/api/auth/register", json=REG)).json()
    bad = await anon_client.post(
        "/api/auth/refresh", json={"refresh_token": reg["access_token"]}
    )
    assert bad.status_code == 401


async def test_refresh_token_not_accepted_as_access(anon_client: AsyncClient):
    reg = (await anon_client.post("/api/auth/register", json=REG)).json()
    bad = await anon_client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {reg['refresh_token']}"}
    )
    assert bad.status_code == 401


async def test_auth_rate_limited(anon_client: AsyncClient):
    # Default limit is 10/min per IP; the 11th attempt should be throttled.
    statuses = []
    for _ in range(12):
        resp = await anon_client.post(
            "/api/auth/login", json={"email": "nobody@example.com", "password": "x"}
        )
        statuses.append(resp.status_code)
    assert 429 in statuses


async def test_request_id_header_present(anon_client: AsyncClient):
    resp = await anon_client.get("/api/health")
    assert resp.headers.get("X-Request-ID")
