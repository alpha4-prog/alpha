import math
import uuid
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from ..models import Application, Asset, Contract, Installment
from ..utils import kigali_today, to_float


def _validate(asset: Asset, down_payment_pct: float, months: int, frequency: str) -> None:
    if frequency not in {"daily", "weekly"}:
        raise ValueError("Frequency must be 'daily' or 'weekly'.")
    if months not in (6, 9, 12) or months not in list(asset.terms or []):
        raise ValueError("Term must be one of the asset's allowed terms.")
    if not (to_float(asset.min_down_pct) - 0.001 <= down_payment_pct <= to_float(asset.max_down_pct) + 0.001):
        raise ValueError(
            f"Down payment must be between {to_float(asset.min_down_pct):.0f}% and {to_float(asset.max_down_pct):.0f}%."
        )


def calculate_quote(asset: Asset, down_payment_pct: float, months: int, frequency: str) -> dict:
    """Transparent flat-markup quote. All amounts are whole RWF."""
    _validate(asset, down_payment_pct, months, frequency)
    down_pct = round(float(down_payment_pct), 2)
    markup_pct = to_float(asset.markup_for(months))

    # Down payment is rounded to the nearest RWF 100 for easy cash handling.
    down_payment = int(round(asset.cash_price * down_pct / 100.0 / 100.0)) * 100
    financed_amount = asset.cash_price - down_payment
    markup_amount = int(round(financed_amount * markup_pct / 100.0))
    total_payable = financed_amount + markup_amount
    installment_count = months * (26 if frequency == "daily" else 4)
    installment_amount = total_payable // installment_count
    last_installment_amount = total_payable - installment_amount * (installment_count - 1)

    return {
        "cash_price": asset.cash_price,
        "down_payment_pct": down_pct,
        "down_payment": down_payment,
        "financed_amount": financed_amount,
        "markup_pct": markup_pct,
        "markup_amount": markup_amount,
        "total_payable": total_payable,
        "total_cost": down_payment + total_payable,
        "installment_count": installment_count,
        "installment_amount": installment_amount,
        "last_installment_amount": last_installment_amount,
        "monthly_equivalent": math.ceil(total_payable / months),
        "frequency": frequency,
        "months": months,
        "payments_per_month": 26 if frequency == "daily" else 4,
        "term_label": f"{installment_count} {'daily' if frequency == 'daily' else 'weekly'} payments over {months} months",
    }


def _next_daily_day(day: date) -> date:
    candidate = day + timedelta(days=1)
    while candidate.weekday() == 6:  # No Sunday collections.
        candidate += timedelta(days=1)
    return candidate


def advance_due_date(current: date, frequency: str) -> date:
    if frequency == "daily":
        return _next_daily_day(current)
    return current + timedelta(days=7)


def generate_due_dates(start_date: date, frequency: str, count: int) -> list[date]:
    dates: list[date] = []
    current = start_date
    for _ in range(count):
        current = advance_due_date(current, frequency)
        dates.append(current)
    return dates


def first_due_date(start_date: date, frequency: str) -> date:
    return advance_due_date(start_date, frequency)


def create_contract_for_application(
    db: Session, application: Application, start_date: date | None = None
) -> Contract:
    """Create the hire-purchase contract and its installment schedule. Caller commits."""
    asset = application.asset
    start = start_date or kigali_today()
    due_dates = generate_due_dates(start, application.frequency, application.installment_count)
    is_locked = bool(asset.is_digital and asset.mdm_enabled)

    contract = Contract(
        contract_ref=f"TMP-{uuid.uuid4().hex[:12]}",
        application_id=application.id,
        user_id=application.user_id,
        asset_id=application.asset_id,
        principal=application.financed_amount,
        down_payment=application.down_payment,
        markup_pct=application.markup_pct,
        markup_amount=application.markup_amount,
        total_payable=application.total_payable,
        installment_count=application.installment_count,
        installment_amount=application.installment_amount,
        last_installment_amount=application.last_installment_amount,
        frequency=application.frequency,
        term_months=application.term_months,
        start_date=start,
        end_date=due_dates[-1],
        next_due_date=due_dates[0],
        status="active",
        lock_status="unlocked" if is_locked else "not_applicable",
    )
    db.add(contract)
    db.flush()
    contract.contract_ref = f"KORA-HP-{2000 + contract.id}"
    if is_locked:
        contract.device_identifier = f"KORA-{asset.slug[:10].upper()}-{contract.id:04d}"

    for sequence, due_date in enumerate(due_dates, start=1):
        amount = (
            application.last_installment_amount
            if sequence == application.installment_count
            else application.installment_amount
        )
        db.add(
            Installment(
                contract_id=contract.id,
                sequence=sequence,
                due_date=due_date,
                amount=amount,
                amount_paid=0,
                status="scheduled",
            )
        )
    db.flush()
    db.refresh(contract)
    return contract
