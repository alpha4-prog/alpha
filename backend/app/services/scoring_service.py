from .schedule_service import calculate_quote
from ..models import Asset
from ..utils import normalize_phone


def validate_guarantor(
    full_name: str,
    phone: str,
    relationship: str,
    consented: bool,
    applicant_phone: str | None = None,
) -> dict:
    """MVP guarantor check: valid contact, recorded consent and a different phone from the applicant."""
    checks: list[dict] = []
    name_ok = len((full_name or "").strip()) >= 3
    checks.append({"key": "name", "label": "Full name given", "passed": name_ok})

    normalized = None
    try:
        normalized = normalize_phone(phone)
        phone_ok = True
    except ValueError:
        phone_ok = False
    checks.append({"key": "phone", "label": "Valid Rwanda mobile number", "passed": phone_ok})

    relationship_ok = bool((relationship or "").strip())
    checks.append({"key": "relationship", "label": "Relationship stated", "passed": relationship_ok})

    applicant_normalized = None
    if applicant_phone:
        try:
            applicant_normalized = normalize_phone(applicant_phone)
        except ValueError:
            applicant_normalized = None
    different_person = not (phone_ok and applicant_normalized and normalized == applicant_normalized)
    checks.append({"key": "separate_phone", "label": "Guarantor uses a different phone", "passed": different_person})

    checked_consent = bool(consented)
    checks.append({"key": "consent", "label": "Guarantor consent recorded", "passed": checked_consent})

    verified = all(item["passed"] for item in checks)
    return {
        "verified": verified,
        "normalized_phone": normalized,
        "checks": checks,
        "method": "phone_and_consent_check",
        "message": "Guarantor checks passed." if verified else "One or more guarantor checks failed.",
    }


def score_cashflow(
    *,
    monthly_inflow: int,
    low_month_inflow: int,
    monthly_outflow: int,
    monthly_transactions: int,
    statement_months: int,
    monthly_equivalent: int,
    guarantor_verified: bool,
) -> dict:
    """Simple, explainable 300-850 score built for thin-file daily earners."""
    if monthly_inflow <= 0:
        raise ValueError("Average monthly MoMo inflow must be greater than zero.")
    if low_month_inflow < 0 or low_month_inflow > monthly_inflow:
        raise ValueError("Lowest-month inflow must be between zero and the average inflow.")
    if monthly_outflow < 0:
        raise ValueError("Average monthly outflow cannot be negative.")
    if monthly_transactions < 0:
        raise ValueError("Average monthly transactions cannot be negative.")
    if statement_months < 1 or statement_months > 6:
        raise ValueError("Statement history must be between 1 and 6 months.")

    affordability_ratio = monthly_equivalent / monthly_inflow

    consistency_ratio = max(0.0, min(1.0, 1.0 - (monthly_inflow - low_month_inflow) / monthly_inflow))
    consistency_points = round(120 * consistency_ratio)

    if affordability_ratio <= 0.15:
        capacity_points = 220
        capacity_note = "Comfortable: payment is 15% or less of average MoMo inflow."
    elif affordability_ratio <= 0.25:
        capacity_points = 180
        capacity_note = "Manageable: payment is 25% or less of average MoMo inflow."
    elif affordability_ratio <= 0.35:
        capacity_points = 120
        capacity_note = "Tight: payment is 35% or less of average MoMo inflow."
    elif affordability_ratio <= 0.45:
        capacity_points = 50
        capacity_note = "Stretched: payment takes more than 35% of average MoMo inflow."
    else:
        capacity_points = 0
        capacity_note = "Too high: payment takes more than 45% of average MoMo inflow."

    activity_points = round(80 * min(monthly_transactions / 60.0, 1.0))
    depth_points = round(60 * min(statement_months / 6.0, 1.0))
    guarantor_points = 70 if guarantor_verified else 0

    factors = [
        {
            "key": "cashflow_consistency",
            "label": "Cashflow consistency",
            "points": consistency_points,
            "max_points": 120,
            "detail": "How close the slowest month is to the average month.",
        },
        {
            "key": "repayment_capacity",
            "label": "Repayment capacity",
            "points": capacity_points,
            "max_points": 220,
            "detail": capacity_note,
        },
        {
            "key": "transaction_activity",
            "label": "MoMo activity",
            "points": activity_points,
            "max_points": 80,
            "detail": f"{monthly_transactions} transactions per month on average.",
        },
        {
            "key": "statement_depth",
            "label": "Statement history",
            "points": depth_points,
            "max_points": 60,
            "detail": f"{statement_months} of 6 months of MoMo history supplied.",
        },
        {
            "key": "guarantor",
            "label": "Guarantor backing",
            "points": guarantor_points,
            "max_points": 70,
            "detail": "Consent recorded and contact checks passed." if guarantor_verified else "Guarantor consent not confirmed.",
        },
    ]

    score = min(850, 300 + sum(item["points"] for item in factors))
    if score >= 720:
        risk_band = "low"
    elif score >= 640:
        risk_band = "medium"
    elif score >= 560:
        risk_band = "high"
    else:
        risk_band = "very_high"

    if score >= 650 and affordability_ratio <= 0.35 and guarantor_verified:
        recommendation = "approve"
        summary = "Meets the pilot approval rule: score 650+, payment within 35% of inflow, and guarantor checked."
    elif score >= 560 and affordability_ratio <= 0.45:
        recommendation = "review"
        summary = "Close to the pilot rule. An analyst should review the MoMo statement and guarantor."
    else:
        recommendation = "decline"
        summary = "Does not meet the pilot rule yet. Consider a smaller asset, a longer term or more MoMo history."

    return {
        "score": score,
        "risk_band": risk_band,
        "recommendation": recommendation,
        "summary": summary,
        "affordability_ratio": round(affordability_ratio, 4),
        "affordability_pct": round(affordability_ratio * 100, 1),
        "factors": factors,
    }


def precheck_for_asset(
    *,
    asset: Asset,
    down_payment_pct: float,
    months: int,
    frequency: str,
    monthly_inflow: int,
    low_month_inflow: int,
    monthly_outflow: int,
    monthly_transactions: int,
    statement_months: int,
    guarantor_verified: bool,
) -> dict:
    quote = calculate_quote(asset, down_payment_pct, months, frequency)
    result = score_cashflow(
        monthly_inflow=monthly_inflow,
        low_month_inflow=low_month_inflow,
        monthly_outflow=monthly_outflow,
        monthly_transactions=monthly_transactions,
        statement_months=statement_months,
        monthly_equivalent=quote["monthly_equivalent"],
        guarantor_verified=guarantor_verified,
    )
    return {"quote": quote, **result}
