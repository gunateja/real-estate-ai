"""
llm/verdict.py
===============
AI Investment Verdict Engine.
Generates:
  - Bull points (positive reasons to invest)
  - Bear points (risks / cons)
  - Overall verdict (BUY / HOLD / AVOID) with reasoning
  - Confidence level
  - Suggested action plan

Uses GPT-4o-mini when available, else detailed rule-based engine.
"""

import json
from typing import List, Dict
import config.settings as cfg
from utils.helpers import format_inr, roi_color
from utils.logger import get_logger

log = get_logger(__name__)


# ── Rule-based verdict generator ──────────────────────────────────────────────

def _rule_based_verdict(prop: dict, hot_data: dict = None) -> dict:
    price       = prop.get("price", 0)
    rent        = prop.get("rent_monthly", 0)
    yield_pct   = prop.get("rental_yield_pct", 0)
    score       = prop.get("invest_score", 0)
    age         = prop.get("age_years", 0)
    city        = prop.get("city", "")
    area        = prop.get("area", "")
    ptype       = prop.get("property_type", "Apartment")
    sqft        = prop.get("sqft", 1200)
    has_parking = prop.get("has_parking", 0)
    has_gym     = prop.get("has_gym", 0)
    has_pool    = prop.get("has_pool", 0)
    furnished   = prop.get("is_furnished", 0)
    bedrooms    = prop.get("bedrooms", 2)
    possession  = prop.get("possession", "Ready to Move")
    ml_price    = prop.get("ml_predicted_price", 0)
    ml_disc     = prop.get("ml_discount_pct", 0)
    hot_score   = hot_data.get("hot_score", 50) if hot_data else 50
    cagr        = hot_data.get("cagr_5yr_pct", 8.0) if hot_data else 8.0
    catalysts   = hot_data.get("catalysts", []) if hot_data else []
    momentum    = hot_data.get("momentum", 0) if hot_data else 0
    cum_return  = hot_data.get("cumulative_return_pct", 40) if hot_data else 40

    bull_points: List[str] = []
    bear_points: List[str] = []

    # ── Bull points ──────────────────────────────────────────────
    if yield_pct >= 5.0:
        bull_points.append(f"Strong rental yield of {yield_pct:.1f}% — well above bank FD rates of ~7%")
    elif yield_pct >= 3.5:
        bull_points.append(f"Decent rental yield of {yield_pct:.1f}% with potential to improve on lease renewal")

    if cagr >= 12:
        bull_points.append(f"{area} has delivered {cagr:.1f}% CAGR over 5 years — top-quartile appreciation")
    elif cagr >= 8:
        bull_points.append(f"Consistent {cagr:.1f}% annual appreciation in {area} over the past 5 years")

    if momentum > 2:
        bull_points.append(f"Accelerating price momentum — last 2 years up {momentum:+.1f}% vs prior trend")

    if cum_return >= 60:
        bull_points.append(f"₹100 invested in {area} in 2019 is worth ₹{100 + cum_return:.0f} today ({cum_return:.0f}% return)")

    for cat in catalysts[:2]:
        bull_points.append(f"Infrastructure catalyst: {cat}")

    if ml_disc > 5:
        bull_points.append(f"Priced {ml_disc:.1f}% below ML fair-value estimate — attractive entry point")

    if possession == "Ready to Move":
        bull_points.append("Ready to move — immediate rental income, no construction risk")

    if has_parking and has_gym:
        bull_points.append("Premium amenities (parking + gym) command higher rent and retain tenants longer")

    if furnished:
        bull_points.append("Fully furnished — typically commands 15–20% higher rent than bare units")

    if sqft >= 1200 and bedrooms >= 2:
        bull_points.append(f"{bedrooms}BHK configuration ({sqft:,} sqft) has broadest tenant pool in {city}")

    if hot_score >= 70:
        bull_points.append(f"{area} rated HOT (score {hot_score:.0f}/100) — high investor demand zone")

    if score >= 0.70:
        bull_points.append(f"High composite investment score of {score:.2f}/1.0 — top 20% of scanned properties")

    # ── Bear points ──────────────────────────────────────────────
    if age > 15:
        bear_points.append(f"Property is {age} years old — may require maintenance capex of ₹2–5L in near term")
    elif age > 8:
        bear_points.append(f"At {age} years, some fixtures/fittings may need renewal soon")

    if yield_pct < 2.5 and ptype != "Plot":
        bear_points.append(f"Low yield of {yield_pct:.1f}% barely covers inflation — primarily a capital-gain play")

    if price > 15_000_000:
        bear_points.append("Premium price point limits the buyer pool on exit — longer Days-on-Market risk")

    if ptype == "Plot":
        bear_points.append("Plots generate no rental income — pure capital appreciation bet with holding cost")

    if not has_parking:
        bear_points.append("No dedicated parking — reduces rental value and resale appeal in urban markets")

    if "Under Construction" in possession:
        bear_points.append("Under-construction property — possession risk, builder delivery track record matters")

    if momentum < -1:
        bear_points.append(f"Price momentum is decelerating in {area} — market may be cooling")

    if yield_pct > 0 and price > 0:
        years_to_recover = price / (rent * 12) if rent > 0 else 99
        if years_to_recover > 25:
            bear_points.append(f"Payback period of {years_to_recover:.0f} years at current rent is long")

    if hot_score < 40:
        bear_points.append(f"{area} shows limited momentum — better options may exist nearby")

    if ml_disc < -5:
        bear_points.append(f"Listed {abs(ml_disc):.1f}% above ML fair-value estimate — overpriced vs comparables")

    if not bear_points:
        bear_points.append("No major red flags identified — standard due diligence on title and builder still applies")

    # ── Verdict ──────────────────────────────────────────────────
    bull_weight = len(bull_points) * 1.0 + (yield_pct / 4) + (cagr / 10) + score * 3
    bear_weight = len(bear_points) * 1.0 + (1 if age > 15 else 0) * 2

    net = bull_weight - bear_weight

    if net >= 6 and yield_pct >= 3.5 and score >= 0.60:
        verdict    = "STRONG BUY"
        verdict_color = "#00c896"
        confidence = 0.82
        action     = "Move quickly — book a site visit and get legal documents verified within 7 days"
    elif net >= 3 and score >= 0.50:
        verdict    = "BUY"
        verdict_color = "#34d399"
        confidence = 0.70
        action     = "Good investment — negotiate 3–5% discount, verify title, proceed within 30 days"
    elif net >= 0:
        verdict    = "HOLD / WATCH"
        verdict_color = "#f5c542"
        confidence = 0.58
        action     = "Monitor for 1–2 months — check if price corrects or yield improves before committing"
    else:
        verdict    = "AVOID"
        verdict_color = "#ff4d6a"
        confidence = 0.65
        action     = "Skip this property — better ROI available in the same budget in this city"

    # Suggested holding period
    if ptype in ("Apartment", "Independent House"):
        holding = "3–5 years for optimal capital gains + rental income"
    elif ptype == "Villa":
        holding = "5–7 years — premium segment appreciates slower but more steadily"
    elif ptype == "Plot":
        holding = "5–10 years — plots are illiquid; need long horizon for returns"
    else:
        holding = "3–5 years with active property management"

    return {
        "verdict":        verdict,
        "verdict_color":  verdict_color,
        "confidence":     confidence,
        "bull_points":    bull_points[:6],
        "bear_points":    bear_points[:4],
        "action":         action,
        "holding_period": holding,
        "expected_return":f"{round(cagr + yield_pct, 1)}% total annual return (appreciation + yield)",
        "method":         "rules",
    }


