from httpx import AsyncClient


async def test_health(client: AsyncClient):
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_ready(client: AsyncClient):
    resp = await client.get("/api/health/ready")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ready"


async def test_root(client: AsyncClient):
    resp = await client.get("/")
    assert resp.status_code == 200
    assert resp.json()["name"] == "HireLoop API"
