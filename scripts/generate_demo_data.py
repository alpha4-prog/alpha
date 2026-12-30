#!/usr/bin/env python3
"""Populate extra realistic Kigali pilot data for live demos.

The script talks to a running Kora API (it does not touch the database directly):
it submits customer applications through the public onboarding endpoint, then signs
in as the admin and approves a few of them so the operations console has live
contracts, schedules and lockout cards to show.

Usage (from the repo root, with the API running):
    backend/.venv/bin/python scripts/generate_demo_data.py
    backend/.venv/bin/python scripts/generate_demo_data.py --count 8 --approve 4
    backend/.venv/bin/python scripts/generate_demo_data.py --api-base https://api.example.rw

The base demo (Amina, Jean, Claudine, Eric, 3 pending applications) comes from
`python -m app.seed --reset`. Run that again to get back to the clean state after
the demo.

Admin credentials: --admin-email / --admin-password, or DEMO_ADMIN_EMAIL and
DEMO_ADMIN_PASSWORD from the environment, or the documented demo defaults.
"""

from __future__ import annotations

import argparse
import os
import random
import sys

try:
    import httpx
except ImportError:  # pragma: no cover
    print("httpx is required. Run with the backend virtualenv: backend/.venv/bin/python scripts/generate_demo_data.py")
    raise SystemExit(1)

FIRST_NAMES = [
    "Aline", "Bruno", "Chantal", "Didier", "Esther", "Fabrice", "Gloria", "Hakizimana",
    "Immaculee", "Josine", "Kevin", "Liliane", "Moses", "Nadine", "Olivier", "Peace",
    "Queenie", "Rwema", "Sandrine", "Thierry", "Uwera", "Vestine", "Yvette", "Zawadi",
]
LAST_NAMES = [
    "Mukamana", "Nshimiyimana", "Uwimana", "Habimana", "Niyonsaba", "Mugisha", "Karara",
    "Byiringiro", "Tuyishime", "Iradukunda", "Mutesi", "Gasana", "Kagabo", "Nkusi",
    "Uwineza", "Manzi", "Rutayisire", "Nkurunziza", "Mukantabana", "Bizimana",
]
OCCUPATIONS = [
    ("Tailor", "Nyamirambo, Nyarugenge"),
    ("Juice bar owner", "Kimironko Market, Gasabo"),
    ("Moto-taxi rider", "Remera, Gasabo"),
    ("Salon owner", "Nyabugogo, Nyarugenge"),
    ("Grocery kiosk owner", "Kicukiro Centre, Kicukiro"),
    ("Delivery courier", "Gikondo, Kicukiro"),
    ("Phone repair technician", "Kigali City Market, Nyarugenge"),
    ("Coffee stand owner", "Kacyiru, Gasabo"),
    ("Fish vendor", "Nyabugogo Market, Nyarugenge"),
    ("Doughnut and chapati seller", "Kabeza, Kicukiro"),
]
GUARANTOR_RELATIONS = ["Sister", "Brother", "Spouse", "Cooperative member", "Neighbour", "Sister-in-law", "Friend"]
PHONE_PREFIXES = ["078", "072", "073", "078", "079"]
ASSET_PREFERENCE = {
    "Tailor": ["industrial-sewing-machine"],
    "Juice bar owner": ["commercial-blender", "chest-freezer-300l"],
    "Moto-taxi rider": ["e-moto-72v"],
    "Salon owner": ["commercial-blender", "smartphone-128gb"],
    "Grocery kiosk owner": ["chest-freezer-300l", "solar-kiosk-kit"],
    "Delivery courier": ["e-moto-72v", "smartphone-128gb"],
    "Phone repair technician": ["smartphone-128gb", "tablet-10-inch"],
    "Coffee stand owner": ["commercial-blender", "solar-kiosk-kit"],
    "Fish vendor": ["chest-freezer-300l"],
    "Doughnut and chapati seller": ["solar-kiosk-kit", "commercial-blender"],
}


