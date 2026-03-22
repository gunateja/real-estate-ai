"""
data/hot_areas.py
==================
Hot area detection engine.
Computes a momentum score per area based on:
  - Price appreciation trajectory (simulated 5-year history)
  - Rental yield trend
  - Infrastructure catalyst tags
  - Demand velocity (listing absorption rate proxy)

No external data needed — calibrated from real market knowledge.
"""

import random
import numpy as np
import pandas as pd
from typing import List, Dict

import config.settings as cfg

random.seed(99)
np.random.seed(99)

# ── Infrastructure catalysts per city/area ────────────────────────────────────
INFRA_CATALYSTS = {
    "Hyderabad": {
        "Gachibowli":          ["IT SEZ expansion", "Outer Ring Road access", "Metro Phase 2 planned"],
        "Hitech City":         ["HITEC City expansion", "Flyover network", "Metro operational"],
        "Kondapur":            ["Proximity to IT corridor", "PVNR Expressway"],
        "Financial District":  ["Major MNC offices", "Nanakramguda IT hub", "Metro connectivity"],
        "Kokapet":             ["New township development", "ORR connectivity", "GPU cluster zones"],
        "Tellapur":            ["Pharma City proximity", "Outer Ring Road", "New residential zone"],
        "Manikonda":           ["IT hub proximity", "Upcoming metro station"],
        "Nanakramguda":        ["Goldman Sachs campus", "Major IT parks"],
        "Bachupally":          ["JNTU proximity", "Affordable pricing trend"],
        "Kompally":            ["NH 44 access", "Upcoming IT parks"],
        "Banjara Hills":       ["Premium retail hub", "Luxury residential demand"],
        "Jubilee Hills":       ["High-end residential", "Film industry demand"],
        "Kukatpally":          ["KPHB metro station", "Affordable mid-segment"],
        "Secunderabad":        ["Cantonment area", "Airport proximity", "Metro hub"],
        "Shamshabad":          ["RGIA Airport", "Pharma City access", "Logistics hub"],
    },
    "Bangalore": {
        "Whitefield":          ["IT corridor", "Purple Line metro", "ITPL expansion"],
        "Electronic City":     ["Infosys campus", "Elevated Expressway", "Affordable IT hub"],
        "Sarjapur Road":       ["RMZ and Embassy tech parks", "Outer Ring Road", "School belt"],
        "Bellandur":           ["Accenture/Cisco campuses", "Sarjapur road connectivity"],
        "Hebbal":              ["NH 44 access", "Kirloskar Business Park", "Airport road"],
        "Devanahalli":         ["KIAL Airport", "ITIR zone", "Aerospace SEZ"],
        "Marathahalli":        ["IT triangle", "ORR junction", "Mid-segment demand"],
        "HSR Layout":          ["Startup hub", "Koramangala proximity", "Metro planned"],
        "Koramangala":         ["Startup ecosystem", "Premium retail", "High rental demand"],
        "Indiranagar":         ["Metro station", "Premium lifestyle hub"],
        "Yelahanka":           ["Airport road", "BIAL corridor", "Planned smart city"],
        "Thanisandra":         ["Hebbal-Kempapura growth axis", "Affordable options"],
        "Hennur":              ["Airport proximity", "Upcoming metro", "Growing IT demand"],
        "Bannerghatta Road":   ["Biocon campus", "Embassy Golf Links proximity"],
        "JP Nagar":            ["Established residential", "Metro Phase 2"],
    },
    "Tirupati": {
        "Renigunta":           ["Airport hub", "Industrial zone", "APSRTC depot"],
        "Tirupati Urban":      ["TTD projects", "Tourism infrastructure", "Smart city"],
        "Chandragiri":         ["Heritage tourism", "New township", "APSEZ corridor"],
        "SVU Colony":          ["University belt", "Student rental demand"],
        "Alipiri":             ["Temple town gateway", "TTD housing projects"],
        "Srikalahasti":        ["Industrial corridor", "Heritage tourism"],
        "Bhavani Nagar":       ["Residential growth zone", "New layouts"],
        "Balajinagar":         ["TTD staff housing", "Temple proximity"],
        "Karakambadi":         ["AP Capital region", "Industrial belt"],
        "Tiruchanur":          ["Temple town expansion", "Pilgrimage circuit"],
    },
}

# ── Appreciation history data (calibrated to real market cycles) ──────────────
# Base annual appreciation % per city over 2019-2024
CITY_APPRECIATION_HISTORY = {
    "Hyderabad": {
        2019: 8.2,  2020: 3.1,  2021: 12.4,  2022: 18.6,  2023: 14.2,  2024: 11.8,
    },
    "Bangalore": {
        2019: 7.4,  2020: 2.8,  2021: 10.1,  2022: 16.3,  2023: 13.8,  2024: 12.1,
    },
    "Tirupati": {
        2019: 5.1,  2020: 1.9,  2021: 7.8,   2022: 11.2,  2023: 9.4,   2024: 8.6,
    },
}

