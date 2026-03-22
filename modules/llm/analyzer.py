"""
llm/analyzer.py
================
OpenAI-powered property analysis — mirrors trader's llm/analyzer.py.
Falls back to keyword rules when OPENAI_API_KEY is not set.
"""

import json
import config.settings as cfg
from utils.logger import get_logger

log = get_logger(__name__)


def analyze_property_llm(prop: dict) -> dict:
    """Deep AI analysis of a property. Returns structured dict."""
    if not cfg.LLM_ENABLED:
        return _keyword_analysis(prop)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)
        prompt = f"""You are an expert Indian real estate investment analyst.
Analyse this property and respond ONLY with valid JSON — no markdown, no extra text.

Property:
- City: {prop.get('city')} | Area: {prop.get('area')}
- Type: {prop.get('property_type')} | Size: {prop.get('sqft')} sqft | {prop.get('bedrooms')} BHK
- Price: ₹{prop.get('price',0):,.0f} (₹{prop.get('price_per_sqft',0):,.0f}/sqft)
- Monthly Rent: ₹{prop.get('rent_monthly',0):,.0f} | Yield: {prop.get('rental_yield_pct',0):.2f}%
- Age: {prop.get('age_years',0)} years | Score: {prop.get('invest_score',0):.3f}
- Amenities: Parking={prop.get('has_parking',0)} Gym={prop.get('has_gym',0)} Pool={prop.get('has_pool',0)} Furnished={prop.get('is_furnished',0)}
- Signal: {prop.get('signal','?')}

Respond with exactly this JSON:
{{
  "summary": "2-sentence investment summary",
  "bull_case": "strongest reason to buy",
  "bear_case": "biggest risk",
  "risk_level": "low|medium|high",
  "recommendation": "BUY|WATCH|AVOID",
  "target_buyer": "who should buy this",
  "price_outlook": "1-sentence price outlook for this area",
  "key_insight": "one non-obvious insight"
}}"""

        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.3,
        )
        raw = resp.choices[0].message.content.strip().replace("```json","").replace("```","").strip()
        result = json.loads(raw)
        result["method"] = "gpt"
        return result
    except Exception as e:
        log.warning(f"LLM analysis failed: {e}")
        return _keyword_analysis(prop)


def _keyword_analysis(prop: dict) -> dict:
    yield_pct = prop.get("rental_yield_pct", 0)
    score     = prop.get("invest_score", 0)
    city      = prop.get("city", "")
    area      = prop.get("area", "")
    ptype     = prop.get("property_type", "")
    age       = prop.get("age_years", 0)

    risk = "low" if (age <= 8 and yield_pct >= 3.5) else "high" if (age > 15 or yield_pct < 2.5) else "medium"
    rec  = "BUY" if score >= 0.65 and yield_pct >= cfg.MIN_RENTAL_YIELD else "WATCH" if score >= 0.45 else "AVOID"

    city_context = {
        "Hyderabad": f"{area} benefits from Hyderabad's booming IT corridor and strong tech-sector rental demand.",
        "Bangalore": f"{area} in Bangalore's established tech belt commands consistent demand from MNC professionals.",
        "Tirupati":  f"{area} offers affordable entry with stable pilgrimage-driven rental demand year-round.",
    }
    return {
        "summary":      f"{ptype} in {area}, {city} with {yield_pct:.1f}% rental yield. Score: {score:.2f}/1.0.",
        "bull_case":    f"Rental yield of {yield_pct:.1f}% is {'above' if yield_pct > 4 else 'at'} market average with steady demand.",
        "bear_case":    f"{'Age ({age}y) may need maintenance capex.' if age > 8 else 'Price appreciation depends on local infra pipeline.'}",
        "risk_level":   risk,
        "recommendation": rec,
        "target_buyer": "End-user buyer" if yield_pct < 3.0 else "Rental income investor",
        "price_outlook":city_context.get(city, f"{area} shows stable price trajectory."),
        "key_insight":  "Compare with resale units in same society — 10-15% discount often available.",
        "method":       "keyword",
    }


def get_market_commentary(city: str, top_areas: list) -> str:
    """City-level market commentary via LLM or keyword fallback."""
    if not cfg.LLM_ENABLED:
        ctx = {
            "Hyderabad": "IT corridor expansion and metro connectivity are key price drivers.",
            "Bangalore": "Tech sector hiring cycles directly correlate with rental demand spikes.",
            "Tirupati":  "Infrastructure projects and YSRCP-era development are boosting real estate.",
        }
        return (
            f"{city} real estate offers selective opportunities. "
            f"{ctx.get(city,'')} "
            f"Top areas — {', '.join(top_areas[:3])} — show the strongest investment metrics. "
            f"A 3–5 year horizon is recommended for capital appreciation."
        )
    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)
        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content":
                f"Write a 3-sentence investment commentary for {city} real estate. "
                f"Top areas: {', '.join(top_areas[:5])}. Be specific and actionable for Indian investors."}],
            max_tokens=150, temperature=0.5,
        )
        return resp.choices[0].message.content.strip()
    except Exception:
        return f"{city} real estate shows healthy activity with strong demand in premium micro-markets."
