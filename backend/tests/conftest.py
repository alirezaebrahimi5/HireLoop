"""Pytest fixtures. Uses an isolated temp SQLite DB; runs fully offline."""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

# Configure an isolated database BEFORE any app import (engine is built at import).
_TMP_DB = Path(tempfile.gettempdir()) / "hireloop_test.db"
os.environ["HIRELOOP_DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP_DB}"
os.environ["HIRELOOP_AI_PROVIDER"] = "heuristic"
os.environ["HIRELOOP_SECRET_KEY"] = "test-secret-key-at-least-32-bytes-long-xxxx"
os.environ["HIRELOOP_PUBLIC_BASE_URL"] = "http://localhost:3000"
os.environ["HIRELOOP_AUTONOMOUS_AGENT"] = "false"
os.environ["HIRELOOP_AUTONOMOUS_AUTO_RUN"] = "false"

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def _reset_db():
    from app import models  # noqa: F401  (register tables)
    from app.core import ratelimit
    from app.db.base import Base, engine

    ratelimit.reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def anon_client() -> AsyncClient:
    """Unauthenticated client (candidate-facing + auth endpoints)."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Authenticated recruiter client."""
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        email = f"rec_{uuid.uuid4().hex[:8]}@example.com"
        resp = await c.post(
            "/api/auth/register",
            json={"name": "Rec", "email": email, "password": "password123"},
        )
        c.headers["Authorization"] = f"Bearer {resp.json()['access_token']}"
        c.recruiter_email = email  # type: ignore[attr-defined]
        yield c


async def give_consent(client: AsyncClient, interview_id: int):
    return await client.post(
        f"/api/interviews/{interview_id}/consent",
        json={"ai_disclosure_ack": True, "data_consent": True},
    )


def strong_answer(*terms: str) -> str:
    """A long, specific, relevant answer that should score highly."""
    body = (
        "In my previous role I led this exact situation over 3 months and improved "
        "the outcome by 40 percent through careful planning, clear communication, "
        "and measurable follow up with the whole team across 12 separate cases."
    )
    return body + " " + " ".join(terms)


def weak_answer() -> str:
    return "no"
