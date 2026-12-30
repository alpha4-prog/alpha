# Kora API specification

Base URL: `http://localhost:8000/api` (development). Interactive OpenAPI docs: `/api/docs`, machine-readable spec: `/api/openapi.json`.

This document describes the endpoints the Next.js app uses and what a payments, MDM or distribution partner needs to integrate. All amounts are **integer RWF**. Dates are ISO-8601 strings in **Africa/Kigali** (UTC+2) unless marked UTC.

---

## Conventions

**Authentication.** Send `Authorization: Bearer <access_token>` on every endpoint except catalogue, scoring, login and the payment webhook. Tokens expire after `JWT_EXPIRE_MINUTES` (default 12 hours).

| Role | Can call |
|---|---|
| Public | `/health`, `/auth/*` (login + demo accounts), `GET /assets*`, `/scoring/*`, `POST /applications`, `POST /payments/webhook` |
| Customer | `/me/dashboard`, `POST /payments/initiate`, `POST /payments/{id}/simulate`, `GET /payments/{id}` (own payments), `GET /applications/{id}` (own applications) |
| Admin | everything under `/admin/*`, `POST /assets` |

**Errors.** Errors return a JSON body `{"detail": "Human-readable message"}` with 400, 401, 403, 404, 409, 422 or 502. Validation errors (422) use FastAPI's standard list format inside `detail`.

**Money and pricing rules.** Down payments are 10–20% of cash price and rounded to the nearest RWF 100. The service charge is flat on the financed amount: 12% for 6 months, 16% for 9 months, 20% for 12 months. Weekly = 4 payments/month (every 7 days); daily = 26 payments/month (Monday–Saturday). The last installment absorbs rounding.

**Key status values.**

- Application: `submitted`, `approved`, `rejected`
- Contract: `active`, `due_soon`, `overdue`, `locked`, `paid_off`
- Installment: `scheduled`, `due`, `overdue`, `paid`
- Payment: `pending`, `successful`, `failed`
- Lock state: `unlocked`, `locked`
- Recommendation: `approve`, `review`, `decline` · Risk band: `low`, `medium`, `high`, `very_high`

---

## 1. System

### `GET /health`
No auth. Returns service status, active payment/lockout providers and database connectivity.

```json
{ "status": "ok", "service": "Kora API", "environment": "development", "database": "ok",
  "payment_provider": "mock", "lockout_provider": "mock", "time": "2026-12-30T15:21:22+02:00" }
```

### `GET /`
No auth. `{ "service": "Kora API", "version": "0.1.0", "docs": "/api/docs" }`

---

## 2. Authentication

### `POST /auth/customer/login`
Body: `{ "phone": "0788123456", "pin": "1234" }` (phone accepts `0788…`, `+250788…`, `788…`).

```json
{ "access_token": "eyJhbGciOi…", "token_type": "bearer",
  "user": { "id": 1, "role": "customer", "full_name": "Amina Uwase", "phone": "0788123456", "email": null } }
```

Errors: `401` wrong phone or PIN.

### `POST /auth/admin/login`
Body: `{ "email": "admin@kora.rw", "password": "kora-admin" }`. Same response shape with `role: "admin"`.

### `GET /auth/me`
Auth: any. Returns `{ "user": { … } }`.

### `GET /auth/demo-accounts`
No auth. Returns the demo sign-in buttons when `EXPOSE_DEMO_CREDENTIALS=true`; otherwise `{ "accounts": [] }`.

```json
{ "accounts": [
  { "role": "customer", "name": "Amina Uwase", "phone": "0788123456", "pin": "1234" },
  { "role": "admin", "name": "Kora Operations", "email": "admin@kora.rw", "password": "kora-admin" }
] }
```

---

## 3. Catalogue

### `GET /assets`
No auth. Query: `category` (`all`, `digital`, `mobility`, `food`, `tailoring`, `energy`), `search` (name/tagline text), `featured` (`true`), `digital` (`true`).

