# HireLoop — Project Charter

## Vision
The validated, compliance-native AI hiring loop. HireLoop runs structured first-round
screening interviews, scores candidates against a job-specific rubric with transparent
reasoning, auto-schedules qualified candidates, and produces an audit-ready report —
starting with one high-volume hiring vertical.

## Why (from the opportunity brief)
Generic "AI does all of HR" loses to incumbents and regulators. HireLoop wins by
engineering each weakness into a strength: a closed validity loop (proves quality-of-hire),
compliance-as-product (bias-audit ready, explainable), and a candidate-first experience
(transparent, appealable). See `canvases/ai-recruiter-opportunity.canvas.tsx`.

## MVP scope (v1 — this milestone)
- Job + weighted rubric intake.
- AI structured screening interview (text chat), one question per rubric criterion.
- Transparent per-criterion scoring with reasoning (no black box).
- Automatic recommendation (advance / review / reject) vs. a job threshold.
- Auto-schedule advanced candidates (mock calendar slot + meeting link).
- Ranked candidate dashboard per job + exportable report (JSON + Markdown).
- Compliance baseline: structured questions, explainable scores, mandatory human-review flag.

## Out of scope (later)
- Voice interviews, live anti-cheat / identity verification.
- Real ATS integrations (Greenhouse, Lever, Workday) and real calendar (Google/MS).
- Interview Passport / two-sided talent network.
- Closed validity loop with 90-day outcome capture (designed for, not built in v1).
- Multi-tenant auth, billing, org management.

## Risks & mitigations
| Risk | Mitigation |
|------|-----------|
| Bias / adverse impact | Structured rubric, transparent per-criterion reasoning, human-review flag, score logging |
| LLM cost / latency / outages | Deterministic heuristic interviewer as default + fallback; provider abstraction |
| Candidate distrust | Explicit AI disclosure, full transcript, human review before any reject |
| Scope creep | Vertical slice only; everything above deferred |

## Milestones
- **M1 — Core loop (this build):** backend vertical slice + tests, frontend screens, docker, CI.
- M2 — Trust & compliance: adverse-impact monitoring, consent/notice, candidate appeal.
- M3 — Moat: validity loop, Interview Passport, integrations.

## Success criteria (M1)
- End-to-end: create job → run interview → scored → recommendation → scheduled → report.
- Backend test suite green; runs offline (no API key required).
- Frontend exercises the full loop against the API.
