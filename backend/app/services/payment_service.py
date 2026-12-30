import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config.env import settings
from ..models import Contract, Installment, LockoutEvent, Payment, PaymentAllocation
from ..utils import kigali_today, normalize_phone, utcnow
from .lockout_service import LockoutError, send_lockout_command
from .momo_service import PaymentProviderError, momo_provider


class PaymentError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _load_contract(db: Session, contract_id: int) -> Contract:
    contract = db.scalar(
        select(Contract)
        .where(Contract.id == contract_id)
        .options(
            selectinload(Contract.installments),
            selectinload(Contract.asset),
            selectinload(Contract.lock_events),
        )
    )
    if contract is None:
        raise PaymentError("Contract not found.", 404)
    return contract


def payable_installments(contract: Contract, today=None) -> list[Installment]:
    today = today or kigali_today()
    unpaid = sorted((i for i in contract.installments if i.status != "paid"), key=lambda item: item.sequence)
    due_now = [i for i in unpaid if i.due_date <= today or i.status == "overdue"]
    return due_now if due_now else unpaid[:1]


def _attempt_unlock(db: Session, contract: Contract, source: str, reason: str) -> None:
    if not (contract.asset.is_digital and contract.asset.mdm_enabled):
        return
    if contract.lock_status != "locked" or not contract.device_identifier:
        return
    try:
        result = send_lockout_command("unlock", contract.device_identifier, contract.contract_ref, reason)
        success = bool(result.get("success"))
        provider_ref = result.get("provider_ref")
    except LockoutError as exc:
        success = False
        provider_ref = None
        reason = f"{reason} ({exc})"
    if success:
        contract.lock_status = "unlocked"
        contract.locked_at = None
    db.add(
        LockoutEvent(
            contract_id=contract.id,
            action="unlock",
            source=source,
            reason=reason,
            success=success,
            provider_ref=provider_ref,
        )
    )
    db.commit()


def initiate_payment(db: Session, contract: Contract, phone: str | None = None) -> Payment:
    if contract.status != "active":
        raise PaymentError("This contract has no active balance to pay.", 409)

    normalized_phone = normalize_phone(phone or contract.user.phone or "")
    now = utcnow()

    # Expire a stale pending request so the customer can try again.
    pending = db.scalars(
        select(Payment)
        .where(Payment.contract_id == contract.id, Payment.status == "pending")
        .order_by(Payment.initiated_at.desc())
    ).first()
    if pending is not None:
        age = now - pending.initiated_at
        if age < timedelta(minutes=15):
            raise PaymentError(
                "A payment request is already waiting for approval. Complete it or wait 15 minutes before trying again.",
                409,
            )
        pending.status = "failed"
        pending.failure_reason = "Replaced by a newer payment request."
        pending.completed_at = now
        db.commit()

    contract = _load_contract(db, contract.id)
    targets = payable_installments(contract)
    if not targets:
        raise PaymentError("This contract has no remaining installments.", 409)
    amount = sum(item.amount - item.amount_paid for item in targets)

    payment = Payment(
        payment_ref=f"TMP-{uuid.uuid4().hex[:12]}",
        contract_id=contract.id,
        customer_id=contract.user_id,
        amount=amount,
        currency="RWF",
        phone=normalized_phone,
        provider=settings.payment_provider,
        status="pending",
        simulated=settings.mock_payments,
    )
    db.add(payment)
    db.flush()
    payment.payment_ref = f"KORA-PAY-{5000 + payment.id}"
    db.commit()

    try:
        result = momo_provider.initiate_collection(payment.payment_ref, amount, normalized_phone)
    except PaymentProviderError as exc:
        payment.status = "failed"
        payment.failure_reason = str(exc)
        payment.completed_at = utcnow()
        db.commit()
        raise PaymentError("Could not reach the mobile money provider. Try again in a moment.", 502) from exc

    payment.provider = result["provider"]
    payment.provider_ref = result["provider_ref"]
    payment.simulated = bool(result.get("simulated"))
    payment.raw_response = result.get("raw") or {}
    provider_status = result.get("status", "pending")

    if provider_status == "successful":
        db.commit()
        return confirm_payment(db, payment, raw_response=result.get("raw"), source="provider")
    if provider_status == "failed":
        payment.status = "failed"
        payment.failure_reason = "The mobile money provider rejected the collection request."
        payment.completed_at = utcnow()
    db.commit()
    db.refresh(payment)
    return payment


def fail_payment(db: Session, payment: Payment, reason: str, raw_response: dict | None = None) -> Payment:
    payment = db.scalar(select(Payment).where(Payment.id == payment.id).with_for_update())
    if payment is None:
        raise PaymentError("Payment not found.", 404)
    if payment.status == "successful":
        raise PaymentError("This payment is already complete and cannot be reversed here.", 409)
    if payment.status == "failed":
        return payment
    if raw_response is not None:
        payment.raw_response = {**(payment.raw_response or {}), "callback": raw_response}
    payment.status = "failed"
    payment.failure_reason = reason
    payment.completed_at = utcnow()
    db.commit()
    db.refresh(payment)
    return payment


