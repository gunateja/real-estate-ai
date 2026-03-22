import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.property import Property, PropertyStatus, City
from app.schemas.ai import DashboardResponse, AreaStats
from app.api.deps import get_current_active_user
from app.core.cache import cache_get, cache_set
from app.core.config import settings

router = APIRouter()
log    = structlog.get_logger()

@router.get("/", response_model=DashboardResponse)
async def dashboard(db: AsyncSession=Depends(get_db), _=Depends(get_current_active_user)):
    ck = "dashboard:main"
    if c := await cache_get(ck): return c

    city_q = (await db.execute(
        select(Property.city,
               func.count(Property.id).label("total"),
               func.avg(Property.price).label("avg_price"),
               func.avg(Property.price_per_sqft).label("avg_psf"),
               func.avg(Property.roi_score).label("avg_roi"))
        .where(Property.is_active == True)
        .group_by(Property.city)
    )).all()

    city_summary = [{"city": r.city, "total_listings": r.total,
                     "avg_price": round(r.avg_price or 0, 2),
                     "avg_price_per_sqft": round(r.avg_psf or 0, 2),
                     "avg_roi_score": round(r.avg_roi or 0, 2)} for r in city_q]

    area_q = (await db.execute(
        select(Property.area, Property.city,
               func.count(Property.id).label("total"),
               func.count(Property.id).filter(Property.status == PropertyStatus.AVAILABLE).label("avail"),
               func.avg(Property.price).label("avg_price"),
               func.avg(Property.price_per_sqft).label("avg_psf"),
               func.avg(Property.roi_score).label("avg_roi"))
        .where(Property.is_active == True)
        .group_by(Property.area, Property.city)
        .order_by(func.count(Property.id).desc())
        .limit(30)
    )).all()

    area_stats = [AreaStats(area=r.area, city=r.city,
                            avg_price=round(r.avg_price or 0, 2),
                            avg_price_per_sqft=round(r.avg_psf or 0, 2),
                            avg_rental_yield_pct=round(r.avg_roi or 0, 2),
                            total_listings=r.total, available_listings=r.avail or 0)
                  for r in area_q]

    totals = (await db.execute(
        select(func.count(Property.id).label("t"),
               func.count(Property.id).filter(Property.status == PropertyStatus.AVAILABLE).label("a"),
               func.avg(Property.roi_score).label("roi"))
        .where(Property.is_active == True)
    )).one()

    resp = DashboardResponse(city_summary=city_summary, area_stats=area_stats,
                              total_properties=totals.t or 0,
                              total_available=totals.a or 0,
                              avg_roi_score=round(totals.roi or 0, 2))
    await cache_set(ck, resp.model_dump(), 300)
    return resp

@router.get("/area/{city}", response_model=list[AreaStats])
async def area_stats(city: City, db: AsyncSession=Depends(get_db), _=Depends(get_current_active_user)):
    ck = f"dashboard:area:{city}"
    if c := await cache_get(ck): return c
    q = (await db.execute(
        select(Property.area, Property.city,
               func.count(Property.id).label("total"),
               func.count(Property.id).filter(Property.status == PropertyStatus.AVAILABLE).label("avail"),
               func.avg(Property.price).label("avg_price"),
               func.avg(Property.price_per_sqft).label("avg_psf"),
               func.avg(Property.roi_score).label("avg_roi"))
        .where(Property.is_active == True, Property.city == city)
        .group_by(Property.area, Property.city)
        .order_by(func.avg(Property.price_per_sqft).desc())
    )).all()
    result = [AreaStats(area=r.area, city=r.city,
                        avg_price=round(r.avg_price or 0, 2),
                        avg_price_per_sqft=round(r.avg_psf or 0, 2),
                        avg_rental_yield_pct=round(r.avg_roi or 0, 2),
                        total_listings=r.total, available_listings=r.avail or 0)
              for r in q]
    await cache_set(ck, [r.model_dump() for r in result], 300)
    return result
