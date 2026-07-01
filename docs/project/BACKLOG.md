# HireLoop — Backlog

## Epic A — Job & Rubric
- **A1** As a recruiter, I can create a job with a weighted scoring rubric so screening is structured and consistent.
  - AC: title, description, vertical, rubric (criterion + weight + question), advance threshold; validated; persisted.
- **A2** As a recruiter, I can list jobs and see how many candidates each has.

## Epic B — AI Screening Interview
- **B1** As a candidate, I start an interview and am told upfront it is AI-conducted (disclosure).
- **B2** As a candidate, I answer one structured question per rubric criterion in a chat.
  - AC: questions come from the rubric; transcript persisted; interview state advances per answer.
- **B3** On completion, the system scores each criterion with transparent reasoning and an overall weighted score.
  - AC: deterministic and explainable; runs without an LLM API key.

## Epic C — Decision, Scheduling & Report
- **C1** The system recommends advance / review / reject vs. the job threshold, always flagging human review.
- **C2** Advanced candidates are auto-scheduled (mock slot + meeting link).
- **C3** As a recruiter, I see a per-job ranked candidate list.
- **C4** As a recruiter, I can export an audit-ready report (JSON + Markdown) including transcript, scores, reasoning, and compliance note.

## Epic D — Platform
- **D1** Health/readiness endpoints, structured logging, env-based config.
- **D2** Dockerized api + web + db; CI runs tests.

## Epic E — GTM & Revenue (M5)
- **E1** Stripe Checkout + webhook upgrades org plan (mock checkout in dev).
- **E2** Resend/SMTP production email for autonomous agent invites.
- **E3** Daily.co video rooms when API key configured; embed in interview UI.
- **E4** OAuth callback for Greenhouse/Lever/Calendar; mock-connect fallback.
- **E5** ROI dashboard — hours saved vs manual screens, advance rate, cost/screen.
- **E6** Vertical rubric templates — one-click job creation from library.
- **E7** GDPR export + candidate erasure by email.
- **E8** Public landing + support case study for sales narrative.
