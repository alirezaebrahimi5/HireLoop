# Product Vision — HireLoop

**The validated, compliance-native AI hiring loop.**

HireLoop conducts structured first-round screening interviews, scores candidates
against a job-specific weighted rubric with transparent reasoning, auto-schedules
qualified candidates, and generates an audit-ready report.

## Why it wins (opportunity score 9.1/10 — see the `ai-recruiter-opportunity` canvas)
Generic "AI does all of HR" loses to incumbents and regulators. HireLoop engineers
each weakness into a strength:
- **Closed validity loop** — outcome data proves quality-of-hire (ROI + moat + legal defense).
- **Compliance-as-product** — explainable scoring, audit trails, human-review gate.
- **Candidate-first** — AI disclosure, full transcript, appeal before any reject.

## Wedge
Start with **AI first-round screening for one high-volume vertical** (support, retail,
warehouse, nursing), then expand the loop.

## Milestones
- **M1 (built):** core loop — job + rubric → interview → scoring → recommendation →
  auto-schedule → report. Backend tested offline; frontend exercises the full loop.
- **M2 (built):** trust & compliance — recruiter auth, candidate consent gate,
  human-in-the-loop decisions, candidate appeals, audit log, adverse-impact (4/5ths) monitor.
  Hardened with Alembic migrations, access+refresh tokens, auth rate limiting, prod
  secret-key guard, and request-ID logging.
- **M3 (built):** moat — validity loop (outcome capture + predictive-validity analytics),
  Interview Passport (portable verified score), ATS export (CSV + provider seam),
  optional OpenAI interviewer with fallback, and `.ics` calendar invites.
- **M4 (built):** multi-tenant orgs, billing limits, Redis rate limiting, integration seams.
- **M5 (built):** GTM layer — Stripe checkout, Resend email, Daily.co video, OAuth callbacks,
  ROI analytics, vertical templates, GDPR export/erase, landing + case study pages.
- **Next:** paid pilots, real OAuth token exchange, SOC 2, outcome-driven validity reports.

See `docs/project/CHARTER.md`, `docs/project/BACKLOG.md`, `docs/project/BOARD.md`.
