"""
AI endpoints — all v3 features:
  POST /api/v1/ai/predict-price      — XGBoost fair price
  POST /api/v1/ai/recommend          — property recommendations
  POST /api/v1/ai/emi                — EMI calculator
  GET  /api/v1/ai/market-trends      — area market stats
  GET  /api/v1/ai/hot-areas          — hot area ranking
  POST /api/v1/ai/verdict            — AI bull/bear/verdict
  POST /api/v1/ai/generate-agreement — agreement generator
"""

import structlog
from typing import Optional, List, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel, Field

from app.db.session import get_db
from app.models.property import Property, PropertyStatus, City
from app.schemas.ai import (
    FairPriceRequest, FairPriceResponse,
    RecommendationRequest, RecommendationResponse, PropertyRecommendation,
    EMIRequest, EMIResponse,
)
from app.schemas.property import PropertyResponse
from app.services.ml_service import MLService
from app.api.deps import get_current_active_user
from app.core.cache import cache_get, cache_set
from app.core.config import settings

router = APIRouter()
log    = structlog.get_logger()
ml_svc = MLService()


# ── Predict Price ─────────────────────────────────────────────────────────────
@router.post("/predict-price", response_model=FairPriceResponse)
@router.post("/fair-price",    response_model=FairPriceResponse)
async def predict_price(payload: FairPriceRequest, _=Depends(get_current_active_user)):
    ck = f"ai:price:{payload.model_dump_json()}"
    if c := await cache_get(ck):
        return c
    try:
        result = await ml_svc.predict_price(payload)
        await cache_set(ck, result.model_dump(), 600)
        return result
    except Exception as e:
        log.error("predict_price_error", error=str(e))
        raise HTTPException(503, "Price prediction unavailable")


# ── Recommend Properties ──────────────────────────────────────────────────────
@router.post("/recommend", response_model=RecommendationResponse)
async def recommend(
    payload: RecommendationRequest,
    db: AsyncSession = Depends(get_db),
    _=Depends(get_current_active_user),
):
    conds = [
        Property.city    == payload.city,
        Property.price   <= payload.budget,
        Property.status  == PropertyStatus.AVAILABLE,
        Property.is_active == True,
    ]
    if payload.property_type: conds.append(Property.property_type == payload.property_type)
    if payload.min_sqft:      conds.append(Property.sqft >= payload.min_sqft)
    if payload.bedrooms:      conds.append(Property.bedrooms >= payload.bedrooms)

    rows = (await db.execute(
        select(Property).where(and_(*conds))
        .order_by(Property.roi_score.desc().nulls_last())
        .limit(payload.limit * 3)
    )).scalars().all()

    recs = []
    for p in rows:
        roi  = p.roi_score or 0.0
        tags = []
        if roi > 6:          tags.append(f"High yield {roi:.1f}%")
        if p.has_parking:    tags.append("Parking")
        if p.is_furnished:   tags.append("Furnished")
        if p.has_gym:        tags.append("Gym")
        recs.append(PropertyRecommendation(
            property=PropertyResponse.model_validate(p),
            roi_score=roi,
            estimated_annual_return_pct=roi,
            match_score=round(min(roi / 10, 1.0) * 100, 1),
            recommendation_reason="; ".join(tags) or "Matches criteria",
        ))
    recs.sort(key=lambda x: x.match_score, reverse=True)
    return RecommendationResponse(
        recommendations=recs[:payload.limit],
        total_found=len(rows),
        budget=payload.budget,
        city=payload.city,
    )


# ── EMI Calculator ────────────────────────────────────────────────────────────
@router.post("/emi", response_model=EMIResponse)
async def emi(payload: EMIRequest):
    P, r, n = payload.loan_amount, payload.interest_rate / 100 / 12, payload.tenure
    emi_val = P / n if r == 0 else P * r * (1+r)**n / ((1+r)**n - 1)
    total   = emi_val * n
    intrest = total - P
    return EMIResponse(
        emi=round(emi_val, 2), total_payment=round(total, 2),
        total_interest=round(intrest, 2), loan_amount=P,
        interest_rate=payload.interest_rate, tenure_months=n,
        amortization_summary={
            "year_1_interest":   round(P * r * 12, 2),
            "year_1_principal":  round(emi_val * 12 - P * r * 12, 2),
            "total_interest_pct":round(intrest / P * 100, 2),
        },
    )


# ── Market Trends ─────────────────────────────────────────────────────────────
@router.get("/market-trends")
async def market_trends(
    city: str = Query(...),
    limit: int = Query(20, ge=1, le=100),
    _=Depends(get_current_active_user),
):
    ck = f"ai:trends:{city}:{limit}"
    if c := await cache_get(ck):
        return c
    try:
        result = await ml_svc.get_market_trends(city=city, limit=limit)
        await cache_set(ck, result, 600)
        return result
    except Exception as e:
        log.warning("market_trends_fallback", error=str(e))
        return []


