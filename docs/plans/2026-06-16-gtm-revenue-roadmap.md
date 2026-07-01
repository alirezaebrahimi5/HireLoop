# GTM & Revenue Roadmap — HireLoop

Linked to investor narrative: **compliant first-round screening for high-volume roles**.

## Phase A — First revenue (0–3 months)

| ID | Deliverable | Status |
|----|-------------|--------|
| A1 | Stripe Checkout + webhook → org subscription | Done |
| A2 | Resend/SMTP production email for agent invites | Done |
| A3 | Daily.co video rooms (replace mock meet when configured) | Done |
| A4 | OAuth callback for Greenhouse/Lever/Calendar | Done |
| A5 | Public landing page + support vertical case study | Done |

## Phase B — Retention (3–6 months)

| ID | Deliverable | Status |
|----|-------------|--------|
| B1 | ROI dashboard (hours saved, funnel velocity) | Done |
| B2 | Vertical rubric templates (support, retail, warehouse) | Done |
| B3 | GDPR data export + candidate deletion API | Done |
| B4 | Outcome capture reminders in pipeline | Planned |

## Phase C — Fundraise narrative (6–12 months)

| ID | Deliverable | Status |
|----|-------------|--------|
| C1 | 3 paid pilot logos + case study PDF | Sales |
| C2 | Validity report from real outcome data | Product + customers |
| C3 | SOC 2 Type I | Ops |
| C4 | Seed deck + metrics dashboard | GTM |

## Pricing (current)

- **Free:** 3 jobs, 50 interviews/mo  
- **Pro:** $99/mo — 25 jobs, 500 interviews  
- **Enterprise:** $499/mo — unlimited  

## Pilot target vertical

**Customer Support Specialist** — 48h time-to-shortlist, compliance-native AI screen.

## Env vars (production)

```
HIRELOOP_STRIPE_SECRET_KEY=
HIRELOOP_STRIPE_WEBHOOK_SECRET=
HIRELOOP_STRIPE_PRICE_PRO=
HIRELOOP_STRIPE_PRICE_ENTERPRISE=
HIRELOOP_EMAIL_PROVIDER=resend
HIRELOOP_RESEND_API_KEY=
HIRELOOP_DAILY_API_KEY=
HIRELOOP_GOOGLE_CLIENT_ID=  # etc.
```
