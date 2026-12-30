from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..config.db import get_db
from ..models import Asset, Distributor, User
from ..services.auth_service import require_admin
from ..services.schedule_service import calculate_quote
from ..services.serializers import serialize_asset

router = APIRouter(tags=["assets"])


class AssetCreate(BaseModel):
    distributor_id: int
    name: str = Field(min_length=2, max_length=160)
    slug: str = Field(min_length=2, max_length=160, pattern=r"^[a-z0-9-]+$")
    category: str = Field(min_length=2, max_length=40)
    tagline: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=10)
    cash_price: int = Field(gt=0, le=20_000_000)
    image_url: str = Field(min_length=2, max_length=300)
    income_use: str = Field(min_length=4, max_length=220)
    income_lift_rwf: int = Field(default=0, ge=0)
    units_in_stock: int = Field(default=5, ge=0, le=1000)
    is_digital: bool = False
    mdm_enabled: bool = False
    featured: bool = False
    markup_6m: Decimal = Decimal("12.00")
    markup_9m: Decimal = Decimal("16.00")
    markup_12m: Decimal = Decimal("20.00")
    default_term_months: int = 9
    terms: list[int] = Field(default_factory=lambda: [6, 9, 12])
    min_down_pct: Decimal = Decimal("10.00")
    max_down_pct: Decimal = Decimal("20.00")
    default_down_pct: Decimal = Decimal("15.00")


def _get_asset(db: Session, key: str) -> Asset:
    query = select(Asset).options(selectinload(Asset.distributor))
    if key.isdigit():
        query = query.where(Asset.id == int(key))
    else:
        query = query.where(Asset.slug == key)
    asset = db.scalar(query)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    return asset


@router.get("/assets")
def list_assets(
    category: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=80),
    featured: bool | None = Query(default=None),
    digital: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict:
    query = select(Asset).options(selectinload(Asset.distributor))
    if category and category != "all":
        query = query.where(Asset.category == category)
    if search:
        term = f"%{search.strip()}%"
        query = query.where(or_(Asset.name.ilike(term), Asset.tagline.ilike(term), Asset.income_use.ilike(term)))
    if featured is not None:
        query = query.where(Asset.featured == featured)
    if digital is not None:
        query = query.where(Asset.is_digital == digital)
    query = query.order_by(Asset.featured.desc(), Asset.id.asc())
    assets = db.scalars(query).all()
    return {"assets": [serialize_asset(asset, include_commercial_terms=False) for asset in assets], "total": len(assets)}


@router.get("/assets/{asset_key}")
def get_asset(asset_key: str, db: Session = Depends(get_db)) -> dict:
    return {"asset": serialize_asset(_get_asset(db, asset_key), include_commercial_terms=False)}


@router.get("/assets/{asset_key}/quote")
def quote_asset(
    asset_key: str,
    down_payment_pct: float = Query(default=15, ge=0, le=100),
    months: int = Query(default=9),
    frequency: str = Query(default="weekly"),
    db: Session = Depends(get_db),
) -> dict:
    asset = _get_asset(db, asset_key)
    try:
        quote = calculate_quote(asset, down_payment_pct, months, frequency)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"asset_id": asset.id, "asset_name": asset.name, "quote": quote}


@router.post("/assets", status_code=201)
def create_asset(payload: AssetCreate, _: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    distributor = db.get(Distributor, payload.distributor_id)
    if distributor is None:
        raise HTTPException(status_code=404, detail="Distributor not found.")
    if db.scalar(select(Asset.id).where(Asset.slug == payload.slug)) is not None:
        raise HTTPException(status_code=409, detail="An asset with this slug already exists.")
    if payload.terms != [6, 9, 12]:
        raise HTTPException(status_code=422, detail="Terms must be [6, 9, 12] for this pricing model.")
    if not (payload.min_down_pct <= payload.default_down_pct <= payload.max_down_pct):
        raise HTTPException(status_code=422, detail="Default down payment must be inside the min/max range.")
    if payload.mdm_enabled and not payload.is_digital:
        raise HTTPException(status_code=422, detail="Remote lock can only be enabled on digital assets.")
    asset = Asset(**payload.model_dump())
    if not asset.image_url.startswith("/"):
        asset.image_url = "/assets/" + asset.image_url
    db.add(asset)
    db.commit()
    db.refresh(asset)
    asset = _get_asset(db, str(asset.id))
    return {"asset": serialize_asset(asset)}
