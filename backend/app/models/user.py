from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config.db import Base

if TYPE_CHECKING:
    from .application import Application
    from .contract import Contract
    from .payment import Payment


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role: Mapped[str] = mapped_column(String(16), default="customer", nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True, index=True)
    email: Mapped[str | None] = mapped_column(String(160), unique=True, nullable=True, index=True)
    national_id: Mapped[str | None] = mapped_column(String(16), unique=True, nullable=True)
    occupation: Mapped[str | None] = mapped_column(String(120), nullable=True)
    business_location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    monthly_income: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pin_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    applications: Mapped[list["Application"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", foreign_keys="Application.user_id"
    )
    contracts: Mapped[list["Contract"]] = relationship(back_populates="user")
    payments: Mapped[list["Payment"]] = relationship(back_populates="customer")