Response: `{ "assets": [Asset], "total": 7 }`. Each asset includes: `id`, `slug`, `name`, `category`, `tagline`, `description`, `cash_price`, `image_url`, `income_use`, `income_lift_rwf`, `units_in_stock`, `in_stock`, `is_digital`, `mdm_enabled`, `featured`, `markup_6m/markup_9m/markup_12m`, `terms`, `min_down_pct`, `max_down_pct`, `default_down_pct`, `default_term_months`, `from_daily`, `from_weekly`, and `distributor: { name, location, phone }`.

### `GET /assets/{asset_key}`
No auth. `asset_key` is the numeric id or the slug (for example `commercial-blender`). Response `{ "asset": Asset }`. `404` if missing.

### `GET /assets/{asset_key}/quote`
No auth. Query: `down_payment_pct` (default 15), `months` (default asset term; allowed 6/9/12), `frequency` (`weekly` default or `daily`).

```json
{ "asset_id": 3, "asset_name": "Commercial Blender",
  "quote": { "cash_price": 320000, "down_payment_pct": 15.0, "down_payment": 48000,
    "financed_amount": 272000, "markup_pct": 16.0, "markup_amount": 43520,
    "total_payable": 315520, "total_cost": 363520, "installment_count": 36,
    "installment_amount": 8764, "last_installment_amount": 8780, "monthly_equivalent": 35058,
    "frequency": "weekly", "months": 9, "payments_per_month": 4,
    "term_label": "36 weekly payments over 9 months" } }
```

### `POST /assets`
Auth: **admin**. Adds a catalogue item.

Required: `distributor_id`, `name`, `slug`, `category`, `tagline`, `description`, `cash_price`, `image_url`, `income_use`.
Optional: `income_lift_rwf`, `units_in_stock` (5), `is_digital` (false), `mdm_enabled` (false), `featured` (false), `markup_6m` (12), `markup_9m` (16), `markup_12m` (20), `default_term_months` (9), `terms` ([6, 9, 12]), `min_down_pct` (10), `max_down_pct` (20), `default_down_pct` (15).

Returns `201` with `{ "asset": Asset }`. `409` if the slug already exists.

---

## 4. Scoring

### `POST /scoring/cashflow`
No auth. Live pre-check used on step 3 of the application.

Required: `asset_id`, `momo_avg_monthly_inflow`, `momo_low_month_inflow`, `momo_avg_transactions`.
Optional: `down_payment_pct` (15), `months` (asset default), `frequency` (`weekly`), `momo_avg_monthly_outflow` (0), `momo_statement_months` (6), `applicant_phone`, `guarantor: { full_name, phone, relationship, consented }`.

Response (abridged):

```json
{ "quote": { … }, "score": 785, "risk_band": "low", "recommendation": "approve",
  "summary": "Meets the pilot approval rule: score 650+, payment within 35% of inflow, and guarantor checked.",
  "affordability_ratio": 0.1798, "affordability_pct": 18.0,
  "factors": [
    { "key": "cashflow_consistency", "label": "Cashflow consistency", "points": 98, "max_points": 120, "detail": "How close the slowest month is to the average month." },
    { "key": "repayment_capacity", "label": "Repayment capacity", "points": 180, "max_points": 220, "detail": "…" },
    { "key": "momo_activity", "label": "MoMo activity", "points": 77, "max_points": 80, "detail": "…" },
    { "key": "statement_history", "label": "Statement history", "points": 60, "max_points": 60, "detail": "…" },
    { "key": "guarantor_backing", "label": "Guarantor backing", "points": 70, "max_points": 70, "detail": "…" }
  ],
  "guarantor_verification": { "verified": true, "checks": [ { "key": "consent", "label": "Guarantor consent recorded", "passed": true } ], "message": "Guarantor checks passed." } }
```

Score range is 300–850. Recommendation rules: `approve` at score ≥ 650, payment ≤ 35% of average monthly inflow and guarantor verified; `review` for borderline cases; `decline` otherwise.

### `POST /scoring/guarantor/verify`
No auth. Body: `{ "full_name", "phone", "relationship", "consented", "applicant_phone"? }`. Returns `{ "verified": bool, "checks": [ … ], "message": "…" }`. The guarantor phone must be a valid Rwandan mobile number and different from the applicant's.

