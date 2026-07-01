"""Application configuration via environment variables."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "dev-insecure-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="HIRELOOP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "HireLoop"
    environment: str = "development"
    debug: bool = False

    # Database. Defaults to a local SQLite file; point at Postgres in production,
    # e.g. postgresql+asyncpg://user:pass@db:5432/hireloop
    database_url: str = "sqlite+aiosqlite:///./hireloop.db"

    # CORS — comma-separated origins for the frontend.
    cors_origins: str = "http://localhost:3000"

    # AI provider: "heuristic" (offline), "gemini", or "openai".
    ai_provider: str = "heuristic"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 30.0

    # Realistic recruiter voice (Gemini / ElevenLabs / OpenAI) for live interviews.
    recruiter_name: str = "Jordan"
    recruiter_tts_provider: str = "auto"  # auto | gemini | openai | elevenlabs | browser
    gemini_tts_model: str = "gemini-2.5-flash-preview-tts"
    gemini_tts_voice: str = "Kore"
    recruiter_tts_model: str = "gpt-4o-mini-tts"
    recruiter_tts_voice: str = "coral"
    recruiter_tts_speed: float = 1.0
    recruiter_tts_instructions: str = (
        "Speak as Jordan, a warm and professional human recruiter conducting a job interview. "
        "Use natural conversational pacing, friendly but confident tone, and clear articulation. "
        "Sound like a real person on a video call, not a robot reading a script."
    )
    recruiter_portrait_url: str = "/recruiter/jordan.jpg"
    # Avatar: auto | gemini | lipsync | did | static
    recruiter_avatar: str = "auto"  # lipsync = D-ID video synced to Gemini voice
    gemini_image_model: str = "gemini-2.0-flash-preview-image-generation"
    gemini_imagen_model: str = "imagen-3.0-generate-002"
    elevenlabs_api_key: str | None = None
    elevenlabs_voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # Rachel — natural US English
    elevenlabs_model: str = "eleven_turbo_v2_5"

    # D-ID — REST API key for lip-sync video; client key + agent id for live WebRTC agent.
    did_api_key: str | None = None
    did_source_url: str | None = None  # HTTPS portrait for talks API
    did_lipsync_timeout_seconds: float = 120.0
    did_agent_id: str | None = None
    did_client_key: str | None = None
    # D-ID built-in TTS for lip-sync (avoids needing a separate TTS provider/quota).
    did_tts_provider: str = "microsoft"
    did_tts_voice: str = "en-US-JennyNeural"

    # Scoring / decision defaults.
    default_threshold: float = 65.0
    review_band: float = 15.0

    # Auth. Override secret_key in any non-dev environment.
    secret_key: str = "dev-insecure-change-me"
    access_token_expire_minutes: int = 30
    refresh_token_expire_minutes: int = 60 * 24 * 7
    jwt_algorithm: str = "HS256"

    # Schema management. Dev auto-creates tables; production runs Alembic migrations.
    auto_create_tables: bool = True

    # Rate limiting for auth endpoints (per client IP, fixed window).
    auth_rate_limit: int = 10
    auth_rate_window_seconds: int = 60

    # Optional ATS webhook target for candidate export. Unset = no-op provider.
    ats_webhook_url: str | None = None

    # Public base URL used to build shareable passport links and OAuth redirects.
    public_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"

    # Redis — when set, rate limiting uses a shared store (multi-instance safe).
    redis_url: str | None = None

    # OAuth client credentials (optional — mock-connect available in dev when unset).
    google_client_id: str | None = None
    google_client_secret: str | None = None
    microsoft_client_id: str | None = None
    microsoft_client_secret: str | None = None
    greenhouse_client_id: str | None = None
    greenhouse_client_secret: str | None = None
    lever_client_id: str | None = None
    lever_client_secret: str | None = None

    # When true, auto-seeds demo@hireloop.example on startup (dev/demo only).
    demo_mode: bool = False

    # Autonomous AI agent — sends invites, runs interviews, schedules, notifies.
    autonomous_agent_enabled: bool = True
    autonomous_auto_run: bool = True

    # Email — "mock" logs only; set "smtp" + host to send real mail.
    email_provider: str = "mock"
    email_from: str = "HireLoop <noreply@hireloop.example>"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    resend_api_key: str | None = None

    # Stripe — unset uses mock checkout (dev/demo).
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_price_pro: str | None = None
    stripe_price_enterprise: str | None = None

    # Daily.co — unset uses built-in meet pages + getUserMedia only.
    daily_api_key: str | None = None
    daily_domain: str | None = None

    # ROI assumptions for analytics dashboard.
    roi_minutes_per_manual_screen: int = 45

    def is_production(self) -> bool:
        return self.environment.lower() not in {"development", "dev", "test", "testing"}

    @property
    def uses_default_secret(self) -> bool:
        return self.secret_key == DEFAULT_SECRET

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
