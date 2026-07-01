"""Recruiter voice + avatar configuration endpoints."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_recruiter_config_browser_fallback(client: AsyncClient):
    res = await client.get("/api/recruiter-media/config")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "Jordan"
    assert data["mode"] == "browser"
    assert data["tts_available"] is False
    assert data["portrait_url"] == "/recruiter/jordan.jpg"


@pytest.mark.asyncio
async def test_recruiter_speak_unavailable_without_provider(client: AsyncClient):
    res = await client.post(
        "/api/recruiter-media/speak",
        json={"text": "Tell me about yourself."},
    )
    assert res.status_code == 503


@pytest.mark.asyncio
async def test_recruiter_config_gemini_mode(monkeypatch):
    from httpx import ASGITransport, AsyncClient

    from app.core.config import get_settings
    from app.main import app

    get_settings.cache_clear()
    monkeypatch.setenv("HIRELOOP_GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("HIRELOOP_RECRUITER_TTS_PROVIDER", "auto")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/recruiter-media/config")
        assert res.status_code == 200
        data = res.json()
        assert data["mode"] == "gemini"
        assert data["tts_available"] is True

    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_recruiter_config_lipsync_mode(monkeypatch):
    from httpx import ASGITransport, AsyncClient

    from app.core.config import get_settings
    from app.main import app

    get_settings.cache_clear()
    monkeypatch.setenv("HIRELOOP_GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("HIRELOOP_DID_API_KEY", "test-did-key")
    monkeypatch.setenv("HIRELOOP_RECRUITER_AVATAR", "lipsync")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/recruiter-media/config")
        assert res.status_code == 200
        data = res.json()
        assert data["mode"] == "lipsync"
        assert data["lipsync_available"] is True

    get_settings.cache_clear()