def confirm_payment(
    db: Session,
    payment: Payment,
    raw_response: dict | None = None,
    source: str = "provider",
) -> Payment:
    """Apply a successful collection to the oldest unpaid installments. Idempotent."""
    payment = db.scalar(
        select(Payment)
        .where(Payment.id == payment.id)
        .with_for_update()
        .options(selectinload(Payment.allocations))
    )
    if payment is None:
        raise PaymentError("Payment not found.", 404)
    if payment.status == "successful":
        return payment
    if payment.status == "failed":
        raise PaymentError("This payment already failed. Start a new payment.", 409)

    contract = _load_contract(db, payment.contract_id)
    unpaid = sorted((i for i in contract.installments if i.status != "paid"), key=lambda item: item.sequence)
    total_unpaid = sum(item.amount - item.amount_paid for item in unpaid)
    if payment.amount > total_unpaid:
        raise PaymentError("This payment is larger than the remaining balance.", 409)

    now = utcnow()
    today = kigali_today()
    remaining = payment.amount
    allocations: list[PaymentAllocation] = []
    for inst in unpaid:
        if remaining <= 0:
            break
        due = inst.amount - inst.amount_paid
        applied = min(due, remaining)
        if applied <= 0:
            continue
        inst.amount_paid += applied
        remaining -= applied
        allocations.append(PaymentAllocation(payment_id=payment.id, installment_id=inst.id, amount=applied))
        if inst.amount_paid >= inst.amount:
            inst.amount_paid = inst.amount
            inst.status = "paid"
            inst.paid_at = now

    for allocation in allocations:
        db.add(allocation)

    if raw_response is not None:
        payment.raw_response = {**(payment.raw_response or {}), "callback": raw_response}
    payment.status = "successful"
    payment.failure_reason = None
    payment.completed_at = now

    contract.amount_paid += payment.amount
    contract.installments_paid = sum(1 for item in contract.installments if item.status == "paid")
    contract.last_payment_at = now

    still_unpaid = sorted((i for i in contract.installments if i.status != "paid"), key=lambda item: item.sequence)
    overdue = [i for i in still_unpaid if i.due_date < today or i.status == "overdue"]
    was_locked = contract.lock_status == "locked"

    if still_unpaid:
        contract.next_due_date = still_unpaid[0].due_date
        contract.overdue_days = (today - min(i.due_date for i in overdue)).days if overdue else 0
    else:
        contract.status = "completed"
        contract.completed_at = now
        contract.next_due_date = None
        contract.overdue_days = 0
        if contract.lock_status == "locked":
            contract.lock_status = "unlocked"

    db.commit()

    # Unlock only when no overdue installment remains. The payment is already saved if the MDM call fails.
    if was_locked and not overdue and settings.auto_unlock_after_payment:
        contract = _load_contract(db, contract.id)
        _attempt_unlock(
            db,
            contract,
            source="payment",
            reason=f"Installment cleared by payment {payment.payment_ref}.",
        )

    refreshed = db.scalar(
        select(Payment).where(Payment.id == payment.id).options(selectinload(Payment.allocations).selectinload(PaymentAllocation.installment))
    )
    return refreshed or payment


def sync_payment(db: Session, payment: Payment) -> Payment:
    """For live providers, check the transaction status when the customer refreshes."""
    if payment.status != "pending" or settings.mock_payments or not payment.provider_ref:
        return payment
    try:
        remote = momo_provider.find_transaction(payment.provider_ref)
    except PaymentProviderError:
        return payment
    if remote["status"] == "successful":
        return confirm_payment(db, payment, raw_response=remote["raw"], source="provider")
    if remote["status"] == "failed":
        return fail_payment(db, payment, "The mobile money payment failed.", raw_response=remote["raw"])
    return payment


def simulate_payment(db: Session, payment: Payment, outcome: str) -> Payment:
    if not settings.mock_payments:
        raise PaymentError("Demo payment confirmation is only available when PAYMENT_PROVIDER=mock.", 403)
    if outcome not in {"success", "fail"}:
        raise PaymentError("Outcome must be 'success' or 'fail'.", 422)
    if payment.status != "pending":
        raise PaymentError("This payment is no longer pending.", 409)
    if outcome == "success":
        return confirm_payment(
            db, payment, raw_response={"simulated": True, "outcome": "success"}, source="demo"
        )
    return fail_payment(db, payment, "Declined in demo checkout.", raw_response={"simulated": True})
