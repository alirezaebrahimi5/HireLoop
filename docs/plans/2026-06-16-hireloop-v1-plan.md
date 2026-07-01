# HireLoop v1 — Implementation Plan

Maps to `docs/project/BOARD.md` (M1: Core Loop). Goal: one vertical path working
end-to-end — create job → AI screening interview → transparent scoring →
recommendation → auto-schedule → audit-ready report.

## Architecture
- **Backend:** FastAPI + async SQLAlchemy 2.0 + Pydantic v2. SQLite (aiosqlite) for
  dev/tests; Postgres (asyncpg) in docker. JSON columns for rubric/scores (portable).
- **AI:** `Interviewer` protocol with a default deterministic `HeuristicInterviewer`
  (runs offline, fully explainable) and an optional LLM provider slot. Structured
  interviews (one question per rubric criterion) — better for both quality and bias defense.
- **Frontend:** Next.js App Router (TS strict) + Tailwind. Recruiter dashboard +
  candidate chat + report.

## Data model
- `Job(id, title, description, vertical, rubric[json], threshold, created_at)`
  - rubric item: `{name, weight, question}`
- `Candidate(id, name, email, created_at)`
- `Interview(id, job_id, candidate_id, status, current_index, overall_score,
   recommendation, summary, criteria_scores[json], scheduled_at, meeting_link,
   created_at, completed_at)`
- `Message(id, interview_id, role, content, criterion, order, created_at)`

## API surface
- `GET /api/health`, `GET /api/health/ready`
- `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`, `GET /api/jobs/{id}/candidates`
- `POST /api/jobs/{id}/interviews` → start (creates candidate + first question) — T031
- `POST /api/interviews/{id}/answer` → submit answer, get next question or final result
- `GET /api/interviews/{id}` → transcript + scorecard
- `GET /api/interviews/{id}/report?format=json|markdown`

## Scoring (transparent, deterministic default)
Per criterion: substance (answer length), specificity (concrete detail/metrics),
relevance (term overlap with criterion). Overall = weighted average. Each criterion
carries a human-readable reasoning string. Recommendation: `advance` ≥ threshold;
`review` within 15 pts; else `reject`. Every result flags `human_review_required`.

## Compliance baseline (v1)
Structured identical questions per role, explainable per-criterion scores, full
transcript retained, mandatory human review before reject, AI disclosure to candidate.

## Testing
pytest + httpx ASGI transport: health, job validation, full interview flow (start →
answers → scored → scheduled), scoring determinism, report export. Must pass offline.

## Risks
- LLM dependency → default heuristic, provider optional.
- Bias → structured + explainable + human-review flag (full mitigation is M2).