# ── Hot Areas ─────────────────────────────────────────────────────────────────
class HotArea(BaseModel):
    area: str; city: str; hot_score: float; tier: str
    cagr_5yr_pct: float; cumulative_return_pct: float
    momentum: float; catalysts: List[str]; avg_yield: float

@router.get("/hot-areas", response_model=List[HotArea])
async def hot_areas(
    city: str = Query(..., description="Hyderabad | Bangalore | Tirupati"),
    limit: int = Query(10, ge=1, le=30),
    _=Depends(get_current_active_user),
):
    ck = f"ai:hot:{city}:{limit}"
    if c := await cache_get(ck):
        return c
    try:
        from data.hot_areas import compute_hot_score
        from config.settings import CITY_AREAS
        areas   = CITY_AREAS.get(city, [])
        results = []
        for area in areas:
            hd = compute_hot_score(city, area, 4.0, 0.6)
            results.append(HotArea(
                area=area, city=city,
                hot_score=hd["hot_score"], tier=hd["tier"],
                cagr_5yr_pct=hd["cagr_5yr_pct"],
                cumulative_return_pct=hd["cumulative_return_pct"],
                momentum=hd["momentum"],
                catalysts=hd.get("catalysts", [])[:3],
                avg_yield=round(4.0 + hd["hot_score"] / 50, 2),
            ))
        results.sort(key=lambda x: x.hot_score, reverse=True)
        data = [r.model_dump() for r in results[:limit]]
        await cache_set(ck, data, 3600)
        return data
    except Exception as e:
        log.error("hot_areas_error", error=str(e))
        raise HTTPException(500, f"Hot areas failed: {str(e)}")


# ── AI Verdict ────────────────────────────────────────────────────────────────
class VerdictRequest(BaseModel):
    city: str; area: str; property_type: str = "Apartment"
    price: float; rent_monthly: float = 0; sqft: float = 1200
    bedrooms: int = 2; age_years: int = 5
    has_parking: bool = False; has_gym: bool = False
    has_pool: bool = False; is_furnished: bool = False
    rental_yield_pct: float = 0.0; invest_score: float = 0.5
    possession: str = "Ready to Move"
    ml_predicted_price: float = 0; ml_discount_pct: float = 0

class VerdictResponse(BaseModel):
    verdict: str; verdict_color: str; confidence: float
    bull_points: List[str]; bear_points: List[str]
    action: str; holding_period: str; expected_return: str; method: str

@router.post("/verdict", response_model=VerdictResponse)
async def investment_verdict(payload: VerdictRequest, _=Depends(get_current_active_user)):
    ck = f"ai:verdict:{payload.city}:{payload.area}:{int(payload.price)}"
    if c := await cache_get(ck):
        return c
    try:
        from llm.verdict import generate_verdict
        from data.hot_areas import compute_hot_score
        hot = compute_hot_score(payload.city, payload.area, payload.rental_yield_pct, payload.invest_score)
        result = generate_verdict(payload.model_dump(), hot)
        await cache_set(ck, result, 1800)
        return result
    except Exception as e:
        log.error("verdict_error", error=str(e))
        raise HTTPException(500, f"Verdict failed: {str(e)}")


# ── Agreement Generator ───────────────────────────────────────────────────────
class AgreementRequest(BaseModel):
    city: str; area: str; property_type: str = "Apartment"
    sqft: float = 1200; bedrooms: int = 2; price: float = 5000000
    rent_monthly: float = 0; floor: int = 1; total_floors: int = 10
    is_furnished: bool = False; has_parking: bool = False
    possession: str = "Ready to Move"; pincode: str = "500032"
    agreement_type: str = Field("rental", description="rental | sale_mou | revenue | mgmt")
    params: dict = {}
    use_llm: bool = True

@router.post("/generate-agreement")
async def generate_agreement(payload: AgreementRequest, _=Depends(get_current_active_user)):
    try:
        from data.agreements import generate_agreement as gen_ag
        prop = {k: v for k, v in payload.model_dump().items()
                if k not in ("agreement_type", "params", "use_llm")}
        # Pass OPENAI_API_KEY from settings into the module config
        import config.settings as cfg_mod
        cfg_mod.OPENAI_API_KEY = settings.OPENAI_API_KEY
        cfg_mod.LLM_ENABLED    = bool(settings.OPENAI_API_KEY)
        text = gen_ag(prop, payload.agreement_type, payload.params, payload.use_llm)
        return {"agreement_text": text, "type": payload.agreement_type}
    except Exception as e:
        log.error("agreement_error", error=str(e))
        raise HTTPException(500, f"Agreement generation failed: {str(e)}")