---

## 5. Applications

### `POST /applications`
No auth required. `multipart/form-data`.

| Field | Required | Notes |
|---|---|---|
| `asset_id` | yes | Must be in stock |
| `full_name`, `phone`, `national_id`, `occupation`, `business_location` | yes | National ID must be 16 digits; phone must be Rwandan |
| `monthly_income` | yes | RWF, > 0 |
| `momo_avg_monthly_inflow`, `momo_low_month_inflow`, `momo_avg_monthly_outflow`, `momo_avg_transactions` | yes | Lowest month ≤ average inflow |
| `momo_statement_months` | no | 1–6, default 6 |
| `guarantor_name`, `guarantor_phone`, `guarantor_relationship` | yes | Different phone from the applicant |
| `guarantor_consent` | no | `"true"` / `"false"`, default false |
| `down_payment_pct`, `term_months`, `frequency` | no | Default: asset defaults, `weekly` |
| `pin` | only new customers | 4 digits; creates the customer account. Existing customers log in with their PIN (also used when the phone already exists and no session is present) |
| `id_document`, `momo_statement` | no | jpg/png/webp/pdf, max 5 MB each; stored under `/uploads` |

Returns `201`:

```json
{ "application": { "id": 8, "application_ref": "KORA-APP-1008", "status": "submitted",
    "score": 785, "risk_band": "low", "recommendation": "approve", "score_factors": { … },
    "down_payment": 48000, "installment_amount": 8764, "last_installment_amount": 8780,
    "total_payable": 315520, "frequency": "weekly", "installment_count": 36, "asset": { … }, "asset_full": { … } },
  "access_token": "…", "token_type": "bearer", "user": { … }, "next_step": "…" }
```

Notes: the phone number and PIN sign the customer in on success. Admin tokens are rejected for this endpoint (`403`). `409` when the tool is out of stock, the phone number cannot be used for a customer application, or the National ID is already registered. `401` when the phone already has an account and the PIN does not match. `422` for failed field or guarantor checks.

### `GET /applications/{application_id}`
Auth: owner customer or admin. Returns `{ "application": Application }`.

---

## 6. Payments

### `POST /payments/initiate`
Auth: customer (contract owner). Body: `{ "contract_id": 1, "phone"?: "0788123456" }`.

Creates a payment for **`payable_now`** (all overdue installments, plus the next due installment), calls the provider (mock or Paypack cash-in) and returns:

```json
{ "payment": { "id": 21, "payment_ref": "KORA-PAY-5158", "amount": 8764, "status": "pending",
    "simulated": true, "phone": "0788123456", "provider": "mock", "allocations": [] },
  "message": "Approve the payment prompt on your phone. Your balance updates automatically." }
```

`400` when nothing is due or the contract is `paid_off`; `409` when a payment request for this contract is still pending and less than 15 minutes old (an older pending request is marked failed and replaced).

### `POST /payments/{payment_id}/simulate`
Auth: customer (owner), **mock provider only**. Body: `{ "outcome": "success" | "fail" }`. Confirms or fails the payment exactly as a webhook would. Returns `{ "payment": Payment, "contract": Contract }`. On success the payment is allocated oldest-first to unpaid installments; if the contract was locked and all overdue installments are now paid, the device is unlocked immediately and a lockout event is logged.

### `GET /payments/{payment_id}`
Auth: owner or admin. Refreshes the status with the provider (Paypack `GET /transactions/find/{ref}`) and returns `{ "payment": Payment }`.

### `POST /payments/webhook`
No auth header required, but sign the body. Used by Paypack or any payment gateway.

- Header `X-Kora-Signature`: hex HMAC-SHA256 of the raw request body using `PAYMENT_WEBHOOK_SECRET`. Required in mock mode when a secret is set; in live Paypack mode the transaction is re-verified with `GET /transactions/find/{ref}` before any state change.
- Body: a JSON object with the reference (one of `ref`, `provider_ref`, `payment_ref`, `transaction_ref`, also accepted inside `data`) and a `status` (`successful`/`success`/`completed`, `failed`/`cancelled`, anything else = pending; also accepted inside `data`).

