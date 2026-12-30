import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..config.env import settings
from ..models import Contract, Payment, PaymentAllocation, User
from ..services.auth_service import get_current_user, require_customer
from ..services.momo_service import PaymentProviderError, momo_provider, normalize_provider_status
from ..services.payment_service import (
    PaymentError,
    confirm_payment,
    fail_payment,
    initiate_payment,
    simulate_payment,
    sync_payment,
)
from ..services.serializers import serialize_contract, serialize_payment
from ..utils import kigali_today

router = APIRouter(prefix="/payments", tags=["payments"])


class InitiatePaymentRequest(BaseModel):
    contract_id: int
    phone: str | None = None


class SimulatePaymentRequest(BaseModel):
    outcome: str


def _payment_or_404(db: Session, payment_id: int) -> Payment:
    payment = db.scalar(
        select(Payment)
        .where(Payment.id == payment_id)
        .options(selectinload(Payment.allocations).selectinload(PaymentAllocation.installment))
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found.")
    return payment


def _extract_ref(payload: dict) -> str | None:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    for key in ("ref", "provider_ref", "payment_ref", "transaction_ref"):
        value = payload.get(key) or data.get(key)
        if value:
            return str(value)
    return None


def _extract_status(payload: dict) -> str:
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    return normalize_provider_status(payload.get("status") or data.get("status"))


@router.post("/initiate")
def initiate(
    payload: InitiatePaymentRequest,
    user: User = Depends(require_customer),
    db: Session = Depends(get_db),
) -> dict:
    contract = db.scalar(
        select(Contract)
        .where(Contract.id == payload.contract_id)
        .options(selectinload(Contract.user), selectinload(Contract.installments), selectinload(Contract.asset))
    )
    if contract is None:
        raise HTTPException(status_code=404, detail="Contract not found.")
    if contract.user_id != user.id:
        raise HTTPException(status_code=403, detail="You can only pay your own contract.")
    try:
        payment = initiate_payment(db, contract, payload.phone or user.phone)
    except PaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    message = (
        "Demo payment request created. Approve it in the Kora window to simulate the MoMo prompt."
        if payment.simulated and payment.status == "pending"
        else "Approve the payment prompt on your phone. Your balance updates automatically."
        if payment.status == "pending"
        else "Payment processed."
    )
    return {"payment": serialize_payment(_payment_or_404(db, payment.id)), "message": message}


@router.post("/webhook")
async def payment_webhook(request: Request, db: Session = Depends(get_db)) -> dict:
    raw_body = await request.body()
    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Webhook body must be valid JSON.") from exc
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook body must be a JSON object.")

    signature = request.headers.get("X-Kora-Signature")
    if settings.payment_webhook_secret:
        if signature:
            expected = hmac.new(settings.payment_webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, signature):
                raise HTTPException(status_code=401, detail="Invalid webhook signature.")
        elif settings.mock_payments:
            raise HTTPException(status_code=401, detail="Missing webhook signature.")

    provider_ref = _extract_ref(payload)
    if not provider_ref:
        raise HTTPException(status_code=400, detail="Webhook has no transaction reference.")
    payment = db.scalar(
        select(Payment).where(or_(Payment.provider_ref == provider_ref, Payment.payment_ref == provider_ref))
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found for this reference.")

    callback_status = _extract_status(payload)
    callback_raw = payload

    if payment.provider == "paypack" and not settings.mock_payments:
        try:
            remote = momo_provider.find_transaction(payment.provider_ref or provider_ref)
        except PaymentProviderError as exc:
            raise HTTPException(status_code=502, detail="Could not verify the transaction with Paypack.") from exc
        callback_status = remote["status"]
        callback_raw = remote["raw"]

    try:
        if callback_status == "successful":
            payment = confirm_payment(db, payment, raw_response=callback_raw, source="webhook")
        elif callback_status == "failed":
            payment = fail_payment(db, payment, "Mobile money payment failed.", raw_response=callback_raw)
    except PaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    return {"received": True, "payment_ref": payment.payment_ref, "status": payment.status}


@router.get("/{payment_id}")
def get_payment(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    payment = _payment_or_404(db, payment_id)
    if user.role != "admin" and payment.customer_id != user.id:
        raise HTTPException(status_code=403, detail="You can only view your own payment.")
    try:
        payment = sync_payment(db, payment)
    except PaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    payment = _payment_or_404(db, payment.id)
    return {"payment": serialize_payment(payment)}


@router.post("/{payment_id}/simulate")
def simulate(
    payment_id: int,
    payload: SimulatePaymentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    payment = _payment_or_404(db, payment_id)
    if user.role != "admin" and payment.customer_id != user.id:
        raise HTTPException(status_code=403, detail="You can only confirm your own payment.")
    try:
        payment = simulate_payment(db, payment, payload.outcome)
    except PaymentError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    contract = db.scalar(
        select(Contract)
        .where(Contract.id == payment.contract_id)
        .options(
            selectinload(Contract.user),
            selectinload(Contract.asset),
            selectinload(Contract.installments),
            selectinload(Contract.lock_events),
        )
    )
    return {
        "payment": serialize_payment(_payment_or_404(db, payment.id)),
        "contract": serialize_contract(
            contract,
            include_customer=user.role == "admin",
            include_lock_events=True,
            today=kigali_today(),
        ),
    }
