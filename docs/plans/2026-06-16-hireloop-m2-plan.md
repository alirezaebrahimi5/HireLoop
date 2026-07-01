# HireLoop M2 — Trust & Compliance

Builds on the M1 core loop. Goal: make the screening loop defensible and respectful —
auth, consent, human accountability, candidate recourse, and bias monitoring.

## Features
1. **Recruiter auth** — JWT (HS256). `User` model, bcrypt hashing, register/login/me.
   Recruiter-only routes protected: job management, candidate ranking, reports,
   decisions, appeals admin, adverse-impact analytics. Candidate-facing routes
   (consent, answer, appeal, demographics) stay public by interview id.
2. **Candidate consent gate** — interview records AI-disclosure + data consent before
   any answer is accepted (409 otherwise). Timestamped.
3. **Human-in-the-loop decision** — AI `recommendation` is a suggestion; a recruiter
   must record a `final_decision` (advanced / rejected / on_hold). Nothing is final
   without a human. Written to the audit log.
4. **Candidate appeal** — candidate can request human review of a completed interview;
   recruiter resolves with a note.
5. **Audit log** — append-only record of consent, scoring, decisions, appeals.
6. **Adverse-impact analytics** — optional, consented, isolated demographic capture
   (the scorer never reads it). Per job + attribute, compute selection (advance) rate
   per group and the 4/5ths impact ratio; flag groups below 0.8.

## Data model additions
- `User(id, email[unique], name, hashed_password, created_at)`
- `Interview` += `consent_acknowledged, consented_at, final_decision, decided_by, decided_at`
- `Appeal(id, interview_id, reason, status, resolution_note, created_at, resolved_at)`
- `AuditLog(id, interview_id?, actor, action, detail[json], created_at)`
- `CandidateDemographic(id, interview_id[unique], attributes[json], consent, created_at)`
  - **Isolation rule:** only `services/adverse_impact.py` reads this table; scoring never does.

## API additions
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `POST /api/interviews/{id}/consent`
- `POST /api/interviews/{id}/decision` (recruiter)
- `POST /api/interviews/{id}/appeal` · `GET /api/appeals` (recruiter) · `POST /api/appeals/{id}/resolve` (recruiter)
- `POST /api/interviews/{id}/demographics`
- `GET /api/jobs/{id}/adverse-impact` (recruiter)
- `GET /api/interviews/{id}/audit` (recruiter)

## 4/5ths rule
For each demographic attribute, selection_rate(group) = advanced / total in group.
impact_ratio(group) = selection_rate(group) / max_selection_rate. Flag `adverse` when
impact_ratio < 0.8. Report small-sample groups (n < 5) as low-confidence.

## Testing
Auth (register/login/protected 401), consent gate, decision + audit, appeal lifecycle,
adverse-impact math (including a known disparity fixture). Runs offline.
