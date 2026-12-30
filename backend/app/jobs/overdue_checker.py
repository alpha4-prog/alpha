"""Daily overdue checker: marks late installments, sends reminders and requests device locks."""

import json
from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config.db import SessionLocal
from ..config.env import settings
from ..models import Contract, LockoutEvent, MessageLog
from ..services.lockout_service import LockoutError, send_lockout_command
from ..services.messaging_service import send_whatsapp
from ..utils import KIGALI, kigali_today, utcnow


def _format_rwf(amount: int) -> str:
    return f"RWF {amount:,}"


def _message_exists(db: Session, dedupe_key: str) -> bool:
    return db.scalar(select(MessageLog.id).where(MessageLog.dedupe_key == dedupe_key)) is not None


def _record_message(
    db: Session,
    *,
    contract: Contract,
    installment_id: int | None,
    template: str,
    body: str,
    today: date,
    dedupe_key: str,
) -> bool:
    if _message_exists(db, dedupe_key):
        return False
    result = send_whatsapp(contract.user.phone or "", body)
    db.add(
        MessageLog(
            customer_id=contract.user_id,
            contract_id=contract.id,
            installment_id=installment_id,
            channel=result.get("channel", "whatsapp"),
            template=template,
            to_phone=contract.user.phone or "",
            body=body,
            status=result["status"],
            provider_ref=result.get("provider_ref"),
            dedupe_key=dedupe_key,
            sent_for_date=today,
        )
    )
    return True


