from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..models import Asset
from ..services.scoring_service import precheck_for_asset, validate_guarantor
from ..utils import normalize_phone

router = APIRouter(prefix="/scoring", tags=["scoring"])


class GuarantorInput(BaseModel):
    full_name: str = ""
    phone: str = ""
    relationship: str = ""
    consented: bool = False


class CashflowCheckRequest(BaseModel):
    asset_id: int
    down_payment_pct: float = Field(default=15, ge=0, le=100)
    months: int = 9
    frequency: str = "weekly"
    momo_avg_monthly_inflow: int = Field(gt=0)
    momo_low_month_inflow: int = Field(ge=0)
    momo_avg_monthly_outflow: int = Field(default=0, ge=0)
    momo_avg_transactions: int = Field(ge=0)
    momo_statement_months: int = Field(default=6, ge=1, le=6)
    applicant_phone: str | None = None
    guarantor: GuarantorInput | None = None


class GuarantorVerifyRequest(BaseModel):
    full_name: str
    phone: str
    relationship: str
    consented: bool
    applicant_phone: str | None = None


@router.post("/cashflow")
def cashflow_check(payload: CashflowCheckRequest, db: Session = Depends(get_db)) -> dict:
    asset = db.scalar(select(Asset).where(Asset.id == payload.asset_id).options(selectinload(Asset.distributor)))
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")

    guarantor = payload.guarantor
    applicant_phone = payload.applicant_phone
    try:
        if applicant_phone:
            applicant_phone = normalize_phone(applicant_phone)
    except ValueError:
        applicant_phone = None
    if guarantor is not None:
        verification = validate_guarantor(
            guarantor.full_name,
            guarantor.phone,
            guarantor.relationship,
            guarantor.consented,
            applicant_phone,
        )
    else:
        verification = {"verified": False, "checks": [], "message": "No guarantor supplied."}

    try:
        result = precheck_for_asset(
            asset=asset,
            down_payment_pct=payload.down_payment_pct,
            months=payload.months,
            frequency=payload.frequency,
            monthly_inflow=payload.momo_avg_monthly_inflow,
            low_month_inflow=payload.momo_low_month_inflow,
            monthly_outflow=payload.momo_avg_monthly_outflow,
            monthly_transactions=payload.momo_avg_transactions,
            statement_months=payload.momo_statement_months,
            guarantor_verified=bool(verification.get("verified")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"guarantor_verification": verification, **result}


@router.post("/guarantor/verify")
def guarantor_verify(payload: GuarantorVerifyRequest) -> dict:
    return validate_guarantor(
        payload.full_name,
        payload.phone,
        payload.relationship,
        payload.consented,
        payload.applicant_phone,
    )
