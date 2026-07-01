"""Append-only audit logging helper."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.compliance import AuditLog


async def record(
    session: AsyncSession,
    *,
    actor: str,
    action: str,
    interview_id: int | None = None,
    detail: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(actor=actor, action=action, interview_id=interview_id, detail=detail)
    session.add(entry)
    if commit:
        await session.commit()
    return entry
