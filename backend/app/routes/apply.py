import re
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..models import Application, Asset, Guarantor, User
from ..services.auth_service import create_access_token, get_current_user, get_optional_user, hash_secret, verify_secret
from ..services.schedule_service import calculate_quote
from ..services.scoring_service import score_cashflow, validate_guarantor
from ..services.serializers import serialize_application, serialize_user
from ..utils import normalize_national_id, normalize_phone, save_upload

router = APIRouter(prefix="/applications", tags=["applications"])

PIN_RE = re.compile(r"^\d{4}$")


@router.post("", status_code=201)
async def submit_application(
    asset_id: int = Form(...),
    full_name: str = Form(...),
    phone: str = Form(...),
    national_id: str = Form(...),
    occupation: str = Form(...),
    business_location: str = Form(...),
    monthly_income: int = Form(...),
    momo_avg_monthly_inflow: int = Form(...),
    momo_low_month_inflow: int = Form(...),
    momo_avg_monthly_outflow: int = Form(...),
    momo_avg_transactions: int = Form(...),
    momo_statement_months: int = Form(6),
    guarantor_name: str = Form(...),
    guarantor_phone: str = Form(...),
    guarantor_relationship: str = Form(...),
    guarantor_consent: bool = Form(False),
    down_payment_pct: float = Form(15),
    term_months: int = Form(9),
    frequency: str = Form("weekly"),
    pin: str | None = Form(None),
    id_document: UploadFile | None = File(None),
    momo_statement: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> dict:
    if current_user is not None and current_user.role != "customer":
        raise HTTPException(status_code=403, detail="Admin accounts cannot submit customer applications.")
    if len(full_name.strip()) < 3:
        raise HTTPException(status_code=422, detail="Enter your full name as it appears on your National ID.")
    if len(occupation.strip()) < 2 or len(business_location.strip()) < 2:
        raise HTTPException(status_code=422, detail="Occupation and business location are required.")
    if monthly_income <= 0:
        raise HTTPException(status_code=422, detail="Monthly income must be greater than zero.")

    try:
        normalized_phone = normalize_phone(phone)
        normalized_nid = normalize_national_id(national_id)
        normalized_guarantor_phone = normalize_phone(guarantor_phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    guarantor_check = validate_guarantor(
        guarantor_name, normalized_guarantor_phone, guarantor_relationship, guarantor_consent, normalized_phone
    )
    if not guarantor_check["verified"]:
        failed = ", ".join(item["label"] for item in guarantor_check["checks"] if not item["passed"])
        raise HTTPException(status_code=422, detail=f"Guarantor details need attention: {failed}.")

    asset = db.scalar(select(Asset).where(Asset.id == asset_id).options(selectinload(Asset.distributor)))
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    if asset.units_in_stock <= 0:
        raise HTTPException(status_code=409, detail="This asset is out of stock at the distributor. Choose another tool.")

    try:
        quote = calculate_quote(asset, down_payment_pct, term_months, frequency)
        score = score_cashflow(
            monthly_inflow=momo_avg_monthly_inflow,
            low_month_inflow=momo_low_month_inflow,
            monthly_outflow=momo_avg_monthly_outflow,
            monthly_transactions=momo_avg_transactions,
            statement_months=momo_statement_months,
            monthly_equivalent=quote["monthly_equivalent"],
            guarantor_verified=True,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Resolve the customer account. Returning customers must enter their PIN unless already signed in.
    user = db.scalar(select(User).where(User.phone == normalized_phone))
    if user is not None and user.role != "customer":
        raise HTTPException(status_code=409, detail="This phone number cannot be used for a customer application.")
    if user is not None:
        if current_user is None or current_user.id != user.id:
            if not PIN_RE.match(pin or "") or not verify_secret(pin or "", user.pin_hash):
                raise HTTPException(
                    status_code=401,
                    detail="This phone already has a Kora account. Enter its 4-digit PIN, or sign in first.",
                )
    else:
        if not PIN_RE.match(pin or ""):
            raise HTTPException(status_code=422, detail="Choose a 4-digit PIN for your Kora account.")
        existing_nid = db.scalar(select(User).where(User.national_id == normalized_nid))
        if existing_nid is not None:
            raise HTTPException(status_code=409, detail="This National ID is already registered. Sign in or contact support.")

    other_nid = db.scalar(select(User).where(User.national_id == normalized_nid))
    if other_nid is not None and (user is None or other_nid.id != user.id):
        raise HTTPException(status_code=409, detail="This National ID is already registered. Sign in or contact support.")

    try:
        id_document_path = await save_upload(id_document, "id")
        momo_statement_path = await save_upload(momo_statement, "momo")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if user is None:
        user = User(
            role="customer",
            full_name=full_name.strip(),
            phone=normalized_phone,
            national_id=normalized_nid,
            occupation=occupation.strip(),
            business_location=business_location.strip(),
            monthly_income=monthly_income,
            pin_hash=hash_secret(pin or ""),
        )
        db.add(user)
    else:
        user.full_name = full_name.strip()
        user.national_id = normalized_nid
        user.occupation = occupation.strip()
        user.business_location = business_location.strip()
        user.monthly_income = monthly_income
        if current_user is None and pin:
            # Allow a returning customer to refresh their PIN after a successful login with the old PIN.
            user.pin_hash = hash_secret(pin)

    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Phone number or National ID is already registered.") from exc

    application = Application(
        application_ref=f"TMP-{uuid4().hex[:12]}",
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
        momo_avg_monthly_inflow=momo_avg_monthly_inflow,
        momo_low_month_inflow=momo_low_month_inflow,
        momo_avg_monthly_outflow=momo_avg_monthly_outflow,
        momo_avg_transactions=momo_avg_transactions,
        momo_statement_months=momo_statement_months,
        score=score["score"],
        risk_band=score["risk_band"],
        score_factors={"summary": score["summary"], "factors": score["factors"]},
        recommendation=score["recommendation"],
        affordability_ratio=score["affordability_ratio"],
        status="submitted",
        id_document_path=id_document_path,
        momo_statement_path=momo_statement_path,
    )
    db.add(application)
    db.flush()
    application.application_ref = f"KORA-APP-{1000 + application.id}"
    db.add(
        Guarantor(
            application_id=application.id,
            full_name=guarantor_name.strip(),
            phone=normalized_guarantor_phone,
            relationship_to_applicant=guarantor_relationship.strip(),
            consented=guarantor_consent,
        )
    )
    db.commit()

    application = db.scalar(
        select(Application)
        .where(Application.id == application.id)
        .options(
            selectinload(Application.user),
            selectinload(Application.asset).selectinload(Asset.distributor),
            selectinload(Application.guarantor),
            selectinload(Application.contract),
        )
    )
    return {
        "application": serialize_application(application),
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": serialize_user(user),
        "next_step": "Your application is with the Kora credit team. You will get a WhatsApp message when it is reviewed.",
    }


@router.get("/{application_id}")
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    application = db.scalar(
        select(Application)
        .where(Application.id == application_id)
        .options(
            selectinload(Application.user),
            selectinload(Application.asset).selectinload(Asset.distributor),
            selectinload(Application.guarantor),
            selectinload(Application.contract),
        )
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    if current_user.role != "admin" and application.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only view your own application.")
    return {"application": serialize_application(application, include_customer=current_user.role == "admin")}
