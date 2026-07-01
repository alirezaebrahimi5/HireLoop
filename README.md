<p align="center">
  <strong>HireLoop</strong>
</p>

<p align="center">
  The validated, compliance-native AI hiring loop — structured first-round screening,<br/>
  transparent rubric scoring, autonomous scheduling, and audit-ready reports.
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#demo">Live demo</a> ·
  <a href="#features">Features</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#api">API</a>
</p>

<p align="center">
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" />
  <img alt="Next.js 15" src="https://img.shields.io/badge/Next.js-15-black?logo=next.js" />
  <img alt="React 19" src="https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" />
</p>

---

## Overview

HireLoop replaces repetitive phone screens with a **closed hiring loop** that recruiters can defend in an audit:

1. Create a job with a **weighted rubric** (one structured question per criterion).
2. Invite candidates via an **autonomous AI agent** or a manual share link.
3. Candidates join a **Google Meet–style video room** for a structured AI interview.
4. HireLoop scores each answer with **transparent per-criterion reasoning**.
5. Recruiters make the **final human decision**; advanced candidates are auto-scheduled.
6. Export **audit-ready reports**, monitor adverse impact, and track predictive validity over time.

Built for high-volume verticals — customer support, retail, warehouse, and engineering — where speed, consistency, and compliance all matter.

<p align="center">
  <img src="docs/screenshots/landing-hero.png" alt="HireLoop landing page — compliance-native AI hiring with recruiter pipeline snapshot" width="920" />
</p>

---

## Demo

### Try it locally in under 2 minutes

```bash
docker compose up --build
```

| Service | URL |
|---------|-----|
| **Web app** | http://localhost:3000 |
| **API docs** | http://localhost:8000/docs |
| **Health** | http://localhost:8000/api/health |

### Demo recruiter account

After `docker compose up`, the demo tenant is seeded automatically:

| | |
|---|---|
| **Email** | `demo@hireloop.example` |
| **Password** | `demo12345` |

The demo org includes **12 roles**, **~400 mock interviews**, appeals, passports, integrity flags, and showcase candidates — enough to explore the full recruiter workflow without an API key.

> **Offline mode:** set `HIRELOOP_AI_PROVIDER=heuristic` to run the entire stack without any cloud LLM. Gemini or OpenAI are optional when you add keys.

### Recruiter pipeline

<p align="center">
  <img src="docs/screenshots/pipeline.png" alt="HireLoop recruiter pipeline — ranked candidates with scores, status badges, and integrity flags" width="920" />
</p>

<p align="center">
  <img src="docs/screenshots/jobs.png" alt="HireLoop jobs dashboard — create roles from vertical templates with weighted rubrics" width="920" />
  &nbsp;&nbsp;
  <img src="docs/screenshots/job-detail.png" alt="HireLoop job detail — ranked candidate table with export and adverse impact tools" width="920" />
</p>

---

## Features

### Core screening loop

| Feature | Description |
|---------|-------------|
| **Weighted rubric builder** | Explicit criteria, weights, and interview questions per role |
| **Structured AI interview** | One rubric question at a time — voice or typed answers |
| **Meet-style video room** | Camera, mic, and screen-share preview in lobby and live room |
| **Transparent scoring** | Per-criterion scores with reasoning — no black box |
| **Autonomous AI agent** | Emails invite link, runs interview, schedules next step, notifies recruiter |
| **Auto-scheduling** | Qualified candidates receive calendar slots + `.ics` download |

### Trust & compliance

| Feature | Description |
|---------|-------------|
| **Recruiter auth (JWT)** | Access + refresh tokens protect recruiter routes; candidate links stay public |
| **Consent gate** | AI disclosure + data consent required before any question |
| **Human-in-the-loop** | AI recommends advance / review / reject — recruiter records final decision |
| **Candidate appeals** | Request human review; recruiters resolve with a note |
| **Append-only audit log** | Consent, scoring, decisions, and appeals — exportable |
| **Adverse impact monitor** | Four-fifths (80%) rule report; scorer never sees demographic data |

### Competitive moat

| Feature | Description |
|---------|-------------|
| **Validity loop** | Record hire outcomes; measure Pearson correlation between score and success |
| **Interview Passport** | Portable, consent-based score verification for candidates |
| **ATS export** | Candidate CSV + pluggable webhook provider seam |
| **Calendar invites** | Standards-compliant `.ics` for scheduled interviews |
| **Optional LLM interviewer** | Gemini or OpenAI behind the `Interviewer` protocol, with heuristic fallback |

