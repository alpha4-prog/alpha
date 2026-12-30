from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config.db import get_db
from ..config.env import settings
from ..models import User
from ..services.auth_service import (
    create_access_token,
    get_current_user,
    verify_secret,
)
from ..services.serializers import serialize_user
from ..utils import normalize_phone

router = APIRouter(prefix="/auth", tags=["auth"])


class CustomerLogin(BaseModel):
    phone: str
    pin: str


class AdminLogin(BaseModel):
    email: str
    password: str


@router.post("/customer/login")
def customer_login(payload: CustomerLogin, db: Session = Depends(get_db)) -> dict:
    try:
        phone = normalize_phone(payload.phone)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    user = db.scalar(select(User).where(User.phone == phone, User.role == "customer"))
    if user is None or not verify_secret(payload.pin, user.pin_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Phone number or PIN is not correct.")
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": serialize_user(user)}


@router.post("/admin/login")
def admin_login(payload: AdminLogin, db: Session = Depends(get_db)) -> dict:
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email, User.role == "admin"))
    if user is None or not verify_secret(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email or password is not correct.")
    return {"access_token": create_access_token(user), "token_type": "bearer", "user": serialize_user(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> dict:
    return {"user": serialize_user(user)}


@router.get("/demo-accounts")
def demo_accounts(db: Session = Depends(get_db)) -> dict:
    if not settings.expose_demo_credentials:
        return {"accounts": []}
    customer = db.scalar(select(User).where(User.phone == settings.demo_customer_phone, User.role == "customer"))
    return {
        "accounts": [
            {
                "role": "customer",
                "label": "Pilot customer",
                "name": customer.full_name if customer else "Amina Uwase",
                "phone": settings.demo_customer_phone,
                "pin": settings.demo_customer_pin,
            },
            {
                "role": "admin",
                "label": "Operations admin",
                "name": "Kora Operations",
                "email": settings.demo_admin_email,
                "password": settings.demo_admin_password,
            },
        ]
    }
