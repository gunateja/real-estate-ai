"""
decision/engine.py
==================
Investment decision engine for real estate.
Produces BUY / WATCH / PASS signals with score breakdowns.
Mirrors the trader's decision/engine.py architecture.
"""

from typing import Optional
import pandas as pd
import config.settings as cfg
from features.engineering import compute_roi_score
from utils.logger import get_logger

log = get_logger(__name__)

# ── Thresholds ────────────────────────────────────────────────────────────────
BUY_THRESHOLD   = 0.62   # invest_score threshold for BUY signal
WATCH_THRESHOLD = 0.45   # invest_score threshold for WATCH signal
MIN_YIELD_PCT   = cfg.MIN_RENTAL_YIELD


def analyze_property(row: dict, ml_predicted_price: Optional[float] = None) -> dict:
    """
    Analyse a single property and return a structured signal dict.

    Signal tiers:
      BUY  — strong investment case, price attractive vs fair value
      WATCH — decent fundamentals, wait for better entry
      PASS  — poor yield / overpriced / risky
    """
    price        = row.get("price", 0)
    rent_monthly = row.get("rent_monthly", 0)
    age          = row.get("age_years", 5)
    sqft         = row.get("sqft", 1000)
    ptype        = row.get("property_type", "Apartment")
    invest_score = row.get("invest_score", 0)

    amenities = {k: row.get(k, 0) for k in
                 ["has_parking", "has_gym", "has_pool", "is_furnished",
                  "has_lift", "has_security"]}

    yield_pct = (rent_monthly * 12 / price * 100) if (price > 0 and rent_monthly > 0) else 0

    # ── Score breakdown ───────────────────────────────────────────────────────
    yield_score   = min(yield_pct / 8.0, 1.0)
    age_score     = max(0.0, 1.0 - age / 30)
    amenity_score = sum(amenities.values()) / len(amenities)
    size_score    = 1.0 if 800 <= sqft <= 2500 else 0.6
    price_score   = 1.0 if 3_00_000 <= price <= 1_50_00_000 else 0.7

    # ML fair-value discount check
    ml_discount = 0.0
    if ml_predicted_price and ml_predicted_price > 0:
        discount = (ml_predicted_price - price) / ml_predicted_price
        ml_discount = max(0, min(discount * 2, 1.0))  # up to 0.5 bonus at 25% below fair

    composite = (
        yield_score   * 0.35 +
        age_score     * 0.18 +
        amenity_score * 0.15 +
        size_score    * 0.10 +
        price_score   * 0.12 +
        ml_discount   * 0.10
    )

    # ── Signal ────────────────────────────────────────────────────────────────
    filter_reasons = []
    if ptype == "Plot":
        filter_reasons.append("Plot: no rental yield")
    if yield_pct < MIN_YIELD_PCT and ptype not in ("Plot", "Commercial"):
        filter_reasons.append(f"Low yield {yield_pct:.1f}% < {MIN_YIELD_PCT}%")
    if age > 20:
        filter_reasons.append(f"Old property ({age}y)")

    filter_passed = len(filter_reasons) == 0

    if composite >= BUY_THRESHOLD and filter_passed:
        signal = "BUY"
    elif composite >= WATCH_THRESHOLD:
        signal = "WATCH"
    else:
        signal = "PASS"

    return {
        **row,
        "signal":         signal,
        "composite_score":round(composite, 4),
        "yield_pct":      round(yield_pct, 3),
        "score_breakdown":{
            "yield":   round(yield_score, 3),
            "age":     round(age_score, 3),
            "amenity": round(amenity_score, 3),
            "size":    round(size_score, 3),
            "price":   round(price_score, 3),
            "ml_disc": round(ml_discount, 3),
        },
        "filter_passed":  filter_passed,
        "filter_reasons": filter_reasons,
        "ml_fair_value":  ml_predicted_price,
        "ml_discount_pct":round(ml_discount * 50, 1),
    }


def analyze_all(df: pd.DataFrame, model=None) -> list:
    """Run analysis on all rows in df. Returns list of signal dicts."""
    results = []
    for _, row in df.iterrows():
        rd = row.to_dict()
        ml_price = None
        if model is not None:
            try:
                pred = model.predict(rd)
                ml_price = pred["predicted_price"]
                rd["ml_predicted_price"] = ml_price
                rd["ml_price_per_sqft"]  = pred["price_per_sqft"]
                rd["ml_confidence"]      = pred["confidence"]
            except Exception:
                pass
        results.append(analyze_property(rd, ml_price))
    log.info(f"Analysed {len(results)} properties | "
             f"BUY: {sum(1 for r in results if r['signal']=='BUY')} | "
             f"WATCH: {sum(1 for r in results if r['signal']=='WATCH')}")
    return results