```json
{ "ref": "KORA-PAY-5158", "status": "successful" }
```

Returns `{ "received": true, "payment_ref": "KORA-PAY-5158", "status": "successful" }`. Re-delivery is safe: a payment that is already successful is not allocated twice.

---

## 7. Customer portal

### `GET /me/dashboard`
Auth: customer. Returns:

- `user` — profile.
- `primary_contract` — the active/latest contract (or null): `contract_ref`, `status`, `lock_status`, `asset`, `down_payment`, `principal`, `markup_pct`, `markup_amount`, `total_payable`, `amount_paid`, `balance_remaining`, `overdue_amount`, `overdue_days`, `payable_now`, `pay_now_covers`, `next_due_date`, `installment_amount`, `frequency`, `installment_count`, `installments_paid`, `progress_pct`, `end_date`, `completed_at`, `next_payment`, `next_installments[]` (next 8 unpaid), `lock_events[]`.
- `completed_contracts[]` — paid-off tools (ownership transferred).
- `recent_payments[]` — latest payments with `allocations[]`.
- `applications[]`, `latest_application` — so a submitted application shows as *under review*.

---

## 8. Admin

All endpoints require an **admin** token.

### `GET /admin/overview`
Returns `pilot` (`pilot_pool_rwf`, `deployed_rwf`, `available_rwf`, `outstanding_balance_rwf`, `collected_this_month_rwf`, `collected_total_rwf`, `active_contracts`, `completed_contracts`, `overdue_contracts`, `due_soon_contracts`, `locked_devices`, `on_time_rate_pct`, `installments_paid_on_time`, `installments_due_to_date`, `avg_ticket_rwf`), `collections_by_month[]` (last 6 months: `key`, `label`, `amount`), `application_counts` (`submitted`, `approved`, `rejected`).

### `GET /admin/applications?status=all|submitted|approved|rejected`
Returns `{ "applications": [Application], "counts": { "all", "submitted", "approved", "rejected" } }`. Each application includes customer, asset, terms, MoMo cashflow numbers (including `momo_low_month_inflow`), `affordability_pct`, score factors, score factors summary, guarantor and document URLs.

### `GET /admin/applications/{application_id}`
Returns `{ "application": Application }`.

### `POST /admin/applications/{application_id}/decision`
Body: `{ "action": "approve" | "reject", "note"?: "…" }`.

- `approve`: creates the `Contract`, the installment schedule, reduces asset stock by one, logs the decision, and returns `{ "application": …, "contract": Contract }`.
- `reject`: marks the application rejected; no contract; returns `contract: null`.

Errors: `409` if a decision was already recorded or the asset is out of stock.

### `GET /admin/repayments`
Returns `{ "summary": { active_contracts, overdue_contracts, due_soon_contracts, locked_devices, completed_contracts, outstanding_balance_rwf, payable_now_rwf }, "contracts": [Contract] }`. Admin contracts include customer, asset, `next_payment`, `next_installments[]` (next 6 unpaid), `lock_events[]` (latest first) and device fields.

### `GET /admin/contracts/{contract_id}`
Returns `{ "contract": Contract }`.

### `GET /admin/lockouts`
Returns `{ "summary": { digital_contracts, locked, unlocked, overdue, grace_days }, "contracts": [digital Contract], "events": [ { id, contract_id, contract_ref, customer_name, action, source, success, reason, created_at } ] }`.

### `POST /admin/contracts/{contract_id}/lockout`
Body: `{ "action": "lock" | "unlock", "reason"?: "…" }`. Only for digital assets with `mdm_enabled`. Calls the MDM adapter (mock or signed webhook), updates `lock_status`, logs a `LockoutEvent` with `source: "manual"` and returns `{ "contract": Contract, "event": LockoutEvent, "message": "…" }`. `400` for physical assets or paid-off contracts; `502` if the MDM gateway fails (nothing changes).

