# Kora — Own the tool. Grow the work.

**Kora** is a buy-now-pay-later / rent-to-own (hire-purchase) platform for productive assets in Rwanda. Small businesses, informal traders and gig workers pay **10–20% today** and clear the rest in **daily or weekly MoMo installments** from what the tool earns. Kora keeps title to the tool until the final installment.

Built for **Hanga Pitchfest** and designed to scale to Uganda, Kenya, Tanzania and DRC.

| | |
|---|---|
| **Stack** | Next.js 15 (App Router, TypeScript) · FastAPI + SQLAlchemy 2 (Python 3.12) · PostgreSQL 16 |
| **Pilot market** | Kigali, Rwanda · RWF 1.5M–3.0M pilot pool |
| **Payments** | MTN MoMo / Airtel Money via Paypack (demo: built-in mock) |
| **Lockout** | Remote MDM lock for digital assets (demo: built-in mock) |
| **Default admin** | `admin@kora.rw` / `kora-admin` |
| **Default customer** | `0788123456` / PIN `1234` (Amina Uwase) |

---

## 1. Demo credentials

These are seeded by `backend/app/seed.py` and shown on the login screen when `EXPOSE_DEMO_CREDENTIALS=true`.

| Role | Who | Login | What you see |
|---|---|---|---|
| **Customer** | Amina Uwase | `0788123456` · PIN `1234` | Active plan (Commercial Blender, RWF 8,764/week), 8 of 36 paid, pay with MoMo |
| **Customer** | Jean Niyonzima | `0788654321` · PIN `1234` | **Locked** smartphone (2 days overdue). Pay RWF 4,413 → device unlocks instantly |
| **Customer** | Claudine Mukamana | `0722334455` · PIN `1234` | **Paid off** sewing machine, ownership transferred |
| **Customer** | Eric Habimana | `0788776655` · PIN `1234` | Active e-moto, good standing — use for admin manual lock/unlock demo |
| **Admin** | Kora Operations | `admin@kora.rw` / `kora-admin` | Overview, applications, repayments, lockouts |

Pending applications in the seed: **Diane Ingabire** (approve demo), **Patrick Nshimiyimana**, **Solange Umutoni** (decline demo). All demo customers use PIN `1234`.

The login page also has one-tap **Demo access** buttons for Amina and the admin, and the application form has **“Fill with Amina's demo details”**.

---

## 2. What is in the box

**Customer side**
- Landing page with value proposition, problem, how-it-works, de-risking moat, regional scalability, distributor pitch and FAQ.
- Catalogue with category filters and search.
- Asset detail page with a live **daily/weekly RWF calculator** (down payment 10–20% slider, 6/9/12-month terms, flat 12/16/20% service charge) and a transparent cost breakdown.
- 3-step application: **About you** (National ID, MoMo number) → **Your money** (6-month MoMo cashflow numbers + statement upload) → **Guarantor & review** (guarantor consent, live cashflow pre-check and score).
- Customer dashboard: balance, next due date, upcoming installments, payment history, **MoMo pay button**, lock alert and ownership progress.

**Operations side**
- **Overview**: on-time repayment rate vs 90% target, pilot pool deployed, outstanding balance, collections bar chart, follow-ups.
- **Applications**: full story per applicant (score gauge, score factors, MoMo cashflow, guarantor, documents), approve → contract + schedule created, or decline.
- **Repayments**: live book of contracts, expandable installment/terms/protection detail, one-click **Run daily check**.
- **Lockouts**: digital devices with state, overdue facts, manual pause/unlock with audit reason, event audit trail.

**Backend**
- JWT auth (customer phone+PIN, admin email+password), role-based access.
- Scoring engine: 6-month MoMo cashflow (inflow consistency, low-month buffer, repayment capacity, activity, statement history) + guarantor checks; score 300–850 with risk band and recommendation.
- Hire-purchase schedule generator: down payment rounded to RWF 100, flat markup, daily (26 payments/month, Mon–Sat) or weekly (4/month); final installment absorbs rounding.
- Payments: Paypack adapter + mock provider, webhook endpoint, allocation across overdue → due → future installments, auto-unlock on clearing overdue.
- Lockout engine: mock or generic MDM webhook (HMAC-signed), 2-day grace, daily job + manual override.
- Messaging: WhatsApp Cloud API adapter or logged mock (reminder 24h before due, overdue notices, lock/unlock notices).
- Daily overdue job (`python -m app.jobs.overdue_checker`) and optional APScheduler (07:00 Kigali).
- Seed data: 4 Kigali distributors, 7 assets, 7 customers, 4 contracts, 3 pending applications.

