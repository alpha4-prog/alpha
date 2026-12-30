from datetime import date, timedelta

from ..config.env import settings
from ..models import (
    Application,
    Asset,
    Contract,
    Installment,
    LockoutEvent,
    MessageLog,
    Payment,
    User,
)
from ..utils import iso, kigali_today, to_float
from .schedule_service import calculate_quote


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "role": user.role,
        "full_name": user.full_name,
        "phone": user.phone,
        "email": user.email,
        "national_id": user.national_id,
        "occupation": user.occupation,
        "business_location": user.business_location,
        "monthly_income": user.monthly_income,
        "created_at": iso(user.created_at),
    }


def serialize_asset(asset: Asset, include_commercial_terms: bool = True) -> dict:
    terms = list(asset.terms or [6, 9, 12])
    down_pct = to_float(asset.default_down_pct)
    term = asset.default_term_months if asset.default_term_months in terms else terms[0]
    daily_default = calculate_quote(asset, down_pct, term, "daily")
    weekly_default = calculate_quote(asset, down_pct, term, "weekly")

    data = {
        "id": asset.id,
        "name": asset.name,
        "slug": asset.slug,
        "category": asset.category,
        "tagline": asset.tagline,
        "description": asset.description,
        "cash_price": asset.cash_price,
        "image_url": asset.image_url,
        "is_digital": asset.is_digital,
        "mdm_enabled": asset.mdm_enabled,
        "units_in_stock": asset.units_in_stock,
        "in_stock": asset.units_in_stock > 0,
        "income_use": asset.income_use,
        "income_lift_rwf": asset.income_lift_rwf,
        "featured": asset.featured,
        "default_down_pct": down_pct,
        "min_down_pct": to_float(asset.min_down_pct),
        "max_down_pct": to_float(asset.max_down_pct),
        "default_term_months": term,
        "terms": terms,
        "markup_6m": to_float(asset.markup_6m),
        "markup_9m": to_float(asset.markup_9m),
        "markup_12m": to_float(asset.markup_12m),
        "from_daily": daily_default["installment_amount"],
        "from_weekly": weekly_default["installment_amount"],
        "distributor": {
            "id": asset.distributor.id,
            "name": asset.distributor.name,
            "location": asset.distributor.location,
        }
        if asset.distributor
        else None,
    }
    if include_commercial_terms and asset.distributor:
        data["distributor"]["commission_pct"] = to_float(asset.distributor.commission_pct)
    return data


def _asset_brief(asset: Asset) -> dict:
    return {
        "id": asset.id,
        "name": asset.name,
        "slug": asset.slug,
        "category": asset.category,
        "image_url": asset.image_url,
        "cash_price": asset.cash_price,
        "is_digital": asset.is_digital,
        "mdm_enabled": asset.mdm_enabled,
    }


def serialize_installment(inst: Installment, today: date | None = None) -> dict:
    today = today or kigali_today()
    if inst.status == "paid":
        display_status = "paid"
    elif inst.status == "overdue" or inst.due_date < today:
        display_status = "overdue"
    elif inst.due_date == today:
        display_status = "due"
    else:
        display_status = "scheduled"
    return {
        "id": inst.id,
        "sequence": inst.sequence,
        "due_date": iso(inst.due_date),
        "amount": inst.amount,
        "amount_paid": inst.amount_paid,
        "amount_due": max(0, inst.amount - inst.amount_paid),
        "status": display_status,
        "days_until_due": (inst.due_date - today).days,
        "paid_at": iso(inst.paid_at),
    }


def compute_contract_status(contract: Contract, installments: list[Installment] | None = None, today: date | None = None) -> str:
    today = today or kigali_today()
    if contract.status == "completed":
        return "paid_off"
    if contract.lock_status == "locked":
        return "locked"
    insts = installments if installments is not None else contract.installments
    unpaid = [i for i in insts if i.status != "paid"]
    if any(i.due_date < today or i.status == "overdue" for i in unpaid):
        return "overdue"
    if unpaid:
        next_due = min(i.due_date for i in unpaid)
        if next_due <= today + timedelta(days=settings.due_soon_days):
            return "due_soon"
    return "active"