**MDM webhook contract (Kora → your gateway).** `POST MDM_WEBHOOK_URL` with JSON body (keys sorted, compact):

```json
{ "action": "lock", "contract_reference": "KORA-HP-2002", "device_identifier": "KORA-SMARTPHONE-0002",
  "reason": "2 days overdue. Overdue balance RWF 2,942.", "requested_at": "2026-12-30T06:00:00+00:00" }
```

Header `X-Kora-Signature`: hex HMAC-SHA256 of the raw body with `MDM_WEBHOOK_SECRET`. Reply `2xx` with JSON containing `reference` or `id`; any non-2xx response is treated as a failed command.

### `POST /admin/jobs/overdue-check`
Runs the daily job immediately and returns `{ "summary": { run_date, checked_contracts, reminders_sent, overdue_marked, locked, unlocked, errors[] }, "message": "…" }`. Section 9 explains the rule; the job is idempotent per day.

---

## 9. Daily overdue job rules

Run by APScheduler at 07:00 Africa/Kigali when `ENABLE_SCHEDULER=true`, or manually with `POST /admin/jobs/overdue-check` / `python -m app.jobs.overdue_checker`.

1. For each active contract: mark installments whose due date has passed as `overdue`, and installments due today as `due`.
2. Send a reminder one day before the due date (`REMINDER_DAYS_BEFORE`). Send overdue notices on days 1, 2 and 3 of arrears, then every 7 days. Reminders are de-duplicated per customer, contract, kind and day and logged in `message_logs`. Digital contracts in arrears get an extra line about the grace period or paused device.
3. When a contract has been overdue for `LOCKOUT_GRACE_DAYS` (default 2) or more, and the asset is digital with MDM enabled, send a **lock** command to the device (once; skipped if already locked).
4. When a payment clears every overdue installment, the payment service sends an **unlock** command immediately (not waiting for the next job run) when `AUTO_UNLOCK_AFTER_PAYMENT=true`.
5. `overdue_marked`, `locked` and `unlocked` counts are returned in the summary. A failure on one contract is collected in `errors[]` and does not stop the rest.

---

## 10. Data model quick reference

Generated DDL: [`backend/sql/schema.sql`](../backend/sql/schema.sql).

| Table | Purpose |
|---|---|
| `users` | customers (`role = customer`: phone, PIN hash, NID, occupation, income) and admin operators (`role = admin`: email, password hash) |
| `distributors` | Kigali supply partners (name, location, MoU terms) |
| `assets` | catalogue items, pricing rules, stock, digital/MDM flags, distributor link |
| `applications`, `guarantors` | onboarding submissions, score snapshot, decision, uploaded documents |
| `contracts` | hire-purchase agreements: principal, markup, schedule terms, lock state, device id |
| `installments` | one row per payment due date: amount, status, sequence |
| `payments`, `payment_allocations` | MoMo collections and how each was applied to installments |
| `lockout_events`, `message_logs` | audit trail for MDM commands and reminders |

---

## 11. Partner checklist for go-live

1. **Payments (Paypack):** set `PAYMENT_PROVIDER=paypack`, `PAYPACK_CLIENT_ID`, `PAYPACK_CLIENT_SECRET`, `PAYPACK_WEBHOOK_MODE`, `PAYMENT_WEBHOOK_SECRET`; point the Paypack callback URL at `POST {API}/api/payments/webhook`; confirm cash-in amounts and phone format (`078…`).
2. **MDM:** set `LOCKOUT_PROVIDER=webhook`, `MDM_WEBHOOK_URL`, `MDM_WEBHOOK_SECRET`; register each financed device with `device_identifier` in the format `KORA-<CATEGORY>-<SEQUENCE>`.
3. **WhatsApp:** set `WHATSAPP_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID`; templates are plain text messages logged in `message_logs`.
4. **Security:** rotate `JWT_SECRET`, set `ENVIRONMENT=production`, `SEED_DEMO_DATA=false`, `EXPOSE_DEMO_CREDENTIALS=false`, and serve both apps behind HTTPS.