---

## 3. Quick start

### Option A — local (recommended for development)

Requirements: Python 3.12+, Node 20+, PostgreSQL 16 (or Docker for the database only).

```bash
# 0) Database (skip if you already have Postgres and set DATABASE_URL)
docker compose up -d db

# 1) Backend
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example .env               # edit DATABASE_URL if needed:
# DATABASE_URL=postgresql+psycopg://kora:kora@localhost:5432/kora
python -m app.seed --reset            # optional: fresh demo data + one overdue-job run
uvicorn app.main:app --port 8000      # API on http://localhost:8000, Swagger at /api/docs

# 2) Frontend (new terminal)
cd frontend
npm ci
npm run dev                           # http://localhost:3000
```

The API seeds demo data automatically on first start when the database is empty and `SEED_DEMO_DATA=true`. The frontend proxies `/api/*` and `/uploads/*` to `BACKEND_URL` (default `http://127.0.0.1:8000`).

No Docker? Any PostgreSQL works — set `DATABASE_URL` (SQLAlchemy format: `postgresql+psycopg://user:pass@host:5432/db`). `python -m app.seed --reset` drops and recreates the tables, then seeds them.

### Option B — Docker Compose (Postgres + API + web)

```bash
cp .env.example .env     # optional; compose has sensible development defaults
docker compose up --build
# web: http://localhost:3000   API: http://localhost:8000/api/docs
```

Seed data is on by default (`SEED_DEMO_DATA=true`) and the daily job scheduler runs at 07:00 Kigali time (`ENABLE_SCHEDULER=true`).

### Checks

```bash
cd frontend && npm run typecheck && npm run build

# End-to-end API smoke test (API must be running; it mutates data, so reset after)
cd backend
.venv/bin/python tests/smoke_flow.py     # prints "SMOKE PASS"
.venv/bin/python -m app.seed --reset     # clean state again
```

`tests/smoke_flow.py` covers health, catalogue, quote, scoring, Amina's payment, Jean's unlock, admin overview, approving Diane, declining Solange, manual lock/unlock of Eric, a new multipart application and the daily job trigger.

---

## 4. Five-minute demo script

1. **Landing** (`/`) — “Own the tool. Grow the work.” Scroll the value proposition, how-it-works, the two protection layers and the regional map.
2. **Catalogue → Smartphone 128GB** — move the down-payment slider, switch terms and daily/weekly; numbers update live.
3. **Apply** (`/apply`) — click *“Fill with Amina's demo details”*, step through the 3 steps, watch the live cashflow score, submit. You land on an *Application received* screen and are signed in.
4. **Customer dashboard** (`/dashboard` as Amina) — show the active plan, then click **Pay RWF 8,764 with MoMo**, approve the prompt → balance and schedule update.
5. **Locked device** — sign out, sign in as Jean `0788654321` / `1234`. The device is paused; the button reads *“Pay RWF 4,413 & unlock”*. Approve → **“Device unlocked”**.
6. **Admin** — sign in as `admin@kora.rw` / `kora-admin`. Overview KPIs and collections chart. **Applications** → Diane → *Approve & create contract*. **Repayments** → expand a row → *Run daily check*. **Lockouts** → pause/unpause Eric's e-moto and open the audit trail.

Screenshots from this build are in [`screenshots/`](screenshots/).

---

## 5. Pricing & unit economics

All amounts in RWF, fixed and shown before applying.

| Rule | Value |
|---|---|
| Down payment | 10–20% of cash price (rounded to nearest RWF 100) |
| Terms | 6, 9 or 12 months |
| Flat service charge | 12% (6m) · 16% (9m) · 20% (12m) on the financed amount |
| Daily plans | 26 installments per month (Monday–Saturday) |
| Weekly plans | 4 installments per month (every 7 days) |
| Final installment | Rounds the schedule so totals match to the franc |
| Late lock | Digital devices pause after a **2-day grace period**; pay overdue → instant unlock |
| Distributor commission | 5–10% of every asset sold through Kora (paid from the wholesale margin) |

Example — Commercial Blender, RWF 320,000, 15% down, 9 months, weekly:
down RWF 48,000 · financed RWF 272,000 · 16% charge RWF 43,520 · 36 × RWF 8,764 (last RWF 8,780) · total cost RWF 363,520.

The 12-month RWF cashflow, unit economics, default buffer, sensitivity and pilot KPI sheet is in [`docs/finance/unit-economics.xlsx`](docs/finance/unit-economics.xlsx); the write-up of the base case and scenarios is in [`docs/finance/README.md`](docs/finance/README.md).