def run_overdue_check(db: Session | None = None, today: date | None = None) -> dict:
    """Run one overdue pass. Safe to run more than once per day (messages are de-duplicated)."""
    own_session = db is None
    if db is None:
        db = SessionLocal()
    today = today or kigali_today()
    result = {
        "run_date": today.isoformat(),
        "checked_contracts": 0,
        "reminders_sent": 0,
        "overdue_marked": 0,
        "locked": 0,
        "unlocked": 0,
        "errors": [],
    }

    try:
        contracts = db.scalars(
            select(Contract)
            .where(Contract.status == "active")
            .options(
                selectinload(Contract.installments),
                selectinload(Contract.asset),
                selectinload(Contract.user),
            )
            .order_by(Contract.id)
        ).all()
        result["checked_contracts"] = len(contracts)
        reminder_date = today + timedelta(days=settings.reminder_days_before)

        for contract in contracts:
            asset = contract.asset
            user = contract.user
            unpaid = sorted((i for i in contract.installments if i.status != "paid"), key=lambda item: item.sequence)
            if not unpaid:
                continue

            # 1. Friendly reminder before the due date.
            for inst in unpaid:
                if inst.due_date == reminder_date:
                    body = (
                        f"Kora reminder: {_format_rwf(inst.amount - inst.amount_paid)} for your "
                        f"{asset.name} is due tomorrow ({inst.due_date.strftime('%d %b %Y')}). "
                        f"Pay from your dashboard: {settings.frontend_base_url}/dashboard"
                    )
                    key = f"due-soon:{inst.id}:{today.isoformat()}"
                    if _record_message(
                        db,
                        contract=contract,
                        installment_id=inst.id,
                        template="due_soon_24h",
                        body=body,
                        today=today,
                        dedupe_key=key,
                    ):
                        result["reminders_sent"] += 1

            # 2. Mark overdue installments.
            for inst in unpaid:
                if inst.due_date < today and inst.status != "overdue":
                    inst.status = "overdue"
                    result["overdue_marked"] += 1

            overdue = [i for i in unpaid if i.due_date < today or i.status == "overdue"]
            if not overdue:
                contract.overdue_days = 0
                contract.next_due_date = unpaid[0].due_date
                # If a previous lockout is still active without any overdue balance, release it.
                if contract.lock_status == "locked" and asset.is_digital and asset.mdm_enabled and contract.device_identifier:
                    try:
                        response = send_lockout_command(
                            "unlock", contract.device_identifier, contract.contract_ref, "No overdue balance."
                        )
                        db.add(
                            LockoutEvent(
                                contract_id=contract.id,
                                action="unlock",
                                source="system",
                                reason="No overdue balance at daily check.",
                                success=True,
                                provider_ref=response.get("provider_ref"),
                            )
                        )
                        contract.lock_status = "unlocked"
                        contract.locked_at = None
                        result["unlocked"] += 1
                    except LockoutError as exc:
                        result["errors"].append(f"{contract.contract_ref}: {exc}")
                continue

            earliest = min(i.due_date for i in overdue)
            days_late = (today - earliest).days
            contract.overdue_days = days_late
            contract.next_due_date = unpaid[0].due_date
            overdue_amount = sum(i.amount - i.amount_paid for i in overdue)

            # 3. Overdue reminder during the grace window and then weekly.
            if days_late in {1, 2, 3} or (days_late >= 7 and days_late % 7 == 0):
                suffix = ""
                if asset.is_digital and asset.mdm_enabled:
                    if contract.lock_status == "locked":
                        suffix = " Your device is paused. Clear the overdue amount to unlock it instantly."
                    else:
                        remaining_grace = max(0, settings.lockout_grace_days - days_late)
                        suffix = (
                            f" Your device will pause after {remaining_grace} more day(s) overdue."
                            if remaining_grace > 0
                            else " Your device may be paused today."
                        )
                body = (
                    f"Kora: {_format_rwf(overdue_amount)} is overdue on your {asset.name} "
                    f"({days_late} day(s) late). Pay now from {settings.frontend_base_url}/dashboard.{suffix}"
                )
                key = f"overdue:{contract.id}:{today.isoformat()}"
                if _record_message(
                    db,
                    contract=contract,
                    installment_id=overdue[0].id,
                    template="overdue_notice",
                    body=body,
                    today=today,
                    dedupe_key=key,
                ):
                    result["reminders_sent"] += 1

            # 4. Pause digital devices once the grace period is over.
            if (
                asset.is_digital
                and asset.mdm_enabled
                and contract.device_identifier
                and days_late >= settings.lockout_grace_days
                and contract.lock_status != "locked"
            ):
                reason = f"{days_late} days overdue on {contract.contract_ref}. Overdue balance {_format_rwf(overdue_amount)}."
                try:
                    response = send_lockout_command("lock", contract.device_identifier, contract.contract_ref, reason)
                    contract.lock_status = "locked"
                    contract.locked_at = utcnow()
                    db.add(
                        LockoutEvent(
                            contract_id=contract.id,
                            action="lock",
                            source="auto",
                            reason=reason,
                            success=True,
                            provider_ref=response.get("provider_ref"),
                        )
                    )
                    result["locked"] += 1
                except LockoutError as exc:
                    db.add(
                        LockoutEvent(
                            contract_id=contract.id,
                            action="lock",
                            source="auto",
                            reason=f"{reason} Error: {exc}",
                            success=False,
                        )
                    )
                    result["errors"].append(f"{contract.contract_ref}: {exc}")

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        if own_session:
            db.close()
    return result


_scheduler: BackgroundScheduler | None = None


def _scheduled_run() -> None:
    try:
        summary = run_overdue_check()
        print("overdue_checker:", json.dumps(summary), flush=True)
    except Exception as exc:  # Keep the scheduler alive if one run fails.
        print(f"overdue_checker failed: {exc}", flush=True)


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    scheduler = BackgroundScheduler(timezone=KIGALI)
    scheduler.add_job(
        _scheduled_run,
        trigger="cron",
        hour=settings.overdue_job_hour,
        minute=settings.overdue_job_minute,
        id="kora_overdue_checker",
        replace_existing=True,
        max_instances=1,
    )
    scheduler.start()
    _scheduler = scheduler
    return scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None


if __name__ == "__main__":
    print(json.dumps(run_overdue_check(), indent=2))
