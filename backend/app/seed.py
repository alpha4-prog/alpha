"""Demo seed: 4 Kigali distributors, 7 productive assets, pilot customers and applications.

Run from backend/:
    python -m app.seed            # seed only if the database is empty
    python -m app.seed --reset    # drop and recreate all tables, then seed (never in production)
"""

import argparse
import json
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config.db import Base, SessionLocal, engine
from .config.env import settings
from .jobs.overdue_checker import run_overdue_check
from .models import Application, Asset, Distributor, Guarantor, Installment, Payment, PaymentAllocation, User
from .services.auth_service import hash_secret
from .services.schedule_service import calculate_quote, create_contract_for_application, generate_due_dates
from .services.scoring_service import score_cashflow, validate_guarantor
from .utils import KIGALI, kigali_today, normalize_national_id, normalize_phone


def _local_dt(day: date, hour: int = 10) -> datetime:
    return datetime.combine(day, time(hour=hour, minute=0), tzinfo=KIGALI).astimezone(timezone.utc)


def _refund_stock(asset: Asset, quantity: int = 1) -> None:
    asset.units_in_stock += quantity


def _create_distributors(db: Session) -> dict[str, Distributor]:
    today = kigali_today()
    rows = [
        {
            "name": "Kigali Tech Hub",
            "contact_name": "Eric Mugisha",
            "phone": "0788300101",
            "email": "partners@kigalitechhub.rw",
            "location": "Kigali City Tower, Nyarugenge",
            "commission_pct": "8.00",
            "agreement_signed_on": today - timedelta(days=40),
        },
        {
            "name": "Akagera E-Mobility",
            "contact_name": "Sandrine Uwera",
            "phone": "0788300102",
            "email": "sales@akageraemobility.rw",
            "location": "Gikondo, Kicukiro",
            "commission_pct": "8.00",
            "agreement_signed_on": today - timedelta(days=34),
        },
        {
            "name": "Kigali Kitchen & Cold Chain",
            "contact_name": "Diane Keza",
            "phone": "0788300103",
            "email": "orders@kigalikitchen.rw",
            "location": "Gikondo Industrial Zone, Kicukiro",
            "commission_pct": "8.00",
            "agreement_signed_on": today - timedelta(days=28),
        },
        {
            "name": "Nyamirambo Tailoring Supplies",
            "contact_name": "Jean-Claude Habimana",
            "phone": "0788300104",
            "email": "hello@nyamirambotailoring.rw",
            "location": "Nyamirambo, Nyarugenge",
            "commission_pct": "7.50",
            "agreement_signed_on": today - timedelta(days=22),
        },
    ]
    result: dict[str, Distributor] = {}
    for row in rows:
        distributor = Distributor(**row)
        db.add(distributor)
        db.flush()
        result[distributor.name] = distributor
    return result