---

## 6. Integration status

Everything runs end to end in **mock** mode with no external accounts. Real providers are implemented behind adapters and switched by environment variables.

| Capability | Demo default | Live integration | Switch |
|---|---|---|---|
| Mobile money collection | Simulated prompt (Approve / Decline) | **Paypack** (`POST /auth/agents/authorize`, `POST /transactions/cashin`, `GET /transactions/find/{ref}`) + webhook `POST /api/payments/webhook` | `PAYMENT_PROVIDER=paypack`, `PAYPACK_CLIENT_ID/SECRET`, `PAYMENT_WEBHOOK_SECRET` |
| Device lockout | Simulated state change + audit event | Generic **MDM webhook**: JSON `{action, device_identifier, contract_reference, reason, requested_at}`, `X-Kora-Signature` = HMAC-SHA256 hex of the raw body | `LOCKOUT_PROVIDER=webhook`, `MDM_WEBHOOK_URL`, `MDM_WEBHOOK_SECRET` |
| Reminders | Logged to `message_logs` and console | **WhatsApp Cloud API** text messages | `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID` |
| MoMo statement | Manual numbers + optional file upload | Open-roadmap item: Paypack/MTN statement or SMS parser | — |
| Identity (National ID) | Format check + uploaded file, manual review | Open-roadmap item: NIDA/NDID verification partner | — |

Mock providers are for the demo only. Before a real launch, set `PAYMENT_PROVIDER` and `LOCKOUT_PROVIDER` to the live adapters, set `ENVIRONMENT=production`, turn off `SEED_DEMO_DATA` and `EXPOSE_DEMO_CREDENTIALS`, and rotate `JWT_SECRET` (the seed script refuses `--reset` in production).

**Security notes:** webhooks are verified with an HMAC-SHA256 signature of the raw body; uploads are limited to 5 MB of jpg/png/webp/pdf; admin routes require the admin role; money movements are idempotent per payment reference; passwords and PINs are stored hashed.

---

## 7. Project structure

```
rwanda-bnpl-assets/
├── README.md                     # This file
├── .env.example                  # All environment variables (MoMo, Paypack, MDM, DB, WhatsApp)
├── docker-compose.yml            # Postgres + FastAPI + Next.js
├── frontend/                     # Next.js 15 app (customer + admin)
│   ├── Dockerfile
│   ├── public/assets/*.svg       # Hand-coded product artwork (no stock photos)
│   ├── public/fonts/             # Fraunces + Manrope (local woff2)
│   └── src/
│       ├── app/                  # page, catalog, catalog/[id], apply, login, dashboard, admin/*
│       │   └── styles/           # base, landing, parts, pages, admin, responsive CSS
│       ├── components/           # InstallmentCalc, MoMoPayButton, StatusBadge, dashboards…
│       └── lib/                  # api.ts, auth.tsx, quote.ts, formatters.ts, types.ts
├── backend/                      # FastAPI + SQLAlchemy 2 + PostgreSQL
│   ├── Dockerfile
│   ├── app/
│   │   ├── config/               # env.py (settings), db.py
│   │   ├── models/               # user, asset, application, contract, installment, payment, ops
│   │   ├── routes/               # auth, assets, scoring, apply, payments, me, admin
│   │   ├── services/             # momo, lockout, messaging, schedule, scoring, payment, auth, serializers
│   │   ├── jobs/overdue_checker.py
│   │   ├── seed.py
│   │   └── main.py
│   ├── sql/schema.sql            # pg_dump --schema-only of the data model
│   ├── tests/smoke_flow.py
│   └── requirements.txt / requirements-dev.txt
├── docs/
│   ├── pitch-deck/               # 10-slide Hanga Pitchfest deck (PPTX) + speaker notes
│   ├── legal/                    # hire-purchase-mou.md, distributor-mou.md
│   ├── finance/unit-economics.xlsx
│   └── api-specs.md
├── scripts/
│   └── generate_demo_data.py     # Populates extra realistic Kigali pilot data via the API
└── screenshots/                  # Views of the running app
```

**Deviation from the original tree:** the backend is Python (FastAPI), as requested, instead of the `backend/src/*.ts` layout. Routes, services, jobs and models keep the same responsibilities. Prisma is replaced by SQLAlchemy models, with the generated schema in `backend/sql/schema.sql`. `scripts/generate-demo-data.ts` became `scripts/generate_demo_data.py`. Prisma `seed.ts` became `backend/app/seed.py`.