def serialize_contract(
    contract: Contract,
    *,
    include_schedule: bool = False,
    include_customer: bool = False,
    include_lock_events: bool = False,
    today: date | None = None,
) -> dict:
    today = today or kigali_today()
    insts = sorted(contract.installments, key=lambda item: item.sequence)
    unpaid = [i for i in insts if i.status != "paid"]
    overdue = [i for i in unpaid if i.due_date < today or i.status == "overdue"]
    due_now = [i for i in unpaid if i.due_date <= today or i.status == "overdue"]
    next_inst = unpaid[0] if unpaid else None

    payable_now = 0
    covers = 0
    if due_now:
        payable_now = sum(i.amount - i.amount_paid for i in due_now)
        covers = len(due_now)
    elif next_inst is not None:
        payable_now = next_inst.amount - next_inst.amount_paid
        covers = 1

    balance_remaining = max(0, contract.total_payable - contract.amount_paid)
    overdue_amount = sum(i.amount - i.amount_paid for i in overdue)
    earliest_overdue = min((i.due_date for i in overdue), default=None)
    computed_overdue_days = max(contract.overdue_days, (today - earliest_overdue).days) if earliest_overdue else 0
    next_due = next_inst.due_date if next_inst else None

    data = {
        "id": contract.id,
        "contract_ref": contract.contract_ref,
        "status": compute_contract_status(contract, insts, today),
        "lock_status": contract.lock_status,
        "device_identifier": contract.device_identifier,
        "locked_at": iso(contract.locked_at),
        "completed_at": iso(contract.completed_at),
        "asset": _asset_brief(contract.asset),
        "principal": contract.principal,
        "down_payment": contract.down_payment,
        "markup_pct": to_float(contract.markup_pct),
        "markup_amount": contract.markup_amount,
        "total_payable": contract.total_payable,
        "installment_count": contract.installment_count,
        "installments_paid": contract.installments_paid,
        "installment_amount": contract.installment_amount,
        "last_installment_amount": contract.last_installment_amount,
        "frequency": contract.frequency,
        "term_months": contract.term_months,
        "start_date": iso(contract.start_date),
        "end_date": iso(contract.end_date),
        "next_due_date": iso(next_due),
        "amount_paid": contract.amount_paid,
        "balance_remaining": balance_remaining,
        "progress_pct": round(contract.amount_paid / contract.total_payable * 100, 1) if contract.total_payable else 100.0,
        "overdue_days": computed_overdue_days,
        "overdue_amount": overdue_amount,
        "next_payment": (
            {
                **serialize_installment(next_inst, today),
                "amount_due": next_inst.amount - next_inst.amount_paid,
            }
            if next_inst
            else None
        ),
        "payable_now": payable_now,
        "pay_now_covers": covers,
        "next_installments": [serialize_installment(item, today) for item in unpaid[:8]],
        "last_payment_at": iso(contract.last_payment_at),
        "created_at": iso(contract.created_at),
    }
    if include_customer:
        data["customer"] = serialize_user(contract.user)
    if include_schedule:
        data["schedule"] = [serialize_installment(item, today) for item in insts]
    if include_lock_events:
        data["lock_events"] = [serialize_lock_event(event) for event in contract.lock_events[:12]]
    return data


def serialize_application(application: Application, include_customer: bool = True) -> dict:
    guarantor = application.guarantor
    data = {
        "id": application.id,
        "application_ref": application.application_ref,
        "status": application.status,
        "asset": _asset_brief(application.asset),
        "asset_full": serialize_asset(application.asset, include_commercial_terms=False),
        "down_payment_pct": to_float(application.down_payment_pct),
        "term_months": application.term_months,
        "frequency": application.frequency,
        "cash_price": application.cash_price,
        "down_payment": application.down_payment,
        "financed_amount": application.financed_amount,
        "markup_pct": to_float(application.markup_pct),
        "markup_amount": application.markup_amount,
        "total_payable": application.total_payable,
        "installment_count": application.installment_count,
        "installment_amount": application.installment_amount,
        "last_installment_amount": application.last_installment_amount,
        "monthly_equivalent": application.monthly_equivalent,
        "momo_avg_monthly_inflow": application.momo_avg_monthly_inflow,
        "momo_low_month_inflow": application.momo_low_month_inflow,
        "momo_avg_monthly_outflow": application.momo_avg_monthly_outflow,
        "momo_avg_transactions": application.momo_avg_transactions,
        "momo_statement_months": application.momo_statement_months,
        "score": application.score,
        "risk_band": application.risk_band,
        "score_factors": application.score_factors,
        "recommendation": application.recommendation,
        "affordability_ratio": to_float(application.affordability_ratio),
        "affordability_pct": round(to_float(application.affordability_ratio) * 100, 1),
        "decision_note": application.decision_note,
        "decided_at": iso(application.decided_at),
        "id_document_url": f"/uploads/{application.id_document_path}" if application.id_document_path else None,
        "momo_statement_url": f"/uploads/{application.momo_statement_path}" if application.momo_statement_path else None,
        "guarantor": (
            {
                "full_name": guarantor.full_name,
                "phone": guarantor.phone,
                "relationship": guarantor.relationship_to_applicant,
                "consented": guarantor.consented,
            }
            if guarantor
            else None
        ),
        "contract_id": application.contract.id if application.contract else None,
        "contract_ref": application.contract.contract_ref if application.contract else None,
        "created_at": iso(application.created_at),
    }
    if include_customer:
        data["customer"] = serialize_user(application.user)
    return data


def serialize_payment(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "payment_ref": payment.payment_ref,
        "contract_id": payment.contract_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "phone": payment.phone,
        "provider": payment.provider,
        "provider_ref": payment.provider_ref,
        "status": payment.status,
        "simulated": payment.simulated,
        "failure_reason": payment.failure_reason,
        "initiated_at": iso(payment.initiated_at),
        "completed_at": iso(payment.completed_at),
        "allocations": [
            {
                "installment_id": allocation.installment_id,
                "sequence": allocation.installment.sequence if allocation.installment else None,
                "amount": allocation.amount,
            }
            for allocation in payment.allocations
        ],
    }


def serialize_lock_event(event: LockoutEvent) -> dict:
    return {
        "id": event.id,
        "contract_id": event.contract_id,
        "action": event.action,
        "source": event.source,
        "reason": event.reason,
        "success": event.success,
        "provider_ref": event.provider_ref,
        "created_at": iso(event.created_at),
    }


def serialize_message(message: MessageLog) -> dict:
    return {
        "id": message.id,
        "customer_id": message.customer_id,
        "contract_id": message.contract_id,
        "channel": message.channel,
        "template": message.template,
        "to_phone": message.to_phone,
        "body": message.body,
        "status": message.status,
        "provider_ref": message.provider_ref,
        "sent_for_date": iso(message.sent_for_date),
        "created_at": iso(message.created_at),
    }