---

## Architecture

```mermaid
flowchart LR
  subgraph Recruiter
    R[Recruiter UI]
  end

  subgraph Candidate
    C[Meet lobby + interview]
  end

  subgraph HireLoop
    API[FastAPI API]
    AI[Interviewer engine]
    SC[Scoring + rubric]
    AU[Audit log]
    DB[(Postgres / SQLite)]
    RD[(Redis)]
  end

  R -->|JWT| API
  C -->|public link| API
  API --> AI
  API --> SC
  SC --> AU
  API --> DB
  API --> RD
  AI -->|heuristic / Gemini / OpenAI| SC
```

### Stack

| Layer | Technology |
|-------|------------|
| **Backend** | Python 3.12 · FastAPI · async SQLAlchemy 2.0 · Pydantic v2 · Alembic |
| **Frontend** | Next.js 15 (App Router) · React 19 · TypeScript · Tailwind CSS |
| **AI** | `HeuristicInterviewer` (offline default) · optional Gemini / OpenAI |
| **Data** | PostgreSQL 16 (Docker) · SQLite (local dev) · Redis 7 (rate limiting) |
| **Infra** | Docker Compose · GitHub Actions CI |

### Project structure

```
HireLoop/
├── backend/                 # FastAPI API
│   ├── src/app/
│   │   ├── api/routes/      # REST endpoints
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic I/O
│   │   └── services/        # Scoring, AI, scheduling, reports, compliance
│   ├── migrations/          # Alembic schema migrations
│   └── tests/               # pytest (runs fully offline)
├── frontend/                # Next.js web app
│   └── src/
│       ├── app/             # App Router pages
│       ├── components/      # UI + Meet interview stage
│       └── lib/             # Typed API client
├── docs/
│   ├── screenshots/         # README demo images
│   └── project/             # Charter, backlog, roadmap
└── docker-compose.yml       # Postgres + Redis + API + web
```

---

## Quick start

### Docker (recommended)

```bash
git clone <your-repo-url> HireLoop && cd HireLoop
docker compose up --build
```

Open http://localhost:3000 and sign in with the [demo credentials](#demo-recruiter-account).

**Production note:** override `HIRELOOP_SECRET_KEY` with a long random value before deploying. The API refuses to boot in production with the default secret.

### Local development

**Backend**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                                # optional — edit as needed
uvicorn app.main:app --reload --app-dir src         # http://localhost:8000/docs
pytest -q
ruff check src tests
```

**Frontend**

```bash
cd frontend
npm install
cp .env.example .env.local                          # set NEXT_PUBLIC_API_URL if needed
npm run dev                                         # http://localhost:3000
npm run typecheck
npm run build
```

**Seed demo data (local dev without Docker)**

```bash
cd backend && source .venv/bin/activate
HIRELOOP_DEMO_MODE=true python scripts/seed_demo.py
```

---

## Configuration

All backend settings use the `HIRELOOP_` prefix. See [`backend/.env.example`](backend/.env.example) for the full list.

| Variable | Default | Purpose |
|----------|---------|---------|
| `HIRELOOP_AI_PROVIDER` | `heuristic` | `heuristic` (offline) · `gemini` · `openai` |
| `HIRELOOP_DATABASE_URL` | SQLite file | Postgres URL in Docker/production |
| `HIRELOOP_DEMO_MODE` | `false` | Auto-seed demo tenant on container start |
| `HIRELOOP_SECRET_KEY` | dev default | JWT signing key — **required in production** |
| `HIRELOOP_AUTONOMOUS_AGENT` | `true` | Enable autonomous invite + interview pipeline |
| `HIRELOOP_RECRUITER_AVATAR` | `auto` | `lipsync` · `gemini` · `did` · `static` |
| `HIRELOOP_GEMINI_API_KEY` | — | Optional — powers dialogue, scoring, TTS |
| `HIRELOOP_DID_API_KEY` | — | Optional — D-ID lip-sync talking-head avatar |

Frontend: set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` (default `http://localhost:8000/api`).

---

## API

Interactive docs at **http://localhost:8000/docs** when the API is running.

<details>
<summary><strong>Key endpoints</strong></summary>

**Auth**
- `POST /api/auth/register` · `POST /api/auth/login` · `POST /api/auth/refresh` · `GET /api/auth/me`

