"""
llm/analyzer.py
================
OpenAI-powered property analysis.
Mirrors the trader's llm/analyzer.py pattern exactly.
"""

import json
from typing import Optional

import config.settings as cfg
from utils.helpers import format_inr
from utils.logger import get_logger

log = get_logger(__name__)


def basic_sentiment(text: str) -> str:
    """Keyword-based fallback when OpenAI is not configured."""
    text = text.lower()
    pos = ["growth", "appreciation", "demand", "metro", "it hub", "infrastructure",
           "employment", "development", "luxury", "premium", "new launch"]
    neg = ["flood", "legal", "dispute", "encroachment", "pollution", "slum",
           "noise", "crime", "delay", "loss", "dip", "decline"]
    score = sum(1 for w in pos if w in text) - sum(1 for w in neg if w in text)
    if score > 0:
        return "Positive"
    if score < 0:
        return "Negative"
    return "Neutral"


def analyze_property_llm(prop: dict) -> dict:
    """
    Deep AI analysis of a property using OpenAI GPT-4o-mini.
    Returns structured dict with summary, bull/bear case, risk, recommendation.
    Falls back gracefully when no API key.
    """
    if not cfg.LLM_ENABLED:
        return _keyword_analysis(prop)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)

        prompt = f"""You are an expert Indian real estate investment analyst.
Analyse this property and respond ONLY with valid JSON — no markdown, no extra text.

Property:
- City: {prop.get('city')}
- Area: {prop.get('area')}
- Type: {prop.get('property_type')}
- Size: {prop.get('sqft')} sqft | {prop.get('bedrooms')} BHK
- Price: ₹{prop.get('price',0):,.0f} (₹{prop.get('price_per_sqft',0):,.0f}/sqft)
- Monthly Rent: ₹{prop.get('rent_monthly',0):,.0f}
- Rental Yield: {prop.get('rental_yield_pct',0):.2f}%
- Age: {prop.get('age_years',0)} years
- Amenities: Parking={prop.get('has_parking',0)} Gym={prop.get('has_gym',0)} Pool={prop.get('has_pool',0)} Furnished={prop.get('is_furnished',0)}
- Investment Score: {prop.get('invest_score',0):.3f}/1.0
- Signal: {prop.get('signal','?')}

Respond with this exact JSON:
{{
  "summary": "2-sentence investment summary",
  "bull_case": "strongest reason to buy",
  "bear_case": "biggest risk",
  "risk_level": "low|medium|high",
  "recommendation": "BUY|WATCH|AVOID",
  "target_buyer": "who should buy this",
  "price_outlook": "short 1-sentence price outlook for {prop.get('area')} {prop.get('city')}",
  "key_insight": "one contrarian or non-obvious insight"
}}"""

        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.3,
        )
        raw = resp.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
        result["method"] = "gpt"
        return result

    except Exception as e:
        log.warning(f"LLM analysis failed: {e} — using keyword fallback")
        return _keyword_analysis(prop)


def _keyword_analysis(prop: dict) -> dict:
    """Rule-based analysis used when LLM is unavailable."""
    yield_pct = prop.get("rental_yield_pct", 0)
    score     = prop.get("invest_score", 0)
    city      = prop.get("city", "")
    area      = prop.get("area", "")
    ptype     = prop.get("property_type", "")
    age       = prop.get("age_years", 0)

    # Risk
    risk = "low"
    if age > 15 or yield_pct < 2.5:
        risk = "high"
    elif age > 8 or yield_pct < 3.5:
        risk = "medium"

    # Recommendation
    if score >= 0.65 and yield_pct >= cfg.MIN_RENTAL_YIELD:
        rec = "BUY"
    elif score >= 0.45:
        rec = "WATCH"
    else:
        rec = "AVOID"

    # City-specific insights
    city_insights = {
        "Hyderabad": f"{area} benefits from Hyderabad's booming IT corridor and strong rental demand from tech professionals.",
        "Bangalore": f"{area} is in Bangalore's established tech belt with consistent rental demand from MNC employees.",
        "Tirupati": f"{area} in Tirupati offers affordable entry with stable demand from pilgrimage tourism.",
    }

    return {
        "summary":      f"{ptype} in {area}, {city} with {yield_pct:.1f}% rental yield. Investment score: {score:.2f}/1.0.",
        "bull_case":    f"Steady rental demand in {area} with {yield_pct:.1f}% yield above bank FD rates.",
        "bear_case":    f"{'Property age ({age}y) may require maintenance capex.' if age > 8 else 'Price appreciation depends on local infrastructure development.'}",
        "risk_level":   risk,
        "recommendation": rec,
        "target_buyer": "End-user" if yield_pct < 3 else "Investor seeking rental income",
        "price_outlook":city_insights.get(city, f"{area} shows stable price trajectory."),
        "key_insight":  "Compare with resale properties in same society for better price discovery.",
        "method":       "keyword",
    }


def get_market_commentary(city: str, area_stats: list) -> str:
    """Generate a market commentary for a city using LLM or keyword fallback."""
    if not cfg.LLM_ENABLED:
        return (
            f"{city} real estate shows varied opportunities across micro-markets. "
            f"Top areas by investment score indicate strong rental demand from "
            f"{'IT professionals' if city == 'Bangalore' else 'tech sector growth' if city == 'Hyderabad' else 'pilgrimage tourism'}. "
            f"Current market favours buyers with a 3–5 year investment horizon."
        )

    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)

        top_areas = ", ".join([a.get("area", "") for a in area_stats[:5]])
        prompt = (
            f"Write a 3-sentence investment commentary for {city} real estate market. "
            f"Top performing areas: {top_areas}. "
            f"Be specific, data-driven, and actionable for Indian investors."
        )
        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150,
            temperature=0.5,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        log.warning(f"Market commentary LLM failed: {e}")
        return f"{city} real estate market shows healthy activity with strong investor interest in premium micro-markets."
