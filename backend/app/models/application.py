from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config.db import Base
from .user import utcnow

if TYPE_CHECKING:
    from .asset import Asset
    from .contract import Contract
    from .user import User


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)

    down_payment_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, nullable=False)
    frequency: Mapped[str] = mapped_column(String(10), nullable=False)
    cash_price: Mapped[int] = mapped_column(Integer, nullable=False)
    down_payment: Mapped[int] = mapped_column(Integer, nullable=False)
    financed_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    markup_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    markup_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    total_payable: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_count: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    last_installment_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    monthly_equivalent: Mapped[int] = mapped_column(Integer, nullable=False)

    momo_avg_monthly_inflow: Mapped[int] = mapped_column(Integer, nullable=False)
    momo_low_month_inflow: Mapped[int] = mapped_column(Integer, nullable=False)
    momo_avg_monthly_outflow: Mapped[int] = mapped_column(Integer, nullable=False)
    momo_avg_transactions: Mapped[int] = mapped_column(Integer, nullable=False)
    momo_statement_months: Mapped[int] = mapped_column(Integer, default=6, nullable=False)

    score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_band: Mapped[str] = mapped_column(String(20), nullable=False)
    score_factors: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    recommendation: Mapped[str] = mapped_column(String(20), nullable=False)
    affordability_ratio: Mapped[Decimal] = mapped_column(Numeric(6, 4), nullable=False)

    status: Mapped[str] = mapped_column(String(20), default="submitted", nullable=False, index=True)
    decision_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    id_document_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    momo_statement_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user: Mapped["User"] = relationship(back_populates="applications", foreign_keys=[user_id])
    decided_by: Mapped["User | None"] = relationship(foreign_keys=[decided_by_user_id])
    asset: Mapped["Asset"] = relationship(back_populates="applications")
    guarantor: Mapped["Guarantor | None"] = relationship(
        back_populates="application", cascade="all, delete-orphan", uselist=False
    )
    contract: Mapped["Contract | None"] = relationship(back_populates="application", uselist=False)


class Guarantor(Base):
    __tablename__ = "guarantors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    relationship_to_applicant: Mapped[str] = mapped_column(String(80), nullable=False)
    consented: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="guarantor")
