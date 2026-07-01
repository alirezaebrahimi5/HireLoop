"""Password hashing and JWT helpers (access + refresh tokens with jti)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
import jwt

from app.core.config import Settings, get_settings

_MAX_PW_BYTES = 72

TOKEN_ACCESS = "access"
TOKEN_REFRESH = "refresh"


@dataclass(frozen=True)
class TokenPayload:
    sub: str
    type: str
    jti: str | None = None
    exp: datetime | None = None


def hash_password(password: str) -> str:
    pw = password.encode("utf-8")[:_MAX_PW_BYTES]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        pw = password.encode("utf-8")[:_MAX_PW_BYTES]
        return bcrypt.checkpw(pw, hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _encode(payload: dict[str, Any], settings: Settings) -> str:
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str, settings: Settings | None = None) -> str:
    settings = settings or get_settings()
    now = datetime.now(UTC)
    return _encode(
        {
            "sub": subject,
            "type": TOKEN_ACCESS,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
        },
        settings,
    )


def create_refresh_token(subject: str, settings: Settings | None = None) -> tuple[str, str]:
    """Return (token, jti) for persistence and revocation."""
    settings = settings or get_settings()
    now = datetime.now(UTC)
    jti = secrets.token_urlsafe(24)
    token = _encode(
        {
            "sub": subject,
            "type": TOKEN_REFRESH,
            "jti": jti,
            "iat": now,
            "exp": now + timedelta(minutes=settings.refresh_token_expire_minutes),
        },
        settings,
    )
    return token, jti


def decode_token(
    token: str, expected_type: str | None = None, settings: Settings | None = None
) -> str | None:
    payload = decode_token_payload(token, expected_type, settings)
    return payload.sub if payload else None


def decode_token_payload(
    token: str, expected_type: str | None = None, settings: Settings | None = None
) -> TokenPayload | None:
    settings = settings or get_settings()
    try:
        raw = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
    if expected_type is not None and raw.get("type") != expected_type:
        return None
    sub = raw.get("sub")
    if not isinstance(sub, str):
        return None
    jti = raw.get("jti")
    exp_ts = raw.get("exp")
    exp = datetime.fromtimestamp(exp_ts, tz=UTC) if isinstance(exp_ts, (int, float)) else None
    return TokenPayload(
        sub=sub,
        type=str(raw.get("type", "")),
        jti=jti if isinstance(jti, str) else None,
        exp=exp,
    )
