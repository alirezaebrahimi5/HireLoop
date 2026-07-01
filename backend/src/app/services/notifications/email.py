"""Outbound email — mock logger in dev; optional SMTP in production."""

from __future__ import annotations

import asyncio
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# In-memory capture for tests and demo inspection.
_SENT: list["SentEmail"] = []


@dataclass(frozen=True)
class SentEmail:
    to: str
    subject: str
    body_text: str
    body_html: str | None = None


class EmailBackend(Protocol):
    async def send(
        self,
        *,
        to: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> None: ...


class MockEmailBackend:
    async def send(
        self,
        *,
        to: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> None:
        msg = SentEmail(to=to, subject=subject, body_text=body_text, body_html=body_html)
        _SENT.append(msg)
        logger.info("email.mock to=%s subject=%s", to, subject)


class ResendEmailBackend:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def send(
        self,
        *,
        to: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> None:
        import httpx

        payload = {
            "from": self._settings.email_from,
            "to": [to],
            "subject": subject,
            "text": body_text,
        }
        if body_html:
            payload["html"] = body_html
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {self._settings.resend_api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
        if resp.status_code >= 400:
            logger.error("email.resend_failed to=%s %s", to, resp.text)
            raise RuntimeError("Resend API failed")
        logger.info("email.resend to=%s subject=%s", to, subject)


class SmtpEmailBackend:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def send(
        self,
        *,
        to: str,
        subject: str,
        body_text: str,
        body_html: str | None = None,
    ) -> None:
        await asyncio.to_thread(self._send_sync, to, subject, body_text, body_html)

    def _send_sync(
        self, to: str, subject: str, body_text: str, body_html: str | None
    ) -> None:
        s = self._settings
        msg = EmailMessage()
        msg["From"] = s.email_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body_text)
        if body_html:
            msg.add_alternative(body_html, subtype="html")
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=30) as server:
            if s.smtp_use_tls:
                server.starttls()
            if s.smtp_username and s.smtp_password:
                server.login(s.smtp_username, s.smtp_password)
            server.send_message(msg)
        logger.info("email.smtp to=%s subject=%s", to, subject)


def _backend(settings: Settings | None = None) -> EmailBackend:
    settings = settings or get_settings()
    if settings.email_provider == "resend" and settings.resend_api_key:
        return ResendEmailBackend(settings)
    if settings.email_provider == "smtp" and settings.smtp_host:
        return SmtpEmailBackend(settings)
    return MockEmailBackend()


async def send_email(
    *,
    to: str,
    subject: str,
    body_text: str,
    body_html: str | None = None,
    settings: Settings | None = None,
) -> None:
    await _backend(settings).send(
        to=to, subject=subject, body_text=body_text, body_html=body_html
    )


def interview_invite_email(
    *,
    candidate_name: str,
    job_title: str,
    meet_url: str,
    org_name: str = "HireLoop",
) -> tuple[str, str, str]:
    subject = f"Your AI interview for {job_title}"
    text = (
        f"Hi {candidate_name},\n\n"
        f"You are invited to a structured AI screening interview for {job_title}.\n\n"
        f"Join here (camera + mic recommended):\n{meet_url}\n\n"
        f"The AI interviewer will guide you through a short rubric-based conversation. "
        f"You will see an AI disclosure and consent step before questions begin.\n\n"
        f"— {org_name} via HireLoop"
    )
    html = (
        f"<p>Hi {candidate_name},</p>"
        f"<p>You are invited to a structured AI screening interview for "
        f"<strong>{job_title}</strong>.</p>"
        f'<p><a href="{meet_url}">Join your interview</a></p>'
        f"<p>The AI interviewer will guide you through a short rubric-based conversation.</p>"
        f"<p>— {org_name} via HireLoop</p>"
    )
    return subject, text, html


def schedule_followup_email(
    *,
    candidate_name: str,
    job_title: str,
    meet_url: str,
    scheduled_at: str,
) -> tuple[str, str, str]:
    subject = f"Next step scheduled — {job_title}"
    text = (
        f"Hi {candidate_name},\n\n"
        f"Congratulations — you advanced from the AI screening for {job_title}.\n"
        f"Your next interview is scheduled for {scheduled_at}.\n\n"
        f"Join link:\n{meet_url}\n\n"
        f"— HireLoop"
    )
    html = (
        f"<p>Hi {candidate_name},</p>"
        f"<p>You advanced from the AI screening for <strong>{job_title}</strong>.</p>"
        f"<p>Next interview: <strong>{scheduled_at}</strong></p>"
        f'<p><a href="{meet_url}">Join meeting</a></p>'
    )
    return subject, text, html


def recruiter_summary_email(
    *,
    recruiter_email: str,
    candidate_name: str,
    job_title: str,
    recommendation: str,
    overall_score: float | None,
    interview_id: int,
) -> tuple[str, str, str]:
    subject = f"Interview complete — {candidate_name} ({recommendation})"
    score_txt = f"{overall_score:.0f}/100" if overall_score is not None else "N/A"
    text = (
        f"Hi,\n\n"
        f"The AI agent finished screening {candidate_name} for {job_title}.\n"
        f"Score: {score_txt}\n"
        f"Recommendation: {recommendation}\n\n"
        f"Review full report in HireLoop (interview #{interview_id}).\n"
    )
    html = (
        f"<p>The AI agent finished screening <strong>{candidate_name}</strong> "
        f"for <strong>{job_title}</strong>.</p>"
        f"<p>Score: {score_txt}<br>Recommendation: {recommendation}</p>"
    )
    return subject, text, html


def clear_sent_emails() -> None:
    _SENT.clear()


def sent_emails() -> list[SentEmail]:
    return list(_SENT)