**Jobs & pipeline**
- `POST /api/jobs` · `GET /api/jobs` · `GET /api/jobs/{id}` · `GET /api/jobs/{id}/candidates`
- `GET /api/jobs/{id}/adverse-impact` · `GET /api/jobs/{id}/validity` · `GET /api/jobs/{id}/export`

**Interviews**
- `POST /api/jobs/{id}/interviews` — start (auth)
- `POST /api/interviews/{id}/consent` — candidate consent gate (public)
- `POST /api/interviews/{id}/answer` — answer loop (requires consent)
- `POST /api/interviews/{id}/decision` — human-in-the-loop final decision (auth)
- `GET /api/interviews/{id}/report?format=markdown|json` — audit report (auth)
- `GET /api/interviews/{id}/calendar.ics` — calendar invite (public)

**Compliance & moat**
- `POST /api/interviews/{id}/appeal` · `GET /api/appeals` · `POST /api/appeals/{id}/resolve`
- `POST /api/interviews/{id}/passport` · `GET /api/passport/{token}` — Interview Passport
- `POST /api/interviews/{id}/outcome` — validity loop outcome capture
- `GET /api/interviews/{id}/audit` — append-only audit log

**Health**
- `GET /api/health` · `GET /api/health/ready`

</details>

Full endpoint reference: [`backend/README.md`](backend/README.md).

---

## Frontend routes

| Route | Description |
|-------|-------------|
| `/` | Marketing landing page |
| `/login` | Recruiter sign-in / registration |
| `/pipeline` | Hiring queue — decide, review, open interviews |
| `/jobs` | Create and manage roles + rubrics |
| `/jobs/[id]` | Job detail — ranked candidates, exports, analytics |
| `/interviews/[id]` | Candidate chat interview + scorecard |
| `/meet/[roomId]` | Meet-style video interview room |
| `/appeals` | Candidate appeal resolution |
| `/integrations` | ATS + calendar connector setup |
| `/settings` | Org settings + AI provider keys |
| `/passport/[token]` | Public Interview Passport verification |

Full route reference: [`frontend/README.md`](frontend/README.md).

---

## The hiring loop

```
Create job + rubric
       │
       ▼
Invite candidate ──► Consent gate (AI disclosure)
       │
       ▼
Structured interview (1 question / criterion)
       │
       ▼
Per-criterion scoring + reasoning
       │
       ▼
AI recommendation (advance / review / reject)
       │
       ▼
Recruiter final decision ◄── Candidate appeal (optional)
       │
       ▼
Auto-schedule · Report export · Validity tracking
```

Structured identical questions per role and explainable per-criterion scores are the baseline. **Scores are decision-support, never the final decision.**

---

## Compliance design

- The **scorer never reads demographic data** — only the adverse-impact module queries isolated, consented demographics.
- Every consequential action is written to an **append-only audit log**.
- Candidates must **acknowledge AI disclosure** before answering.
- Recruiters can **override any AI recommendation**; overrides are logged.
- Reports export as **JSON or Markdown** for legal and HR review.

See [`docs/project/CHARTER.md`](docs/project/CHARTER.md) for product vision and milestone history.

---

## Development

### Database migrations

```bash
cd backend
alembic upgrade head                  # apply migrations (production)
alembic revision --autogenerate -m "describe change"
```

Set `HIRELOOP_AUTO_CREATE_TABLES=false` in production and rely on Alembic.

### CI

GitHub Actions runs on every push/PR to `main`:

- **Backend:** `ruff check` + `pytest`
- **Frontend:** `tsc --noEmit` + `next build`

### Regenerate README screenshots

```bash
# Start API + web locally, then:
node scripts/capture-readme-screenshots.mjs
```

Requires Playwright (`npm install --no-save playwright`).

---

## Roadmap

| Milestone | Status |
|-----------|--------|
| **M1 — Core loop** | ✅ Job + rubric · structured interview · scoring · scheduling · reports |
| **M2 — Trust & compliance** | ✅ Auth · consent · appeals · audit log · adverse impact |
| **M3 — Moat** | ✅ Validity loop · Interview Passport · ATS export · LLM provider |
| **Next** | Multi-tenant orgs & billing · real calendar/ATS OAuth · Redis-backed rate limiting · token revocation |

---

## Contributing

1. Fork the repo and create a feature branch.
2. Run backend tests (`pytest -q`) and frontend checks (`npm run typecheck && npm run build`).
3. Open a pull request with a clear description of the change.

Bug reports and feature requests are welcome via GitHub Issues.

---

<p align="center">
  <sub>Built for teams who need hiring that scales — and holds up when legal asks why.</sub>
</p>
