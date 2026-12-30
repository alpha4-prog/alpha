from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..config.env import settings
from ..jobs.overdue_checker import run_overdue_check
from ..models import (
    Application,
    Asset,
    Contract,
    LockoutEvent,
    Payment,
    User,
)
from ..services.auth_service import require_admin
from ..services.lockout_service import LockoutError, send_lockout_command
from ..services.schedule_service import create_contract_for_application
from ..services.serializers import (
    compute_contract_status,
    serialize_application,
    serialize_contract,
    serialize_lock_event,
)
from ..utils import KIGALI, kigali_today, utcnow

router = APIRouter(prefix="/admin", tags=["admin"])


class DecisionRequest(BaseModel):
    action: Literal["approve", "reject"]
    note: str | None = None


class LockoutActionRequest(BaseModel):
    action: Literal["lock", "unlock"]
    reason: str | None = None


def _load_application(db: Session, application_id: int) -> Application | None:
    return db.scalar(
        select(Application)
        .where(Application.id == application_id)
        .options(
            selectinload(Application.user),
            selectinload(Application.asset).selectinload(Asset.distributor),
            selectinload(Application.guarantor),
            selectinload(Application.contract),
        )
    )


def _load_contract(db: Session, contract_id: int, *, lock: bool = False) -> Contract | None:
    query = (
        select(Contract)
        .where(Contract.id == contract_id)
        .options(
            selectinload(Contract.user),
            selectinload(Contract.asset),
            selectinload(Contract.installments),
            selectinload(Contract.lock_events),
        )
    )
    if lock:
        query = query.with_for_update()
    return db.scalar(query)


