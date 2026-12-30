from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..models import Application, Asset, Contract, Payment, PaymentAllocation, User
from ..services.auth_service import require_customer
from ..services.serializers import (
    serialize_application,
    serialize_contract,
    serialize_payment,
    serialize_user,
)
from ..utils import kigali_today

router = APIRouter(prefix="/me", tags=["customer portal"])


@router.get("/dashboard")
def customer_dashboard(
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
) -> dict:
    today = kigali_today()
    contracts = db.scalars(
        select(Contract)
        .where(Contract.user_id == user.id)
        .options(
            selectinload(Contract.asset),
            selectinload(Contract.installments),
            selectinload(Contract.lock_events),
        )
        .order_by(Contract.created_at.desc())
    ).all()
    active = [c for c in contracts if c.status == "active"]
    completed = [c for c in contracts if c.status == "completed"]

    active_serialized = [serialize_contract(c, today=today) for c in active]
    completed_serialized = [serialize_contract(c, today=today) for c in completed]
    primary = active_serialized[0] if active_serialized else (completed_serialized[0] if completed_serialized else None)

    applications = db.scalars(
        select(Application)
        .where(Application.user_id == user.id)
        .options(
            selectinload(Application.user),
            selectinload(Application.asset).selectinload(Asset.distributor),
            selectinload(Application.guarantor),
            selectinload(Application.contract),
        )
        .order_by(Application.created_at.desc())
        .limit(5)
    ).all()

    payments = db.scalars(
        select(Payment)
        .where(Payment.customer_id == user.id)
        .options(selectinload(Payment.allocations).selectinload(PaymentAllocation.installment))
        .order_by(Payment.initiated_at.desc())
        .limit(8)
    ).all()

    summary = {
        "active_contracts": len(active_serialized),
        "completed_contracts": len(completed_serialized),
        "total_balance": sum(item["balance_remaining"] for item in active_serialized),
        "overdue_amount": sum(item["overdue_amount"] for item in active_serialized),
        "payable_now": sum(item["payable_now"] for item in active_serialized),
        "next_due_date": primary["next_due_date"] if primary and primary["status"] != "paid_off" else None,
    }

    return {
        "user": serialize_user(user),
        "summary": summary,
        "primary_contract": primary,
        "contracts": active_serialized,
        "completed_contracts": completed_serialized,
        "latest_application": serialize_application(applications[0], include_customer=False) if applications else None,
        "applications": [serialize_application(item, include_customer=False) for item in applications],
        "recent_payments": [serialize_payment(payment) for payment in payments],
    }