def _create_assets(db: Session, distributors: dict[str, Distributor]) -> dict[str, Asset]:
    rows = [
        {
            "distributor": "Kigali Tech Hub",
            "name": "Smartphone 128GB",
            "slug": "smartphone-128gb",
            "category": "digital",
            "tagline": "Your shop, wallet and delivery desk in one pocket.",
            "description": (
                "A reliable 128GB smartphone for mobile money agents, order takers and couriers. "
                "Use it to receive orders, accept MoMo payments and keep your customer list. "
                "Remote device management pauses the phone if an installment runs late and unlocks it as soon as you pay."
            ),
            "cash_price": 450_000,
            "default_term_months": 12,
            "units_in_stock": 5,
            "is_digital": True,
            "mdm_enabled": True,
            "image_url": "/assets/smartphone.svg",
            "income_use": "Mobile money agents, order takers and delivery couriers.",
            "income_lift_rwf": 45_000,
            "featured": True,
        },
        {
            "distributor": "Akagera E-Mobility",
            "name": "E-Moto 72V",
            "slug": "e-moto-72v",
            "category": "mobility",
            "tagline": "More trips, lower fuel costs, paid from daily fares.",
            "description": (
                "A 72V electric motorbike built for Kigali hills and daily delivery work. "
                "Swap the battery at partner swap stations and keep more of every fare. "
                "The bike is digitally connected, so remote lock and unlock work the same way as a smartphone."
            ),
            "cash_price": 1_450_000,
            "default_term_months": 12,
            "units_in_stock": 3,
            "is_digital": True,
            "mdm_enabled": True,
            "image_url": "/assets/e-moto.svg",
            "income_use": "Moto-taxi riders and delivery couriers.",
            "income_lift_rwf": 120_000,
            "featured": True,
        },
        {
            "distributor": "Kigali Kitchen & Cold Chain",
            "name": "Commercial Blender",
            "slug": "commercial-blender",
            "category": "food",
            "tagline": "Serve more juice. Stop renting a blender down the road.",
            "description": (
                "A heavy-duty 2L commercial blender for juice bars, smoothie stands and small restaurants. "
                "Crush ice, blend fresh fruit and serve faster during the morning and lunch rush. "
                "No remote lock: this asset is backed by your MoMo cashflow score and a guarantor."
            ),
            "cash_price": 320_000,
            "default_term_months": 9,
            "units_in_stock": 5,
            "is_digital": False,
            "mdm_enabled": False,
            "image_url": "/assets/blender.svg",
            "income_use": "Juice bars, smoothie stands and small restaurants.",
            "income_lift_rwf": 55_000,
            "featured": True,
        },
        {
            "distributor": "Nyamirambo Tailoring Supplies",
            "name": "Industrial Sewing Machine",
            "slug": "industrial-sewing-machine",
            "category": "tailoring",
            "tagline": "Take the bulk order. Finish it on your own machine.",
            "description": (
                "A straight-stitch industrial sewing machine for tailors and kitenge workshops. "
                "Sew uniforms, dresses and bulk orders without paying a friend per piece. "
                "Backed by a guarantor and your six-month MoMo cashflow record."
            ),
            "cash_price": 520_000,
            "default_term_months": 9,
            "units_in_stock": 4,
            "is_digital": False,
            "mdm_enabled": False,
            "image_url": "/assets/sewing-machine.svg",
            "income_use": "Tailors and kitenge workshops taking more orders.",
            "income_lift_rwf": 80_000,
            "featured": True,
        },
        {
            "distributor": "Kigali Kitchen & Cold Chain",
            "name": "Chest Freezer 300L",
            "slug": "chest-freezer-300l",
            "category": "food",
            "tagline": "Keep drinks cold and stock ready for the evening rush.",
            "description": (
                "A 300L glass-top chest freezer for drinks vendors, fish sellers and small shops. "
                "Buy stock in larger, cheaper batches and sell cold drinks all day. "
                "Backed by a guarantor and your MoMo cashflow score."
            ),
            "cash_price": 900_000,
            "default_term_months": 12,
            "units_in_stock": 4,
            "is_digital": False,
            "mdm_enabled": False,
            "image_url": "/assets/freezer.svg",
            "income_use": "Drinks vendors, fish sellers and small shops.",
            "income_lift_rwf": 70_000,
            "featured": False,
        },
        {
            "distributor": "Kigali Tech Hub",
            "name": "Solar Kiosk Kit 300W",
            "slug": "solar-kiosk-kit",
            "category": "energy",
            "tagline": "Power your kiosk through the rainy season.",
            "description": (
                "A 300W solar panel, battery and LED lighting kit for barbershops, salons and kiosks. "
                "Keep clippers, lights and a phone charging point running when the grid drops. "
                "Backed by a guarantor and your MoMo cashflow score."
            ),
            "cash_price": 780_000,
            "default_term_months": 12,
            "units_in_stock": 4,
            "is_digital": False,
            "mdm_enabled": False,
            "image_url": "/assets/solar-kit.svg",
            "income_use": "Barbershops, salons and kiosks that need reliable power.",
            "income_lift_rwf": 45_000,
            "featured": False,
        },
        {
            "distributor": "Kigali Tech Hub",
            "name": "Tablet 10-inch",
            "slug": "tablet-10-inch",
            "category": "digital",
            "tagline": "Track stock, orders and mobile money at the counter.",
            "description": (
                "A 10-inch tablet for agents, pharmacies and boutiques that want one clean place to track stock and orders. "
                "Remote device management applies, so the tablet can be paused and unlocked remotely."
            ),
            "cash_price": 380_000,
            "default_term_months": 9,
            "units_in_stock": 6,
            "is_digital": True,
            "mdm_enabled": True,
            "image_url": "/assets/tablet.svg",
            "income_use": "Agents, pharmacies and boutiques that track stock and orders.",
            "income_lift_rwf": 35_000,
            "featured": False,
        },
    ]
    result: dict[str, Asset] = {}
    for row in rows:
        asset = Asset(
            distributor_id=distributors[row["distributor"]].id,
            name=row["name"],
            slug=row["slug"],
            category=row["category"],
            tagline=row["tagline"],
            description=row["description"],
            cash_price=row["cash_price"],
            default_term_months=row["default_term_months"],
            units_in_stock=row["units_in_stock"],
            is_digital=row["is_digital"],
            mdm_enabled=row["mdm_enabled"],
            image_url=row["image_url"],
            income_use=row["income_use"],
            income_lift_rwf=row["income_lift_rwf"],
            featured=row["featured"],
        )
        db.add(asset)
        db.flush()
        result[asset.slug] = asset
    return result