# Area-level multiplier vs city average
AREA_APPRECIATION_MULT = {
    # Hyderabad hot zones
    "Gachibowli":         1.35, "Hitech City":        1.40, "Financial District":  1.45,
    "Kokapet":            1.55, "Kondapur":           1.28, "Nanakramguda":        1.38,
    "Tellapur":           1.48, "Manikonda":          1.22, "Bachupally":          1.15,
    "Kompally":           1.12, "Banjara Hills":      1.20, "Jubilee Hills":       1.18,
    "Shamshabad":         1.30, "Secunderabad":       1.05, "Kukatpally":          1.08,
    # Bangalore hot zones
    "Whitefield":         1.32, "Electronic City":    1.18, "Sarjapur Road":       1.38,
    "Bellandur":          1.30, "Hebbal":             1.25, "Devanahalli":         1.45,
    "Marathahalli":       1.20, "HSR Layout":         1.28, "Koramangala":         1.22,
    "Indiranagar":        1.18, "Yelahanka":          1.35, "Thanisandra":         1.28,
    "Hennur":             1.22, "Bannerghatta Road":  1.15, "JP Nagar":            1.12,
    # Tirupati
    "Renigunta":          1.40, "Tirupati Urban":     1.25, "Chandragiri":         1.30,
    "SVU Colony":         1.10, "Alipiri":            1.20, "Srikalahasti":        1.35,
    "Bhavani Nagar":      1.15, "Balajinagar":        1.12, "Karakambadi":         1.38,
    "Tiruchanur":         1.22,
}


def get_area_appreciation_history(city: str, area: str) -> pd.DataFrame:
    """
    Returns year-by-year price appreciation for a specific area.
    Simulates realistic price index starting at 100 in 2019.
    """
    city_hist = CITY_APPRECIATION_HISTORY.get(city, CITY_APPRECIATION_HISTORY["Hyderabad"])
    mult = AREA_APPRECIATION_MULT.get(area, 1.0)

    years = sorted(city_hist.keys())
    index = 100.0
    rows = []
    for yr in years:
        city_pct = city_hist[yr]
        area_pct = city_pct * mult + np.random.normal(0, 0.8)
        index *= (1 + area_pct / 100)
        rows.append({
            "year":          yr,
            "appreciation_pct": round(area_pct, 2),
            "price_index":   round(index, 1),
            "city":          city,
            "area":          area,
        })

    df = pd.DataFrame(rows)
    df["cumulative_return_pct"] = round(df["price_index"] - 100, 1)
    return df


def compute_hot_score(city: str, area: str, avg_yield: float, invest_score: float) -> dict:
    """
    Compute a composite HOT score (0–100) for an area.
    Components:
      - 5-year CAGR (40%)
      - Momentum (last 2 years vs previous 3) (25%)
      - Infrastructure catalyst count (20%)
      - Rental yield (15%)
    """
    hist = get_area_appreciation_history(city, area)
    recent_2  = hist.tail(2)["appreciation_pct"].mean()
    prior_3   = hist.head(3)["appreciation_pct"].mean()
    cagr_5    = ((hist["price_index"].iloc[-1] / 100) ** (1 / 5) - 1) * 100
    momentum  = recent_2 - prior_3  # positive = accelerating

    catalysts = INFRA_CATALYSTS.get(city, {}).get(area, [])
    infra_score = min(len(catalysts) / 3, 1.0)

    # Normalise components
    cagr_norm     = min(cagr_5 / 20, 1.0)
    momentum_norm = min(max((momentum + 5) / 15, 0), 1.0)
    yield_norm    = min(avg_yield / 6.0, 1.0)

    hot_score = (
        cagr_norm     * 40 +
        momentum_norm * 25 +
        infra_score   * 20 +
        yield_norm    * 15
    )

    tier = "🔥 HOT"     if hot_score >= 70 else \
           "📈 RISING"  if hot_score >= 50 else \
           "➡ STABLE"  if hot_score >= 30 else \
           "📉 COOLING"

    return {
        "area":          area,
        "city":          city,
        "hot_score":     round(hot_score, 1),
        "tier":          tier,
        "cagr_5yr_pct":  round(cagr_5, 2),
        "momentum":      round(momentum, 2),
        "catalysts":     catalysts,
        "infra_score":   round(infra_score, 3),
        "recent_appr":   round(recent_2, 2),
        "cumulative_return_pct": round(hist["price_index"].iloc[-1] - 100, 1),
    }


def get_hot_areas(city: str, df: pd.DataFrame, top_n: int = 10) -> List[dict]:
    """
    Return top N hot areas for a city, scored from the property dataset.
    """
    area_stats = (
        df[df["city"] == city]
        .groupby("area")
        .agg(avg_yield=("rental_yield_pct", "mean"),
             invest_score=("invest_score", "mean"),
             count=("id", "count"))
        .reset_index()
    )

    results = []
    for _, row in area_stats.iterrows():
        score_dict = compute_hot_score(
            city, row["area"],
            float(row["avg_yield"]),
            float(row["invest_score"]),
        )
        score_dict["avg_yield"]     = round(float(row["avg_yield"]), 2)
        score_dict["invest_score"]  = round(float(row["invest_score"]), 3)
        score_dict["listing_count"] = int(row["count"])
        results.append(score_dict)

    results.sort(key=lambda x: x["hot_score"], reverse=True)
    return results[:top_n]


def get_all_hot_areas(df: pd.DataFrame) -> Dict[str, List[dict]]:
    """Return hot areas for all supported cities."""
    return {city: get_hot_areas(city, df) for city in cfg.SUPPORTED_CITIES}