---

## 8. API overview

Base URL `/api`. Interactive docs: `/api/docs` (Swagger) and `/api/openapi.json`. Full reference with request/response examples: [`docs/api-specs.md`](docs/api-specs.md).

| Area | Endpoints |
|---|---|
| System | `GET /health`, `GET /` |
| Auth | `POST /auth/customer/login`, `POST /auth/admin/login`, `GET /auth/me`, `GET /auth/demo-accounts` |
| Catalogue | `GET /assets`, `GET /assets/{slug-or-id}`, `GET /assets/{id}/quote`, `POST /assets` (admin) |
| Scoring | `POST /scoring/cashflow`, `POST /scoring/guarantor/verify` |
| Applications | `POST /applications` (multipart), `GET /applications/{id}` |
| Payments | `POST /payments/initiate`, `POST /payments/{id}/simulate`, `GET /payments/{id}`, `POST /payments/webhook` |
| Customer | `GET /me/dashboard` |
| Admin | `GET /admin/overview`, `GET /admin/applications`, `GET /admin/applications/{id}`, `POST /admin/applications/{id}/decision`, `GET /admin/repayments`, `GET /admin/contracts/{id}`, `GET /admin/lockouts`, `POST /admin/contracts/{id}/lockout`, `POST /admin/jobs/overdue-check` |

---

## 9. Regional scalability

The playbook travels: local distributors, local mobile money rails, one platform.

| Market | City | Rail | Phase |
|---|---|---|---|
| Rwanda | Kigali | MTN MoMo · Airtel Money (Paypack) | **Pilot live** |
| Uganda | Kampala | MTN MoMo · Airtel Money | Phase 2 |
| Kenya | Nairobi | M-Pesa | Phase 2 |
| Tanzania · DRC | Dar es Salaam · Kinshasa | Local mobile money rails | Phase 3 |

Payments, reminders and lockout are adapters, not rewrites. The scoring rule and the hire-purchase agreement stay consistent. Local structure: distributor MoUs for supply, a licensed SACCO/MFI partner for regulated balance-sheet lending at scale, and hire-purchase title retention to keep the pilot outside pure cash-lending rules.

---

## 10. Limitations & next steps

- **Providers are mocked by default.** Paypack and MDM adapters are implemented but not exercised against live credentials; expect contract testing with the provider sandboxes before pilot launch.
- **No production secrets in the repo.** Set real values in environment variables or a secret manager.
- **MoMo statements and National IDs are entered/uploaded manually** and reviewed by the credit team; no automated statement or NIDA check yet.
- **Lockout is a state flag + webhook.** Real device control needs an MDM/device-agent partner (smartphones/tablets) and an e-moto telematics partner.
- **Legal drafts are templates**, not legal advice. Have them reviewed by Rwandan counsel and confirm the hire-purchase, data-protection (Law No. 058/2021) and consumer-credit position before launch.
- **SMS fallback** for non-smartphone customers is planned (WhatsApp Cloud API is wired).
- **Deployment** is Docker-ready; no production hosting, backups or monitoring are configured in this repo.

---

## 11. Docs

- [`docs/api-specs.md`](docs/api-specs.md) — endpoint reference for frontend and partners
- [`docs/legal/hire-purchase-mou.md`](docs/legal/hire-purchase-mou.md) — customer hire-purchase agreement template
- [`docs/legal/distributor-mou.md`](docs/legal/distributor-mou.md) — Kigali supplier partnership agreement template
- [`docs/finance/unit-economics.xlsx`](docs/finance/unit-economics.xlsx) — 12-month RWF cashflow, unit economics, default buffer, sensitivity, pilot KPIs (summary: [`docs/finance/README.md`](docs/finance/README.md))
- [`docs/pitch-deck/kora-hanga-pitchfest.pptx`](docs/pitch-deck/kora-hanga-pitchfest.pptx) — 10-slide Hanga Pitchfest deck with speaker notes on every slide
- [`docs/pitch-deck/speaker-notes.md`](docs/pitch-deck/speaker-notes.md) — timing script, one-line-per-slide summary and likely Q&A
- [`scripts/generate_demo_data.py`](scripts/generate_demo_data.py) — extra demo data for live demos
- [`scripts/build_finance_model.py`](scripts/build_finance_model.py), [`scripts/build_pitch_deck.py`](scripts/build_pitch_deck.py) — regenerate the workbook and the deck

---

**Kora** keeps title to each tool until the final installment is paid. Built in Kigali.
