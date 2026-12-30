from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config.db import Base
from .user import utcnow

if TYPE_CHECKING:
    from .application import Application
    from .asset import Asset
    from .installment import Installment
    from .ops import LockoutEvent
    from .payment import Payment
    from .user import User


class Contract(Base):
    """Hire-purchase agreement. Kora keeps title until the final installment is paid."""

    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    contract_ref: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("applications.id"), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("assets.id"), nullable=False, index=True)

    principal: Mapped[int] = mapped_column(Integer, nullable=False)
    down_payment: Mapped[int] = mapped_column(Integer, nullable=False)
    markup_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    markup_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    total_payable: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_count: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    last_installment_amount: Mapped[int] = mapped_column(Integer, nullable=False)
    frequency: Mapped[str] = mapped_column(String(10), nullable=False)
    term_months: Mapped[int] = mapped_column(Integer, nullable=False)

    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_due_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)

    amount_paid: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    installments_paid: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False, index=True)
    lock_status: Mapped[str] = mapped_column(String(20), default="not_applicable", nullable=False)
    device_identifier: Mapped[str | None] = mapped_column(String(80), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    overdue_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_payment_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    application: Mapped["Application"] = relationship(back_populates="contract")
    user: Mapped["User"] = relationship(back_populates="contracts")
    asset: Mapped["Asset"] = relationship(back_populates="contracts")
    installments: Mapped[list["Installment"]] = relationship(
        back_populates="contract", cascade="all, delete-orphan", order_by="Installment.sequence"
    )
    payments: Mapped[list["Payment"]] = relationship(back_populates="contract", cascade="all, delete-orphan")
    lock_events: Mapped[list["LockoutEvent"]] = relationship(
        back_populates="contract", cascade="all, delete-orphan", order_by="LockoutEvent.id.desc()"
    )