def _phone(rng: random.Random, used: set[str]) -> str:
    while True:
        value = f"{rng.choice(PHONE_PREFIXES)}{rng.randint(1_000_000, 9_999_999)}"
        if value not in used:
            used.add(value)
            return value


def _national_id(rng: random.Random) -> str:
    # 16 digits, formatted like Rwandan NIDs: 1 YYMMDD + 9 random digits.
    year = rng.choice(["96", "97", "98", "99", "00", "01", "02", "03"])
    month = f"{rng.randint(1, 12):02d}"
    day = f"{rng.randint(1, 28):02d}"
    return f"1{year}{month}{day}{rng.randint(100_000_000, 999_999_999)}"


def build_applicant(rng: random.Random, used_phones: set[str], assets: list[dict], index: int) -> dict:
    occupation, location = rng.choice(OCCUPATIONS)
    full_name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
    phone = _phone(rng, used_phones)
    guarantor_phone = _phone(rng, used_phones)

    income = rng.randrange(110_000, 340_000, 10_000)
    inflow = int(income * rng.uniform(0.82, 1.08) // 5_000 * 5_000)
    low_month = int(inflow * rng.uniform(0.68, 0.9) // 5_000 * 5_000)
    outflow = int(inflow * rng.uniform(0.38, 0.62) // 5_000 * 5_000)
    transactions = rng.randint(32, 96)

    preferred = ASSET_PREFERENCE.get(occupation, [])
    available = [a for a in assets if a.get("in_stock")]
    choice = next((a for slug in preferred for a in available if a["slug"] == slug), None)
    if choice is None:
        choice = rng.choice(available)

    down_pct = rng.choice([10, 15, 20])
    down_pct = min(max(down_pct, int(choice["min_down_pct"])), int(choice["max_down_pct"]))
    months = rng.choice([t for t in choice["terms"] if t in (6, 9, 12)] or [choice["default_term_months"]])
    # Keep most applications affordable-looking; a few are deliberately tight.
    tight = index % 6 == 4
    if tight:
        inflow = int(inflow * 0.62 // 5_000 * 5_000)
        low_month = int(inflow * 0.7 // 5_000 * 5_000)
    frequency = "daily" if (occupation in {"Juice bar owner", "Moto-taxi rider", "Fish vendor"} and rng.random() < 0.6) else "weekly"

    return {
        "asset": choice,
        "fields": {
            "asset_id": str(choice["id"]),
            "full_name": full_name,
            "phone": phone,
            "pin": "1234",
            "national_id": _national_id(rng),
            "occupation": occupation,
            "business_location": location,
            "monthly_income": str(income // 1_000 * 1_000),
            "momo_avg_monthly_inflow": str(inflow),
            "momo_low_month_inflow": str(low_month),
            "momo_avg_monthly_outflow": str(outflow),
            "momo_avg_transactions": str(transactions),
            "momo_statement_months": "6",
            "guarantor_name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
            "guarantor_phone": guarantor_phone,
            "guarantor_relationship": rng.choice(GUARANTOR_RELATIONS),
            "guarantor_consent": "true",
            "down_payment_pct": str(down_pct),
            "term_months": str(months),
            "frequency": frequency,
        },
    }


def submit_application(client: httpx.Client, fields: dict) -> dict:
    response = client.post("/applications", data=fields)
    if response.status_code != 201:
        raise RuntimeError(f"Application failed ({response.status_code}): {response.text[:300]}")
    return response.json()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create extra realistic Kigali pilot data through the Kora API.")
    parser.add_argument("--api-base", default=os.environ.get("KORA_API_BASE", "http://127.0.0.1:8000"))
    parser.add_argument("--count", type=int, default=6, help="How many applications to submit (default 6).")
    parser.add_argument("--approve", type=int, default=3, help="How many of the new applications the admin approves (default 3).")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for repeatable data.")
    parser.add_argument("--admin-email", default=os.environ.get("DEMO_ADMIN_EMAIL", "admin@kora.rw"))
    parser.add_argument("--admin-password", default=os.environ.get("DEMO_ADMIN_PASSWORD", "kora-admin"))
    args = parser.parse_args()

    if args.count < 1:
        print("--count must be at least 1.")
        return 2
    args.approve = max(0, min(args.approve, args.count))

    api_base = args.api_base.rstrip("/")
    rng = random.Random(args.seed) if args.seed is not None else random.Random()

    with httpx.Client(base_url=f"{api_base}/api", timeout=30.0) as client:
        try:
            health = client.get("/health").json()
        except httpx.HTTPError as exc:
            print(f"Cannot reach the Kora API at {api_base}: {exc}")
            print("Start it first:  cd backend && uvicorn app.main:app --port 8000")
            return 1
        if health.get("database") != "ok":
            print(f"API is up but the database is not ready: {health}")
            return 1

        assets = client.get("/assets").json()["assets"]
        if not assets:
            print("The catalogue is empty. Run `python -m app.seed --reset` in backend/ first.")
            return 1

        used_phones: set[str] = set()
        created: list[dict] = []
        print(f"Submitting {args.count} application(s) to {api_base} ...")
        for index in range(args.count):
            applicant = build_applicant(rng, used_phones, assets, index)
            try:
                result = submit_application(client, applicant["fields"])
            except RuntimeError as exc:
                print(f"  ! {applicant['fields']['full_name']}: {exc}")
                continue
            application = result["application"]
            created.append(
                {
                    "id": application["id"],
                    "ref": application["application_ref"],
                    "name": applicant["fields"]["full_name"],
                    "phone": applicant["fields"]["phone"],
                    "asset": applicant["asset"]["name"],
                    "score": application.get("score"),
                    "recommendation": application.get("recommendation"),
                    "frequency": application.get("frequency"),
                    "installment": application.get("installment_amount"),
                }
            )
            print(
                f"  + {application['application_ref']}  {applicant['fields']['full_name']:<24} "
                f"{applicant['asset']['name']:<24} score {application.get('score')}  {application.get('recommendation')}"
            )

        if not created:
            print("No applications were created.")
            return 1

        login = client.post("/auth/admin/login", json={"email": args.admin_email, "password": args.admin_password})
        if login.status_code != 200:
            print(f"Admin login failed ({login.status_code}): {login.text[:200]}")
            print("Applications were submitted but not approved.")
            return 1
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Approve the best-scoring submitted applications first; a tight one stays for manual review.
        ranked = sorted(
            [item for item in created if item["recommendation"] != "decline"],
            key=lambda item: (item["recommendation"] == "approve", item["score"] or 0),
            reverse=True,
        )
        approved = 0
        for item in ranked[: args.approve]:
            response = client.post(
                f"/admin/applications/{item['id']}/decision",
                json={"action": "approve", "note": "Approved from demo data script. MoMo cashflow and guarantor checked."},
                headers=headers,
            )
            if response.status_code == 200:
                contract = response.json().get("contract") or {}
                approved += 1
                item["contract_ref"] = contract.get("contract_ref")
            else:
                print(f"  ! could not approve {item['ref']}: {response.text[:160]}")

    print("\nDone.")
    print(f"  Applications created : {len(created)}")
    print(f"  Contracts created    : {approved}")
    print("  New customers sign in with their phone number and PIN 1234.")
    print("  Admin: %s" % args.admin_email)
    for item in created:
        suffix = f"  -> contract {item['contract_ref']}" if item.get("contract_ref") else "  (under review)"
        print(f"    {item['ref']}  {item['name']}  {item['phone']}  {item['asset']}{suffix}")
    print("\nTo return to the clean seeded state:  cd backend && python -m app.seed --reset")
    return 0


if __name__ == "__main__":
    sys.exit(main())