def _create_customer(
    db: Session,
    *,
    full_name: str,
    phone: str,
    national_id: str,
    occupation: str,
    business_location: str,
    monthly_income: int,
    pin: str = "1234",
) -> User:
    user = User(
        role="customer",
        full_name=full_name,
        phone=normalize_phone(phone),
        national_id=normalize_national_id(national_id),
        occupation=occupation,
        business_location=business_location,
        monthly_income=monthly_income,
        pin_hash=hash_secret(pin),
    )
    db.add(user)
    db.flush()
    return user


def _make_application(
    db: Session,
    *,
    user: User,
    asset: Asset,
    down_payment_pct: float,
    term_months: int,
    frequency: str,
    momo_inflow: int,
    momo_low: int,
    momo_outflow: int,
    momo_tx: int,
    momo_months: int,
    guarantor_name: str,
    guarantor_phone: str,
    guarantor_relationship: str,
    created_on: date,
    status: str = "submitted",
) -> Application:
    quote = calculate_quote(asset, down_payment_pct, term_months, frequency)
    guarantor_check = validate_guarantor(
        guarantor_name, guarantor_phone, guarantor_relationship, True, user.phone
    )
    score = score_cashflow(
        monthly_inflow=momo_inflow,
        low_month_inflow=momo_low,
        monthly_outflow=momo_outflow,
        monthly_transactions=momo_tx,
        statement_months=momo_months,
        monthly_equivalent=quote["monthly_equivalent"],
        guarantor_verified=guarantor_check["verified"],
    )
    application = Application(
        application_ref="TMP-SEED",
        user_id=user.id,
        asset_id=asset.id,
        down_payment_pct=quote["down_payment_pct"],
        term_months=quote["months"],
        frequency=quote["frequency"],
        cash_price=quote["cash_price"],
        down_payment=quote["down_payment"],
        financed_amount=quote["financed_amount"],
        markup_pct=quote["markup_pct"],
        markup_amount=quote["markup_amount"],
        total_payable=quote["total_payable"],
        installment_count=quote["installment_count"],
        installment_amount=quote["installment_amount"],
        last_installment_amount=quote["last_installment_amount"],
        monthly_equivalent=quote["monthly_equivalent"],
        momo_avg_monthly_inflow=momo_inflow,
        momo_low_month_inflow=momo_low,
        momo_avg_monthly_outflow=momo_outflow,
        momo_avg_transactions=momo_tx,
        momo_statement_months=momo_months,
        score=score["score"],
        risk_band=score["risk_band"],
        score_factors={"summary": score["summary"], "factors": score["factors"]},
        recommendation=score["recommendation"],
        affordability_ratio=score["affordability_ratio"],
        status="submitted",
        created_at=_local_dt(created_on, 9),
    )
    db.add(application)
    db.flush()
    application.application_ref = f"KORA-APP-{1000 + application.id}"
    db.add(
        Guarantor(
            application_id=application.id,
            full_name=guarantor_name,
            phone=normalize_phone(guarantor_phone),
            relationship_to_applicant=guarantor_relationship,
            consented=True,
        )
    )
    return application


