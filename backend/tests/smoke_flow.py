"""End-to-end API smoke test against a running backend.

Usage:
    API_URL=http://127.0.0.1:8000/api python backend/tests/smoke_flow.py

Run it on a fresh demo seed. It pays one installment, clears one overdue device, approves one
application, rejects one application and submits a new application.
"""

import os
import sys
import uuid

import httpx

BASE = os.getenv("API_URL", "http://127.0.0.1:8000/api")
c = httpx.Client(base_url=BASE, timeout=30)


def call(method: str, path: str, expected: int = 200, **kwargs):
    response = c.request(method, path, **kwargs)
    if response.status_code != expected:
        print(f"FAIL {method} {path} -> {response.status_code}: {response.text[:800]}")
        sys.exit(1)
    return response.json()


def main() -> None:
    health = call("GET", "/health")
    assert health["status"] == "ok", health

    assets = call("GET", "/assets")["assets"]
    assert len(assets) >= 7, len(assets)
    asset = assets[0]
    quote = call("GET", f"/assets/{asset['slug']}/quote?down_payment_pct=15&months=12&frequency=daily")["quote"]
    assert quote["installment_amount"] > 0 and quote["total_payable"] == quote["installment_amount"] * (quote["installment_count"] - 1) + quote["last_installment_amount"]

    pre = call(
        "POST",
        "/scoring/cashflow",
        json={
            "asset_id": asset["id"],
            "down_payment_pct": 15,
            "months": 12,
            "frequency": "weekly",
            "momo_avg_monthly_inflow": 200000,
            "momo_low_month_inflow": 160000,
            "momo_avg_monthly_outflow": 90000,
            "momo_avg_transactions": 60,
            "momo_statement_months": 6,
            "applicant_phone": "0788000111",
            "guarantor": {
                "full_name": "Test Guarantor",
                "phone": "0788000222",
                "relationship": "Friend",
                "consented": True,
            },
        },
    )
    assert pre["guarantor_verification"]["verified"] is True
    assert 300 <= pre["score"] <= 850

    # 1. Amina pays her due-soon blender installment.
    amina = call("POST", "/auth/customer/login", json={"phone": "0788123456", "pin": "1234"})
    ah = {"Authorization": "Bearer " + amina["access_token"]}
    dash = call("GET", "/me/dashboard", headers=ah)
    primary = dash["primary_contract"]
    before_paid = primary["installments_paid"]
    pay = call("POST", "/payments/initiate", headers=ah, json={"contract_id": primary["id"]})
    assert pay["payment"]["simulated"] is True
    paid = call("POST", f"/payments/{pay['payment']['id']}/simulate", headers=ah, json={"outcome": "success"})
    assert paid["contract"]["installments_paid"] == before_paid + 1
    assert paid["contract"]["balance_remaining"] == primary["balance_remaining"] - pay["payment"]["amount"]

    # 2. Jean clears overdue installments; the locked phone unlocks immediately.
    jean = call("POST", "/auth/customer/login", json={"phone": "0788654321", "pin": "1234"})
    jh = {"Authorization": "Bearer " + jean["access_token"]}
    jd = call("GET", "/me/dashboard", headers=jh)["primary_contract"]
    assert jd["lock_status"] == "locked", jd["lock_status"]
    jp = call("POST", "/payments/initiate", headers=jh, json={"contract_id": jd["id"]})
    jr = call("POST", f"/payments/{jp['payment']['id']}/simulate", headers=jh, json={"outcome": "success"})
    assert jr["contract"]["lock_status"] == "unlocked", jr["contract"]["lock_status"]
    assert jr["contract"]["overdue_days"] == 0
    assert jr["contract"]["status"] in {"active", "due_soon"}

    # 3. Admin view, decisions and manual lockout.
    admin = call("POST", "/auth/admin/login", json={"email": "admin@kora.rw", "password": "kora-admin"})
    h_admin = {"Authorization": "Bearer " + admin["access_token"]}
    overview = call("GET", "/admin/overview", headers=h_admin)
    assert overview["pilot"]["pilot_pool_rwf"] == 3000000
    assert len(overview["collections_by_month"]) == 6

    apps = call("GET", "/admin/applications", headers=h_admin)
    diane = next(x for x in apps["applications"] if x["customer"]["full_name"] == "Diane Ingabire" and x["status"] == "submitted")
    approved = call(
        "POST",
        f"/admin/applications/{diane['id']}/decision",
        headers=h_admin,
        json={"action": "approve", "note": "Pilot approval"},
    )
    assert approved["contract"]["status"] == "active"
    solange = next(x for x in apps["applications"] if x["customer"]["full_name"] == "Solange Umutoni" and x["status"] == "submitted")
    rejected = call(
        "POST",
        f"/admin/applications/{solange['id']}/decision",
        headers=h_admin,
        json={"action": "reject", "note": "Payment is too high for current MoMo inflow."},
    )
    assert rejected["application"]["status"] == "rejected"

    repayments = call("GET", "/admin/repayments", headers=h_admin)
    eric = next(x for x in repayments["contracts"] if x["customer"]["full_name"] == "Eric Habimana")
    locked = call(
        "POST",
        f"/admin/contracts/{eric['id']}/lockout",
        headers=h_admin,
        json={"action": "lock", "reason": "Smoke check"},
    )
    assert locked["contract"]["lock_status"] == "locked"
    unlocked = call(
        "POST",
        f"/admin/contracts/{eric['id']}/lockout",
        headers=h_admin,
        json={"action": "unlock", "reason": "Smoke check"},
    )
    assert unlocked["contract"]["lock_status"] == "unlocked"

    lockouts = call("GET", "/admin/lockouts", headers=h_admin)
    assert any(e["action"] == "unlock" and e["source"] == "payment" for e in lockouts["events"])

    # 4. New customer application via multipart form (no files in this smoke test).
    suffix = uuid.uuid4().hex[:6]
    digits = f"{int(uuid.uuid4().int % 10_000_000):07d}"
    nid_digits = f"{int(uuid.uuid4().int % 1_000_000):06d}"
    form = {
        "asset_id": str(assets[6]["id"]),
        "full_name": "Test Applicant",
        "phone": "078" + digits,
        "pin": "4321",
        "national_id": "11999800" + "12" + nid_digits,
        "occupation": "Tailor",
        "business_location": "Kimisagara",
        "monthly_income": "200000",
        "momo_avg_monthly_inflow": "210000",
        "momo_low_month_inflow": "170000",
        "momo_avg_monthly_outflow": "100000",
        "momo_avg_transactions": "55",
        "momo_statement_months": "6",
        "guarantor_name": "Grace Test",
        "guarantor_phone": "0788998878",
        "guarantor_relationship": "Sister",
        "guarantor_consent": "true",
        "down_payment_pct": "15",
        "term_months": "9",
        "frequency": "weekly",
    }
    new_app = call("POST", "/applications", expected=201, data=form, files=[])
    assert new_app["application"]["status"] == "submitted"
    nh = {"Authorization": "Bearer " + new_app["access_token"]}
    new_dash = call("GET", "/me/dashboard", headers=nh)
    assert new_dash["latest_application"]["application_ref"] == new_app["application"]["application_ref"]

    job = call("POST", "/admin/jobs/overdue-check", headers=h_admin)
    assert job["summary"]["errors"] == []

    print("SMOKE PASS")
    print("  health:", health["status"])
    print("  assets:", len(assets))
    print("  precheck score:", pre["score"], pre["recommendation"])
    print("  Amina payment:", pay["payment"]["payment_ref"], pay["payment"]["amount"], "RWF")
    print("  Jean unlocked:", jr["contract"]["status"], jr["contract"]["lock_status"])
    print("  Diane contract:", approved["contract"]["contract_ref"])
    print("  New application:", new_app["application"]["application_ref"])
    print("  Overdue job:", job["summary"])


if __name__ == "__main__":
    main()
