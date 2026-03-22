import sys, math
import structlog
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.db.session import get_db
from app.models.property import Property, PropertyType, PropertyStatus, City
from app.models.user import User
from app.schemas.property import (
    PropertyCreate, PropertyUpdate, PropertyResponse,
    PropertyListResponse, PropertyFilter,
)
from app.api.deps import get_current_active_user, require_admin_or_agent
from app.core.cache import cache_get, cache_set, cache_delete_pattern

router = APIRouter()
log = structlog.get_logger()


def _apply_filters(q, f):
    c = []
    if f.city:               c.append(Property.city == f.city)
    if f.property_type:      c.append(Property.property_type == f.property_type)
    if f.status:             c.append(Property.status == f.status)
    if f.min_price:          c.append(Property.price >= f.min_price)
    if f.max_price:          c.append(Property.price <= f.max_price)
    if f.min_sqft:           c.append(Property.sqft >= f.min_sqft)
    if f.max_sqft:           c.append(Property.sqft <= f.max_sqft)
    if f.bedrooms is not None: c.append(Property.bedrooms == f.bedrooms)
    if f.area:               c.append(Property.area.ilike(f"%{f.area}%"))
    if f.pincode:            c.append(Property.pincode == f.pincode)
    return q.where(and_(*c)) if c else q


@router.get("/", response_model=PropertyListResponse)
async def list_properties(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    city: Optional[City] = None, property_type: Optional[PropertyType] = None,
    status: Optional[PropertyStatus] = None,
    min_price: Optional[float] = Query(None, gt=0),
    max_price: Optional[float] = Query(None, gt=0),
    min_sqft: Optional[float] = Query(None, gt=0),
    max_sqft: Optional[float] = Query(None, gt=0),
    bedrooms: Optional[int] = Query(None, ge=0),
    area: Optional[str] = None, pincode: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    f = PropertyFilter(city=city, property_type=property_type, status=status,
                       min_price=min_price, max_price=max_price,
                       min_sqft=min_sqft, max_sqft=max_sqft,
                       bedrooms=bedrooms, area=area, pincode=pincode)
    ck = f"props:{page}:{page_size}:{f.model_dump_json()}"
    if c := await cache_get(ck): return c

    base = _apply_filters(select(Property).where(Property.is_active == True), f)
    total = (await db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
    rows  = (await db.execute(base.order_by(Property.created_at.desc())
                              .offset((page-1)*page_size).limit(page_size))).scalars().all()
    resp  = PropertyListResponse(
        items=[PropertyResponse.model_validate(p) for p in rows],
        total=total, page=page, page_size=page_size,
        total_pages=math.ceil(total/page_size) if total else 0,
    )
    await cache_set(ck, resp.model_dump(), 120)
    return resp


@router.get("/seed")
async def seed_properties(db: AsyncSession = Depends(get_db), _=Depends(get_current_active_user)):
    """Seed 400 realistic properties. Call once after first deployment."""
    count = (await db.execute(select(func.count()).select_from(Property))).scalar_one()
    if count > 0:
        return {"message": f"Already have {count} properties.", "seeded": False}
    try:
        from data.property_data import generate_dataset
        from app.models.property import PropertyType as PT, PropertyStatus as PS, City as C
        df       = generate_dataset()
        pt_map   = {"Apartment": PT.APARTMENT, "Villa": PT.VILLA,
                    "Independent House": PT.INDEPENDENT_HOUSE,
                    "Plot": PT.PLOT, "Commercial": PT.COMMERCIAL}
        city_map = {"Hyderabad": C.HYDERABAD, "Bangalore": C.BANGALORE, "Tirupati": C.TIRUPATI}
        added    = 0
        for _, r in df.iterrows():
            prop = Property(
                title        =f"{r.get('bedrooms',2)}BHK {r.get('property_type')} in {r.get('area')}",
                city         =city_map.get(r.get("city", "Hyderabad"), C.HYDERABAD),
                area         =str(r.get("area", "")),
                address      =f"{r.get('area')}, {r.get('city')}",
                pincode      ="500032",
                property_type=pt_map.get(r.get("property_type", "Apartment"), PT.APARTMENT),
                status       =PS.AVAILABLE,
                price        =float(r.get("price", 5000000)),
                price_per_sqft=float(r.get("price_per_sqft", 7500)),
                expected_rent =float(r.get("rent_monthly", 0)) or None,
                sqft         =float(r.get("sqft", 1200)),
                bedrooms     =int(r.get("bedrooms", 2)) if r.get("bedrooms") else None,
                bathrooms    =int(r.get("bathrooms", 2)) if r.get("bathrooms") else None,
                floor        =int(r.get("floor", 1)) if r.get("floor") else None,
                total_floors =int(r.get("total_floors", 10)) if r.get("total_floors") else None,
                age_years    =int(r.get("age_years", 5)) if r.get("age_years") else None,
                facing       =r.get("facing"),
                has_parking  =bool(r.get("has_parking", 0)),
                has_gym      =bool(r.get("has_gym", 0)),
                has_pool     =bool(r.get("has_pool", 0)),
                is_furnished =bool(r.get("is_furnished", 0)),
                roi_score    =float(r.get("roi_score", 0)) or None,
            )
            db.add(prop); added += 1
        await db.flush()
        await cache_delete_pattern("props:*")
        log.info("seeded", count=added)
        return {"message": f"Seeded {added} properties.", "seeded": True}
    except Exception as e:
        log.error("seed_failed", error=str(e))
        raise HTTPException(500, f"Seed failed: {str(e)}")


@router.get("/{property_id}", response_model=PropertyResponse)
async def get_property(property_id: str, db: AsyncSession = Depends(get_db)):
    ck = f"props:d:{property_id}"
    if c := await cache_get(ck): return c
    p = (await db.execute(select(Property).where(Property.id==property_id, Property.is_active==True))).scalar_one_or_none()
    if not p: raise HTTPException(404, "Not found")
    resp = PropertyResponse.model_validate(p)
    await cache_set(ck, resp.model_dump(), 300)
    return resp


@router.post("/", response_model=PropertyResponse, status_code=201)
async def create_property(
    payload: PropertyCreate, db: AsyncSession = Depends(get_db),
    cu: User = Depends(require_admin_or_agent),
):
    psf = payload.price / payload.sqft if payload.sqft > 0 else None
    roi = round((payload.expected_rent * 12 / payload.price) * 100, 2) if payload.expected_rent and payload.price > 0 else None
    p   = Property(**payload.model_dump(), price_per_sqft=psf, roi_score=roi, owner_id=cu.id)
    db.add(p); await db.flush(); await db.refresh(p)
    await cache_delete_pattern("props:*")
    return p


@router.patch("/{property_id}", response_model=PropertyResponse)
async def update_property(
    property_id: str, payload: PropertyUpdate,
    db: AsyncSession = Depends(get_db), cu: User = Depends(require_admin_or_agent),
):
    p = (await db.execute(select(Property).where(Property.id==property_id))).scalar_one_or_none()
    if not p: raise HTTPException(404, "Not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(p, k, v)
    await db.flush(); await db.refresh(p)
    await cache_delete_pattern("props:*")
    return p


@router.delete("/{property_id}", status_code=204)
async def delete_property(
    property_id: str, db: AsyncSession = Depends(get_db),
    cu: User = Depends(require_admin_or_agent),
):
    p = (await db.execute(select(Property).where(Property.id==property_id))).scalar_one_or_none()
    if not p: raise HTTPException(404, "Not found")
    p.is_active = False; await db.flush()
    await cache_delete_pattern("props:*")