def _seed_paid_installments(db: Session, contract, paid_count: int) -> None:
    installments = sorted(contract.installments, key=lambda item: item.sequence)
    last_paid_at = None
    for inst in installments[:paid_count]:
        paid_at = _local_dt(inst.due_date, 12)
        payment = Payment(
            payment_ref="TMP-SEED",
            contract_id=contract.id,
            customer_id=contract.user_id,
            amount=inst.amount,
            currency="RWF",
            phone=contract.user.phone or "",
            provider="mock",
            provider_ref=f"SIM-SEED-{contract.id}-{inst.sequence}",
            status="successful",
            simulated=True,
            raw_response={"seeded": True},
            initiated_at=paid_at - timedelta(minutes=3),
            completed_at=paid_at,
        )
        db.add(payment)
        db.flush()
        payment.payment_ref = f"KORA-PAY-{5000 + payment.id}"
        inst.amount_paid = inst.amount
        inst.status = "paid"
        inst.paid_at = paid_at
        db.add(PaymentAllocation(payment_id=payment.id, installment_id=inst.id, amount=inst.amount))
        contract.amount_paid += inst.amount
        last_paid_at = paid_at

    unpaid = installments[paid_count:]
    contract.installments_paid = paid_count
    contract.last_payment_at = last_paid_at
    if unpaid:
        contract.next_due_date = unpaid[0].due_date
    else:
        contract.next_due_date = None
        contract.status = "completed"
        contract.completed_at = last_paid_at
    db.flush()