@router.get("/overview")
def admin_overview(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    today = kigali_today()
    contracts = db.scalars(
        select(Contract).options(
            selectinload(Contract.asset), selectinload(Contract.installments), selectinload(Contract.user)
        )
    ).all()
    active = [c for c in contracts if c.status == "active"]
    completed = [c for c in contracts if c.status == "completed"]
    payments = db.scalars(select(Payment).where(Payment.status == "successful")).all()

    due_installments = []
    for contract in contracts:
        for inst in contract.installments:
            if inst.status == "paid" or inst.due_date < today or inst.status == "overdue":
                due_installments.append(inst)
    on_time = sum(
        1
        for inst in due_installments
        if inst.status == "paid" and inst.paid_at and inst.paid_at.astimezone(KIGALI).date() <= inst.due_date
    )
    on_time_rate = round(on_time / len(due_installments) * 100, 1) if due_installments else 100.0

    collected_total = sum(p.amount for p in payments)
    month_start = today.replace(day=1)
    collected_this_month = sum(
        p.amount
        for p in payments
        if p.completed_at and p.completed_at.astimezone(KIGALI).date() >= month_start
    )

    month_keys: list[tuple[int, int]] = []
    for offset in range(5, -1, -1):
        month = today.month - offset
        year = today.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        month_keys.append((year, month))
    totals = {key: 0 for key in month_keys}
    for payment in payments:
        if payment.completed_at is None:
            continue
        local = payment.completed_at.astimezone(KIGALI)
        key = (local.year, local.month)
        if key in totals:
            totals[key] += payment.amount
    collections_by_month = [
        {
            "key": f"{year:04d}-{month:02d}",
            "label": date(year, month, 1).strftime("%b"),
            "amount": totals[(year, month)],
        }
        for year, month in month_keys
    ]

    status_counts = dict(db.execute(select(Application.status, func.count()).group_by(Application.status)).all())
    pending = int(status_counts.get("submitted", 0))
    approved = int(status_counts.get("approved", 0))
    rejected = int(status_counts.get("rejected", 0))

    pilot_deployed = sum(c.asset.cash_price for c in contracts)
    overdue_contracts = sum(
        1
        for c in active
        if compute_contract_status(c, c.installments, today) in {"overdue", "locked"}
    )
    due_soon_contracts = sum(
        1 for c in active if compute_contract_status(c, c.installments, today) == "due_soon"
    )

    return {
        "pilot": {
            "pilot_pool_rwf": settings.pilot_pool_rwf,
            "deployed_rwf": pilot_deployed,
            "available_rwf": max(0, settings.pilot_pool_rwf - pilot_deployed),
            "outstanding_balance_rwf": sum(c.total_payable - c.amount_paid for c in active),
            "collected_total_rwf": collected_total,
            "collected_this_month_rwf": collected_this_month,
            "on_time_rate_pct": on_time_rate,
            "active_contracts": len(active),
            "completed_contracts": len(completed),
            "overdue_contracts": overdue_contracts,
            "due_soon_contracts": due_soon_contracts,
            "locked_devices": sum(1 for c in active if c.lock_status == "locked"),
            "pending_applications": pending,
            "approved_applications": approved,
            "rejected_applications": rejected,
            "avg_ticket_rwf": round(pilot_deployed / len(contracts)) if contracts else 0,
            "installments_due_to_date": len(due_installments),
            "installments_paid_on_time": on_time,
        },
        "application_counts": {
            "all": pending + approved + rejected,
            "submitted": pending,
            "approved": approved,
            "rejected": rejected,
        },
        "collections_by_month": collections_by_month,
    }


@router.get("/applications")
def admin_applications(
    status_filter: str | None = Query(default=None, alias="status"),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    query = (
        select(Application)
        .options(
            selectinload(Application.user),
            selectinload(Application.asset).selectinload(Asset.distributor),
            selectinload(Application.guarantor),
            selectinload(Application.contract),
        )
        .order_by(case((Application.status == "submitted", 0), else_=1), Application.created_at.desc())
    )
    if status_filter and status_filter != "all":
        if status_filter not in {"submitted", "approved", "rejected"}:
            raise HTTPException(status_code=422, detail="Status filter must be all, submitted, approved or rejected.")
        query = query.where(Application.status == status_filter)
    applications = db.scalars(query).all()
    counts = dict(db.execute(select(Application.status, func.count()).group_by(Application.status)).all())
    count_map = {
        "all": sum(int(v) for v in counts.values()),
        "submitted": int(counts.get("submitted", 0)),
        "approved": int(counts.get("approved", 0)),
        "rejected": int(counts.get("rejected", 0)),
    }
    return {
        "applications": [serialize_application(app, include_customer=True) for app in applications],
        "counts": count_map,
    }


@router.get("/applications/{application_id}")
def admin_application_detail(
    application_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    application = _load_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return {"application": serialize_application(application, include_customer=True)}


@router.post("/applications/{application_id}/decision")
def decide_application(
    application_id: int,
    payload: DecisionRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    application = _load_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if application.status != "submitted":
        raise HTTPException(status_code=409, detail=f"This application was already {application.status}.")

    note = (payload.note or "").strip() or None
    if payload.action == "reject":
        application.status = "rejected"
        application.decision_note = note or "Did not meet the pilot credit rule."
        application.decided_by_user_id = admin.id
        application.decided_at = utcnow()
        db.commit()
        refreshed = _load_application(db, application.id)
        return {"application": serialize_application(refreshed, include_customer=True), "contract": None}

    asset = db.scalar(select(Asset).where(Asset.id == application.asset_id).with_for_update())
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    if asset.units_in_stock <= 0:
        raise HTTPException(status_code=409, detail="This asset is now out of stock. Reject the application or wait for restock.")

    asset.units_in_stock -= 1
    application.status = "approved"
    application.decision_note = note or "Approved under the pilot credit rule."
    application.decided_by_user_id = admin.id
    application.decided_at = utcnow()
    contract = create_contract_for_application(db, application, start_date=kigali_today())
    db.commit()

    refreshed_app = _load_application(db, application.id)
    refreshed_contract = _load_contract(db, contract.id)
    return {
        "application": serialize_application(refreshed_app, include_customer=True),
        "contract": serialize_contract(
            refreshed_contract, include_customer=True, include_lock_events=True, today=kigali_today()
        ),
    }


@router.get("/repayments")
def admin_repayments(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    today = kigali_today()
    contracts = db.scalars(
        select(Contract).options(
            selectinload(Contract.user),
            selectinload(Contract.asset),
            selectinload(Contract.installments),
            selectinload(Contract.lock_events),
        )
    ).all()
    items = [
        serialize_contract(c, include_customer=True, include_lock_events=True, today=today) for c in contracts
    ]
    items.sort(key=lambda item: (item["status"] == "paid_off", item["next_due_date"] or "9999-12-31", item["id"]))

    active = [item for item in items if item["status"] != "paid_off"]
    return {
        "contracts": items,
        "summary": {
            "active_contracts": len(active),
            "overdue_contracts": sum(1 for item in active if item["status"] in {"overdue", "locked"}),
            "locked_devices": sum(1 for item in active if item["lock_status"] == "locked"),
            "due_soon_contracts": sum(1 for item in active if item["status"] == "due_soon"),
            "completed_contracts": sum(1 for item in items if item["status"] == "paid_off"),
            "outstanding_balance_rwf": sum(item["balance_remaining"] for item in active),
            "payable_now_rwf": sum(item["payable_now"] for item in active),
        },
    }


@router.get("/contracts/{contract_id}")
def admin_contract_detail(
    contract_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    contract = _load_contract(db, contract_id)
    if contract is None:
        raise HTTPException(status_code=404, detail="Contract not found.")
    return {
        "contract": serialize_contract(
            contract,
            include_customer=True,
            include_schedule=True,
            include_lock_events=True,
            today=kigali_today(),
        )
    }


@router.get("/lockouts")
def admin_lockouts(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    today = kigali_today()
    contracts = db.scalars(
        select(Contract)
        .join(Contract.asset)
        .where(Asset.is_digital.is_(True), Asset.mdm_enabled.is_(True))
        .options(
            selectinload(Contract.user),
            selectinload(Contract.asset),
            selectinload(Contract.installments),
            selectinload(Contract.lock_events),
        )
    ).all()
    items = [
        serialize_contract(c, include_customer=True, include_lock_events=True, today=today) for c in contracts
    ]
    items.sort(key=lambda item: (item["lock_status"] != "locked", -item["overdue_days"], item["id"]))

    events = db.scalars(
        select(LockoutEvent)
        .options(selectinload(LockoutEvent.contract).selectinload(Contract.user))
        .order_by(LockoutEvent.id.desc())
        .limit(20)
    ).all()
    event_items = [
        {
            **serialize_lock_event(event),
            "contract_ref": event.contract.contract_ref if event.contract else None,
            "customer_name": event.contract.user.full_name if event.contract and event.contract.user else None,
        }
        for event in events
    ]
    return {
        "contracts": items,
        "events": event_items,
        "summary": {
            "digital_contracts": len(items),
            "locked": sum(1 for item in items if item["lock_status"] == "locked" and item["status"] != "paid_off"),
            "unlocked": sum(1 for item in items if item["lock_status"] == "unlocked" and item["status"] != "paid_off"),
            "overdue": sum(1 for item in items if item["status"] in {"overdue", "locked"}),
            "grace_days": settings.lockout_grace_days,
        },
    }


@router.post("/contracts/{contract_id}/lockout")
def admin_lockout_action(
    contract_id: int,
    payload: LockoutActionRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    contract = _load_contract(db, contract_id)
    if contract is None:
        raise HTTPException(status_code=404, detail="Contract not found.")
    if not (contract.asset.is_digital and contract.asset.mdm_enabled):
        raise HTTPException(
            status_code=400,
            detail="This is a physical asset without remote lock. Use guarantor and community follow-up instead.",
        )
    if contract.status != "active":
        raise HTTPException(status_code=409, detail="Completed contracts cannot be locked or unlocked.")
    if not contract.device_identifier:
        raise HTTPException(status_code=400, detail="This contract has no registered device identifier.")

    target_state = "locked" if payload.action == "lock" else "unlocked"
    if contract.lock_status == target_state:
        refreshed = _load_contract(db, contract.id)
        return {
            "contract": serialize_contract(
                refreshed, include_customer=True, include_lock_events=True, today=kigali_today()
            ),
            "event": None,
            "message": f"Device is already {target_state}.",
        }

    reason = (payload.reason or "").strip() or f"Manual {payload.action} by {admin.full_name}."
    try:
        response = send_lockout_command(payload.action, contract.device_identifier, contract.contract_ref, reason)
    except LockoutError as exc:
        db.add(
            LockoutEvent(
                contract_id=contract.id,
                action=payload.action,
                source="manual",
                reason=f"{reason} Error: {exc}",
                success=False,
                actor_user_id=admin.id,
            )
        )
        db.commit()
        raise HTTPException(status_code=502, detail=f"Device gateway error: {exc}") from exc

    event = LockoutEvent(
        contract_id=contract.id,
        action=payload.action,
        source="manual",
        reason=reason,
        success=bool(response.get("success")),
        provider_ref=response.get("provider_ref"),
        actor_user_id=admin.id,
    )
    if contract.lock_status != target_state:
        if payload.action == "lock":
            contract.lock_status = "locked"
            contract.locked_at = utcnow()
        else:
            contract.lock_status = "unlocked"
            contract.locked_at = None
    db.add(event)
    db.commit()

    refreshed = _load_contract(db, contract.id)
    return {
        "contract": serialize_contract(
            refreshed, include_customer=True, include_lock_events=True, today=kigali_today()
        ),
        "event": serialize_lock_event(event),
        "message": "Device paused." if payload.action == "lock" else "Device unlocked.",
    }


@router.post("/jobs/overdue-check")
def trigger_overdue_check(_: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    summary = run_overdue_check(db)
    return {"summary": summary, "message": "Daily check completed."}
