# HireLoop Web

Next.js (App Router) UI for the screening loop.

## Routes
- `/` — dashboard: list jobs + create job (rubric builder)
- `/jobs/[id]` — rubric, invite candidate, ranked candidate table
- `/interviews/[id]` — candidate chat interview + scorecard, schedule, report links

## Run
```bash
npm install
cp .env.example .env.local   # set NEXT_PUBLIC_API_URL if not localhost:8000
npm run dev        # http://localhost:3000
npm run typecheck
npm run build
```

State is fetched from the API via the typed client in `src/lib/api.ts`.