def seed_database(reset: bool = False) -> dict:
    if reset and settings.is_production:
        raise RuntimeError("Refusing to reset the database in production.")
    if reset:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        existing = db.scalar(select(func.count(User.id))) or 0
        if existing:
            return {"seeded": False, "reason": "Database already has users. Use --reset to rebuild demo data."}

        today = kigali_today()

        admin = User(
            role="admin",
            full_name="Kora Operations",
            email=settings.demo_admin_email.lower(),
            password_hash=hash_secret(settings.demo_admin_password),
        )
        db.add(admin)
        db.flush()

        distributors = _create_distributors(db)
        assets = _create_assets(db, distributors)

        amina = _create_customer(
            db,
            full_name="Amina Uwase",
            phone=settings.demo_customer_phone,
            national_id="1199580012345678",
            occupation="Juice bar owner",
            business_location="Kimironko Market, Gasabo",
            monthly_income=210_000,
            pin=settings.demo_customer_pin,
        )
        jean = _create_customer(
            db,
            full_name="Jean Niyonzima",
            phone="0788654321",
            national_id="1199280012345679",
            occupation="Moto-taxi rider and courier",
            business_location="Remera, Gasabo",
            monthly_income=300_000,
        )
        claudine = _create_customer(
            db,
            full_name="Claudine Mukamana",
            phone="0722334455",
            national_id="1200080012345670",
            occupation="Tailor",
            business_location="Nyamirambo, Nyarugenge",
            monthly_income=240_000,
        )
        eric = _create_customer(
            db,
            full_name="Eric Habimana",
            phone="0788776655",
            national_id="1199080012345681",
            occupation="Moto-taxi rider",
            business_location="Kicukiro Centre",
            monthly_income=330_000,
        )
        diane = _create_customer(
            db,
            full_name="Diane Ingabire",
            phone="0788112233",
            national_id="1199680012345601",
            occupation="Boutique owner",
            business_location="Nyabugogo, Nyarugenge",
            monthly_income=180_000,
        )
        patrick = _create_customer(
            db,
            full_name="Patrick Nshimiyimana",
            phone="0788223344",
            national_id="1199780012345602",
            occupation="Drinks vendor",
            business_location="Nyamirambo, Nyarugenge",
            monthly_income=210_000,
        )
        solange = _create_customer(
            db,
            full_name="Solange Umutoni",
            phone="0722445566",
            national_id="1199880012345603",
            occupation="Salon owner",
            business_location="Gikondo, Kicukiro",
            monthly_income=160_000,
        )

        # 1. Amina: blender, 8 of 36 weekly installments paid, next due in 2 days.
        blender = assets["commercial-blender"]
        app_amina = _make_application(
            db,
            user=amina,
            asset=blender,
            down_payment_pct=15,
            term_months=9,
            frequency="weekly",
            momo_inflow=195_000,
            momo_low=160_000,
            momo_outflow=95_000,
            momo_tx=58,
            momo_months=6,
            guarantor_name="Grace Uwase",
            guarantor_phone="0788990011",
            guarantor_relationship="Sister",
            created_on=today - timedelta(days=63),
        )
        app_amina.status = "approved"
        app_amina.decision_note = "Approved under the pilot credit rule."
        app_amina.decided_by_user_id = admin.id
        app_amina.decided_at = _local_dt(today - timedelta(days=62), 11)
        blender.units_in_stock -= 1
        contract_amina = create_contract_for_application(db, app_amina, start_date=today - timedelta(days=61))
        _seed_paid_installments(db, contract_amina, 8)

        # 2. Jean: smartphone, daily, next installment is a few days overdue. The job locks it below.
        phone_asset = assets["smartphone-128gb"]
        app_jean = _make_application(
            db,
            user=jean,
            asset=phone_asset,
            down_payment_pct=15,
            term_months=12,
            frequency="daily",
            momo_inflow=240_000,
            momo_low=205_000,
            momo_outflow=130_000,
            momo_tx=72,
            momo_months=6,
            guarantor_name="Alice Niyonzima",
            guarantor_phone="0788990022",
            guarantor_relationship="Spouse",
            created_on=today - timedelta(days=132),
        )
        app_jean.status = "approved"
        app_jean.decision_note = "Approved under the pilot credit rule."
        app_jean.decided_by_user_id = admin.id
        app_jean.decided_at = _local_dt(today - timedelta(days=131), 11)
        phone_asset.units_in_stock -= 1
        jean_start = today - timedelta(days=130)
        jean_due_dates = generate_due_dates(jean_start, "daily", 312)
        jean_cutoff = today - timedelta(days=3)
        jean_paid_count = sum(1 for due in jean_due_dates if due < jean_cutoff)
        contract_jean = create_contract_for_application(db, app_jean, start_date=jean_start)
        _seed_paid_installments(db, contract_jean, jean_paid_count)

        # 3. Claudine: sewing machine, fully paid off (completed contract).
        sewing = assets["industrial-sewing-machine"]
        app_claudine = _make_application(
            db,
            user=claudine,
            asset=sewing,
            down_payment_pct=15,
            term_months=6,
            frequency="weekly",
            momo_inflow=250_000,
            momo_low=210_000,
            momo_outflow=120_000,
            momo_tx=55,
            momo_months=6,
            guarantor_name="Chantal Mukamana",
            guarantor_phone="0788990033",
            guarantor_relationship="Cooperative member",
            created_on=today - timedelta(days=300),
        )
        app_claudine.status = "approved"
        app_claudine.decision_note = "Approved under the pilot credit rule."
        app_claudine.decided_by_user_id = admin.id
        app_claudine.decided_at = _local_dt(today - timedelta(days=299), 11)
        sewing.units_in_stock -= 1
        contract_claudine = create_contract_for_application(db, app_claudine, start_date=today - timedelta(days=290))
        _seed_paid_installments(db, contract_claudine, 24)

        # 4. Eric: e-moto, daily, in good standing and due soon.
        emoto = assets["e-moto-72v"]
        app_eric = _make_application(
            db,
            user=eric,
            asset=emoto,
            down_payment_pct=20,
            term_months=12,
            frequency="daily",
            momo_inflow=360_000,
            momo_low=300_000,
            momo_outflow=180_000,
            momo_tx=85,
            momo_months=6,
            guarantor_name="Samuel Habimana",
            guarantor_phone="0788990044",
            guarantor_relationship="Brother",
            created_on=today - timedelta(days=22),
        )
        app_eric.status = "approved"
        app_eric.decision_note = "Approved under the pilot credit rule."
        app_eric.decided_by_user_id = admin.id
        app_eric.decided_at = _local_dt(today - timedelta(days=21), 11)
        emoto.units_in_stock -= 1
        eric_start = today - timedelta(days=20)
        eric_due_dates = generate_due_dates(eric_start, "daily", 312)
        eric_paid_count = sum(1 for due in eric_due_dates if due <= today)
        contract_eric = create_contract_for_application(db, app_eric, start_date=eric_start)
        _seed_paid_installments(db, contract_eric, eric_paid_count)

        # Pending applications for the admin review queue.
        _make_application(
            db,
            user=diane,
            asset=assets["tablet-10-inch"],
            down_payment_pct=15,
            term_months=9,
            frequency="weekly",
            momo_inflow=155_000,
            momo_low=120_000,
            momo_outflow=80_000,
            momo_tx=48,
            momo_months=6,
            guarantor_name="Clarisse Ingabire",
            guarantor_phone="0788990055",
            guarantor_relationship="Sister",
            created_on=today - timedelta(days=1),
        )
        _make_application(
            db,
            user=patrick,
            asset=assets["chest-freezer-300l"],
            down_payment_pct=15,
            term_months=12,
            frequency="weekly",
            momo_inflow=210_000,
            momo_low=150_000,
            momo_outflow=120_000,
            momo_tx=45,
            momo_months=6,
            guarantor_name="Odette Mukamana",
            guarantor_phone="0788990066",
            guarantor_relationship="Cooperative member",
            created_on=today - timedelta(days=2),
        )
        _make_application(
            db,
            user=solange,
            asset=assets["solar-kiosk-kit"],
            down_payment_pct=15,
            term_months=12,
            frequency="weekly",
            momo_inflow=140_000,
            momo_low=90_000,
            momo_outflow=85_000,
            momo_tx=32,
            momo_months=5,
            guarantor_name="Emmanuel Gasana",
            guarantor_phone="0722990077",
            guarantor_relationship="Neighbour",
            created_on=today - timedelta(days=2),
        )

        # Use the real job once so the overdue/locked state and message logs are consistent.
        job_summary = run_overdue_check(db, today=today)
        db.commit()

        return {
            "seeded": True,
            "distributors": len(distributors),
            "assets": len(assets),
            "customers": 7,
            "applications": 7,
            "contracts": 4,
            "pending_applications": 3,
            "job_summary": job_summary,
        }


def seed_if_empty() -> None:
    try:
        summary = seed_database(reset=False)
    except Exception as exc:  # pragma: no cover - startup should not crash if seeding fails
        print(f"seed_if_empty skipped: {exc}", flush=True)
        return
    if summary.get("seeded"):
        print("seed_if_empty:", json.dumps(summary), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Kora demo data.")
    parser.add_argument("--reset", action="store_true", help="Drop all tables and rebuild demo data.")
    args = parser.parse_args()
    summary = seed_database(reset=args.reset)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
