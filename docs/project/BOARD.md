# HireLoop — Board (M1: Core Loop)

Single source of truth during build. `[x]` = done.

## Phase 1 — Backend platform
- [x] T001 FastAPI app factory, CORS, lifespan (auto-create tables), router wiring
- [x] T002 Config via pydantic-settings; structured logging
- [x] T003 Async SQLAlchemy 2.0 engine/session (SQLite dev, Postgres-ready)
- [x] T004 Health + readiness endpoints

## Phase 2 — Domain
- [x] T010 Models: Job, Candidate, Interview, Message
- [x] T011 Pydantic v2 schemas for all I/O

## Phase 3 — Core loop services
- [x] T020 Interviewer abstraction + deterministic heuristic engine (offline default)
- [x] T021 Transparent weighted scoring (per-criterion reasoning)
- [x] T022 Mock scheduling service
- [x] T023 Report builder (JSON + Markdown, compliance note)

## Phase 4 — API
- [x] T030 Jobs routes (create, list, get, ranked candidates)
- [x] T031 Interviews routes (start, answer, get, report)

## Phase 5 — Tests
- [x] T040 pytest: health, jobs CRUD, full interview flow, scoring determinism
- [x] T041 Run suite green offline (19 passing)

## Phase 6 — Frontend
- [x] T050 Next.js scaffold (TS strict, Tailwind, layout, tokens)
- [x] T051 Dashboard: list + create job
- [x] T052 Job detail: ranked candidates + start interview
- [x] T053 Interview chat + result/report view

## Phase 7 — DevOps & review
- [x] T060 docker-compose (db, api, web), Dockerfiles, env examples
- [x] T061 CI workflow (backend tests + frontend build)
- [x] T062 Self-review vs production checklist; READMEs

## Status
**M1 complete.** Backend: 19 tests green + ruff clean (offline). Frontend: typecheck +
production build pass.

---

# M2 — Trust & Compliance

## Phase 8 — Auth
- [x] T070 User model + bcrypt hashing + JWT (HS256)
- [x] T071 register / login / me; HTTPBearer dependency
- [x] T072 Protect recruiter routes (jobs, reports, decisions, appeals admin, analytics)

## Phase 9 — Candidate trust
- [x] T080 Consent gate (record + require before answering)
- [x] T081 Candidate appeal submit + recruiter resolve
- [x] T082 Human-in-the-loop final decision + append-only audit log

## Phase 10 — Fairness
- [x] T090 Consented, isolated demographics capture (scorer never reads it)
- [x] T091 Adverse-impact (4/5ths) analytics endpoint

## Phase 11 — Frontend + verify
- [x] T100 Login page, auth header/logout, RequireAuth guards
- [x] T101 Consent gate UI + optional demographics + candidate appeal
- [x] T102 Recruiter decision controls + audit trail + adverse-impact panel + appeals admin
- [x] T103 Backend 28 tests green + ruff clean; frontend typecheck + build; live smoke test

## Status
**M2 complete.** Backend: 28 tests green + ruff clean. Frontend: typecheck + build (6 routes).
End-to-end smoke test passed.

---

# M2 Hardening

- [x] T110 Alembic async migrations + initial revision; gate `create_all` behind config
- [x] T111 Access + refresh tokens, `/auth/refresh`, token-type validation
- [x] T112 In-memory rate limiting on auth endpoints
- [x] T113 Prod secret-key guard + request-ID logging middleware + safe 500 handler
- [x] T114 Frontend: store refresh token + transparent refresh-on-401 retry
- [x] T115 Docker entrypoint runs migrations; compose sets prod env + secret

---

# M3 — Moat

## Phase 12 — Validity loop
- [x] T120 Outcome model + capture endpoint (recorded by recruiter)
- [x] T121 Predictive-validity analytics (Pearson, overall + per-criterion)

## Phase 13 — Interview Passport
- [x] T130 Passport model + issue from completed interview (candidate consent)
- [x] T131 Public verification endpoint + page (PII-minimised)

## Phase 14 — Integrations
- [x] T140 ATS CSV export + provider seam (no-op / webhook)
- [x] T141 Optional OpenAI interviewer behind protocol (heuristic fallback)
- [x] T142 `.ics` calendar invite for scheduled interviews

## Phase 15 — Frontend + verify
- [x] T150 Validity panel + CSV export on job page
- [x] T151 Outcome capture + ATS export + ICS link + passport issue on interview page
- [x] T152 Public passport verification page
- [x] T153 Backend 43 tests green + ruff clean; frontend typecheck + build (7 routes); live smoke

## Status
**M2 hardening + M3 complete.** Backend: 43 tests green + ruff clean, two Alembic revisions.
Frontend: typecheck + build (7 routes). Live smoke test passed (refresh tokens, validity,
passport issue/verify, CSV/ATS export, `.ics`).

---

# M4 — Multi-tenant, billing, integrations

## Phase 16 — Orgs & billing
- [x] T160 Organization + membership + subscription models
- [x] T161 Register bootstraps org + free plan; jobs scoped by org
- [x] T162 Plan limits (jobs + monthly interviews) with 402 on exceed
- [x] T163 Billing routes: plans, usage, mock upgrade

## Phase 17 — Auth hardening
- [x] T170 Persisted refresh tokens (jti) with rotation on refresh
- [x] T171 Logout revokes refresh token; stale refresh rejected

## Phase 18 — Redis & integrations
- [x] T180 Redis-backed rate limiting with in-memory fallback
- [x] T181 OAuth integration seam (Google/MS calendar, Greenhouse/Lever)
- [x] T182 Mock-connect for dev; calendar scheduling + ATS export use connected providers
- [x] T183 docker-compose adds Redis service

## Phase 19 — Frontend + verify
- [x] T190 Settings, billing, integrations pages + nav links
- [x] T191 Logout calls `/auth/logout` and clears tokens
- [x] T192 Alembic revision `a1b2c3d4e5f6` (orgs, billing, integrations, job org_id)
- [x] T193 Backend 51 tests green + ruff clean; frontend build (10 routes)

## Status
**M4 complete.** Backend: 51 tests green + ruff clean, three Alembic revisions. Frontend:
typecheck + build (10 routes). Multi-tenant orgs, plan limits, token revocation, Redis rate
limiting, and integration connectors shipped.

---

# M5 — GTM & Revenue

## Phase 20 — Monetization & production integrations
- [x] T200 Stripe Checkout + webhook → org subscription (mock when unset)
- [x] T201 Resend email provider for autonomous agent invites
- [x] T202 Daily.co room provisioning + frontend embed when configured
- [x] T203 OAuth callback routes for calendar/ATS providers
- [x] T204 ROI analytics endpoint + Insights dashboard card
- [x] T205 Vertical job templates (support, retail, warehouse, engineering)
- [x] T206 GDPR data export + candidate erasure API + settings UI
- [x] T207 Public landing page + support vertical case study

## Status
**M5 GTM shipped.** Stripe/Resend/Daily/OAuth seams wired; ROI + templates + privacy +
marketing pages live. See `docs/plans/2026-06-16-gtm-revenue-roadmap.md`.