# ── LLM-powered verdict ───────────────────────────────────────────────────────

def generate_verdict(prop: dict, hot_data: dict = None) -> dict:
    """
    Generate full investment verdict for a property.
    Returns structured dict with bull/bear points and overall verdict.
    """
    if not cfg.LLM_ENABLED:
        return _rule_based_verdict(prop, hot_data)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=cfg.OPENAI_API_KEY)

        hot_str = ""
        if hot_data:
            hot_str = f"""
Hot Area Data:
- Hot Score: {hot_data.get('hot_score')}/100 ({hot_data.get('tier')})
- 5Y CAGR: {hot_data.get('cagr_5yr_pct')}%
- Momentum: {hot_data.get('momentum'):+.1f}% vs prior trend
- Cumulative return since 2019: {hot_data.get('cumulative_return_pct')}%
- Infrastructure catalysts: {', '.join(hot_data.get('catalysts', [])[:3])}"""

        prompt = f"""You are a senior Indian real estate investment analyst.
Analyse this property and return a JSON investment verdict.
Be specific to Indian market conditions, {prop.get('city')} micro-market, and current 2024-25 real estate cycle.

PROPERTY:
- City/Area: {prop.get('city')} / {prop.get('area')}
- Type: {prop.get('property_type')} | {prop.get('bedrooms')}BHK | {prop.get('sqft')} sqft
- Price: ₹{prop.get('price',0):,.0f} (₹{prop.get('price_per_sqft',0):,.0f}/sqft)
- Monthly Rent: ₹{prop.get('rent_monthly',0):,.0f} | Yield: {prop.get('rental_yield_pct',0):.2f}%
- Age: {prop.get('age_years',0)} years | Score: {prop.get('invest_score',0):.3f}
- Amenities: Parking={prop.get('has_parking',0)} Gym={prop.get('has_gym',0)} Pool={prop.get('has_pool',0)} Furnished={prop.get('is_furnished',0)}
- Possession: {prop.get('possession','?')}
- ML Fair Value: ₹{prop.get('ml_predicted_price',0):,.0f} ({prop.get('ml_discount_pct',0):+.1f}% vs listed)
{hot_str}

Return ONLY valid JSON (no markdown, no extra text):
{{
  "verdict": "STRONG BUY|BUY|HOLD|AVOID",
  "verdict_color": "#00c896|#34d399|#f5c542|#ff4d6a",
  "confidence": 0.0-1.0,
  "bull_points": ["point 1", "point 2", "point 3", "point 4", "point 5"],
  "bear_points": ["risk 1", "risk 2", "risk 3"],
  "action": "specific actionable next step",
  "holding_period": "recommended holding period with rationale",
  "expected_return": "total annual return estimate",
  "method": "gpt"
}}"""

        resp = client.chat.completions.create(
            model=cfg.LLM_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=600,
            temperature=0.3,
        )
        raw = resp.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        result = json.loads(raw)
        result["method"] = "gpt"
        return result

    except Exception as e:
        log.warning(f"LLM verdict failed: {e} — using rules")
        return _rule_based_verdict(prop, hot_data)
