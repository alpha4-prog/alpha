from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..config.db import Base
from .user import utcnow

if TYPE_CHECKING:
    from .application import Application
    from .contract import Contract


class Distributor(Base):
    __tablename__ = "distributors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    contact_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    commission_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("8.00"), nullable=False)
    agreement_signed_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    assets: Mapped[list["Asset"]] = relationship(back_populates="distributor")


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    distributor_id: Mapped[int] = mapped_column(ForeignKey("distributors.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    tagline: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cash_price: Mapped[int] = mapped_column(Integer, nullable=False)

    # Flat service markup by term. 6 months -> 12%, 9 months -> 16%, 12 months -> 20%.
    markup_6m: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("12.00"), nullable=False)
    markup_9m: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("16.00"), nullable=False)
    markup_12m: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("20.00"), nullable=False)
    default_term_months: Mapped[int] = mapped_column(Integer, default=9, nullable=False)
    terms: Mapped[list[int]] = mapped_column(JSON, default=lambda: [6, 9, 12], nullable=False)
    min_down_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("10.00"), nullable=False)
    max_down_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("20.00"), nullable=False)
    default_down_pct: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("15.00"), nullable=False)

    units_in_stock: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    is_digital: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mdm_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    image_url: Mapped[str] = mapped_column(String(300), nullable=False)
    income_use: Mapped[str] = mapped_column(String(220), nullable=False)
    income_lift_rwf: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    distributor: Mapped["Distributor"] = relationship(back_populates="assets")
    applications: Mapped[list["Application"]] = relationship(back_populates="asset")
    contracts: Mapped[list["Contract"]] = relationship(back_populates="asset")

    def markup_for(self, months: int) -> Decimal:
        mapping = {6: self.markup_6m, 9: self.markup_9m, 12: self.markup_12m}
        if months not in mapping:
            raise ValueError("Term must be 6, 9 or 12 months.")
        return mapping[months]
