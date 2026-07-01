# HireLoop API

FastAPI service for the HireLoop screening loop. Source under `src/app`.

## Layout
```
src/app/
  main.py             # app factory, CORS, lifespan
  core/               # config (env), logging
  db/                 # async engine/session, Base
  models/             # Job, Candidate, Interview, Message
  schemas/            # Pydantic v2 I/O models
  services/           # scoring, scheduling, report, interview_service
    ai/interviewer.py # Interviewer protocol + HeuristicInterviewer (offline default)
  api/routes/         # health, jobs, interviews
tests/                # pytest (httpx ASGI), runs offline
```

## Run
```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload --app-dir src   # dev auto-creates tables
pytest -q
ruff check src tests
```

## Migrations (Alembic)
```bash
alembic upgrade head                  # apply migrations (prod uses this)
alembic revision --autogenerate -m "msg"
```
Set `HIRELOOP_AUTO_CREATE_TABLES=false` in production and rely on migrations.

## Key endpoints
- `POST /api/auth/register` · `POST /api/auth/login` · `POST /api/auth/refresh` · `GET /api/auth/me`
- `POST /api/jobs`, `GET /api/jobs`, `GET /api/jobs/{id}`, `GET /api/jobs/{id}/candidates` (auth)
- `GET /api/jobs/{id}/adverse-impact` (auth) — four-fifths rule report
- `GET /api/jobs/{id}/validity` (auth) — predictive validity (score ↔ outcome)
- `GET /api/jobs/{id}/export` (auth) — candidate CSV
- `POST /api/jobs/{id}/interviews` — start (auth)
- `POST /api/interviews/{id}/consent` — candidate consent gate (public)
- `POST /api/interviews/{id}/answer` — answer loop (requires consent)
- `POST /api/interviews/{id}/decision` (auth) — human-in-the-loop final decision
- `POST /api/interviews/{id}/outcome` (auth) — capture hire outcome (validity loop)
- `POST /api/interviews/{id}/passport` (public) · `GET /api/passport/{token}` (public verify)
- `GET /api/interviews/{id}/calendar.ics` — calendar invite (public)
- `POST /api/interviews/{id}/export-to-ats` (auth) — push via ATS provider
- `POST /api/interviews/{id}/appeal` (public) · `GET /api/appeals` (auth) · `POST /api/appeals/{id}/resolve` (auth)
- `POST /api/interviews/{id}/demographics` (public, consented, isolated)
- `GET /api/interviews/{id}/audit` (auth) · `GET /api/interviews/{id}/report?format=json|markdown` (auth)
- `GET /api/health` · `GET /api/health/ready`

## Compliance design
- The scorer (`services/scoring.py`) never reads demographic data; only
  `services/adverse_impact.py` queries `candidate_demographics`.
- Every consequential action is written to an append-only audit log.

## AI provider
`HIRELOOP_AI_PROVIDER=heuristic` (default) runs fully offline and deterministically.
Set `gemini` + `HIRELOOP_GEMINI_API_KEY` (or `openai` + `HIRELOOP_OPENAI_API_KEY`) to use an LLM (drop a provider implementing
the `Interviewer` protocol into `services/ai/`).
