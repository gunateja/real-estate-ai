"""
data/property_data.py
=====================
Generates a realistic synthetic property dataset for Hyderabad, Bangalore,
and Tirupati — same approach as the trader's synthetic stock universe.

No external dataset downloads required. All data is generated from
city-specific pricing distributions calibrated to real market benchmarks.
"""

import json
import random
import hashlib
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

import config.settings as cfg
from utils.logger import get_logger

log = get_logger(__name__)

CACHE_FILE = cfg.DATA_DIR / "properties.json"
random.seed(42)
np.random.seed(42)

# ── Realistic distributions per city ─────────────────────────────────────────
CITY_CONFIG = {
    "Hyderabad": {
        "sqft_mean": 1350, "sqft_std": 480,
        "age_mean": 6,     "age_std": 4,
        "rent_yield_mean": 0.038, "rent_yield_std": 0.008,
        "n_properties": 180,
    },
    "Bangalore": {
        "sqft_mean": 1250, "sqft_std": 450,
        "age_mean": 7,     "age_std": 5,
        "rent_yield_mean": 0.035, "rent_yield_std": 0.007,
        "n_properties": 160,
    },
    "Tirupati": {
        "sqft_mean": 1100, "sqft_std": 380,
        "age_mean": 5,     "age_std": 3,
        "rent_yield_mean": 0.042, "rent_yield_std": 0.009,
        "n_properties": 60,
    },
}

PTYPE_SQFT_MULT = {
    "Apartment":        1.0,
    "Villa":            2.4,
    "Independent House":1.6,
    "Plot":             0.6,
    "Commercial":       1.2,
}

PTYPE_PRICE_MULT = {
    "Apartment":        1.00,
    "Villa":            1.30,
    "Independent House":0.92,
    "Plot":             0.55,
    "Commercial":       1.15,
}

AMENITY_PROB = {
    "has_parking": 0.72, "has_gym": 0.38,
    "has_pool": 0.20,    "is_furnished": 0.42,
    "has_lift":  0.68,   "has_security": 0.80,
}

FACINGS = ["East", "West", "North", "South", "North-East", "South-East"]


def _get_base_psf(city: str, ptype: str, area: str) -> float:
    city_cfg = cfg.CITY_BASE_PSF.get(city, {})
    ptype_cfg = city_cfg.get(ptype, {})
    psf = ptype_cfg.get(area, ptype_cfg.get("default", 6000))
    # Add realistic noise ±12%
    return float(psf * np.random.uniform(0.88, 1.12))


def _make_property_id(city: str, area: str, idx: int) -> str:
    raw = f"{city}-{area}-{idx}"
    return "PROP-" + hashlib.md5(raw.encode()).hexdigest()[:8].upper()


def generate_dataset() -> pd.DataFrame:
    """Build the full property dataset from scratch."""
    rows = []

    for city, cc in CITY_CONFIG.items():
        areas = cfg.CITY_AREAS[city]
        n = cc["n_properties"]
        ptypes = cfg.PROPERTY_TYPES

        for i in range(n):
            area  = random.choice(areas)
            ptype = random.choices(
                ptypes,
                weights=[0.52, 0.14, 0.14, 0.12, 0.08],
                k=1
            )[0]

            sqft_base = abs(np.random.normal(cc["sqft_mean"], cc["sqft_std"]))
            sqft = max(300, round(sqft_base * PTYPE_SQFT_MULT[ptype], 0))

            base_psf  = _get_base_psf(city, ptype, area)
            price_psf = base_psf * PTYPE_PRICE_MULT[ptype]

            # Amenity multipliers
            amenities = {k: (1 if random.random() < p else 0)
                         for k, p in AMENITY_PROB.items()}
            am_mult = 1.0
            am_mult += amenities["has_gym"]      * 0.04
            am_mult += amenities["has_pool"]     * 0.08
            am_mult += amenities["is_furnished"] * 0.06
            am_mult += amenities["has_parking"]  * 0.03
            am_mult += amenities["has_lift"]     * 0.02
            am_mult += amenities["has_security"] * 0.02

            age = max(0, int(np.random.normal(cc["age_mean"], cc["age_std"])))
            age_discount = min(0.25, age * 0.004)
            am_mult -= age_discount

            price = round(price_psf * am_mult * sqft, -3)

            # Rent
            if ptype not in ("Plot",):
                yield_pct = max(0.02, np.random.normal(
                    cc["rent_yield_mean"], cc["rent_yield_std"]
                ))
                rent_monthly = round(price * yield_pct / 12, -2)
            else:
                rent_monthly = 0.0
                yield_pct    = 0.0

            bedrooms = (
                random.choice([1, 2, 3, 4]) if ptype in ("Apartment", "Villa", "Independent House")
                else 0
            )
            bathrooms = min(bedrooms + 1, 5) if bedrooms > 0 else 0

            total_floors = random.randint(2, 20) if ptype == "Apartment" else random.randint(1, 3)
            floor = random.randint(0, total_floors) if ptype == "Apartment" else 0

            # Composite investment score
            roi_score = round(yield_pct * 100, 2)
            invest_score = _compute_invest_score(
                roi_score, age, amenities, price, sqft, ptype
            )

            rows.append({
                "id":            _make_property_id(city, area, i),
                "city":          city,
                "area":          area,
                "property_type": ptype,
                "sqft":          int(sqft),
                "bedrooms":      bedrooms,
                "bathrooms":     bathrooms,
                "floor":         floor,
                "total_floors":  total_floors,
                "age_years":     age,
                "facing":        random.choice(FACINGS),
                "price":         price,
                "price_per_sqft":round(price / sqft, 2) if sqft > 0 else 0,
                "rent_monthly":  rent_monthly,
                "rental_yield_pct": round(yield_pct * 100, 3),
                "has_parking":   amenities["has_parking"],
                "has_gym":       amenities["has_gym"],
                "has_pool":      amenities["has_pool"],
                "is_furnished":  amenities["is_furnished"],
                "has_lift":      amenities["has_lift"],
                "has_security":  amenities["has_security"],
                "roi_score":     roi_score,
                "invest_score":  invest_score,
                "status":        random.choices(
                    ["Available", "Sold", "Rented"],
                    weights=[0.70, 0.18, 0.12], k=1
                )[0],
                "builder":       _random_builder(city),
                "possession":    random.choice(
                    ["Ready to Move", "Under Construction", "3–6 Months", "6–12 Months"]
                ),
            })

    df = pd.DataFrame(rows)
    log.info(f"Generated {len(df)} properties | cities: {df['city'].value_counts().to_dict()}")
    return df


def _compute_invest_score(
    roi: float, age: int, amenities: dict, price: float,
    sqft: float, ptype: str
) -> float:
    score = 0.0
    # Yield component (0–35 pts)
    score += min(roi / 8.0, 1.0) * 35
    # Age component (0–20 pts) — newer = better
    score += max(0, (1 - age / 30)) * 20
    # Amenity component (0–20 pts)
    n_amenities = sum(amenities.values())
    score += (n_amenities / len(amenities)) * 20
    # Price efficiency (0–15 pts) — mid-range is best
    if ptype == "Apartment":
        if 5_00_000 <= price <= 1_50_00_000:
            score += 15
        elif price < 5_00_000:
            score += 5
        else:
            score += 8
    else:
        score += 10
    # Size bonus (0–10 pts)
    if 800 <= sqft <= 2500:
        score += 10
    else:
        score += 5
    return round(min(score, 100) / 100, 4)  # normalise 0–1


BUILDERS = {
    "Hyderabad": [
        "Prestige Group", "Aparna Constructions", "My Home Group",
        "Aliens Developers", "Rajapushpa Properties", "Ramky Estates",
        "Incor Group", "Lodha Developers", "NSL Constructions", "Vasavi Group",
    ],
    "Bangalore": [
        "Prestige Group", "Sobha Developers", "Brigade Group", "Puravankara",
        "Godrej Properties", "Shriram Properties", "Mantri Developers",
        "RMZ Corp", "Embassy Group", "Salarpuria Sattva",
    ],
    "Tirupati": [
        "Sri Sai Constructions", "Tirupati Developers", "SVR Builders",
        "Laxmi Constructions", "Sridevi Projects", "AP Housing Board",
    ],
}


def _random_builder(city: str) -> str:
    return random.choice(BUILDERS.get(city, ["Local Builder"]))


# ── Public API ────────────────────────────────────────────────────────────────

def get_properties(force_refresh: bool = False) -> pd.DataFrame:
    """Return the property dataset, using cache if available."""
    if not force_refresh and CACHE_FILE.exists():
        try:
            df = pd.read_json(CACHE_FILE)
            if len(df) > 0:
                return df
        except Exception:
            pass

    df = generate_dataset()
    df.to_json(CACHE_FILE, orient="records", indent=2)
    return df


def filter_properties(
    df: pd.DataFrame,
    city: Optional[str] = None,
    property_type: Optional[str] = None,
    min_price: float = 0,
    max_price: float = 1e12,
    min_sqft: float = 0,
    max_sqft: float = 1e6,
    bedrooms: Optional[int] = None,
    area: Optional[str] = None,
    status: str = "Available",
    min_roi: float = 0.0,
) -> pd.DataFrame:
    mask = pd.Series([True] * len(df), index=df.index)
    if city:
        mask &= df["city"] == city
    if property_type:
        mask &= df["property_type"] == property_type
    if status:
        mask &= df["status"] == status
    mask &= df["price"].between(min_price, max_price)
    mask &= df["sqft"].between(min_sqft, max_sqft)
    if bedrooms is not None:
        mask &= df["bedrooms"] == bedrooms
    if area:
        mask &= df["area"] == area
    if min_roi > 0:
        mask &= df["rental_yield_pct"] >= min_roi
    return df[mask].copy()


def get_market_summary(df: pd.DataFrame) -> dict:
    """City-level market summary statistics."""
    summary = {}
    for city in cfg.SUPPORTED_CITIES:
        cdf = df[df["city"] == city]
        avail = cdf[cdf["status"] == "Available"]
        summary[city] = {
            "total":              len(cdf),
            "available":          len(avail),
            "avg_price":          cdf["price"].mean() if len(cdf) else 0,
            "median_price":       cdf["price"].median() if len(cdf) else 0,
            "avg_psf":            cdf["price_per_sqft"].mean() if len(cdf) else 0,
            "avg_yield":          cdf["rental_yield_pct"].mean() if len(cdf) else 0,
            "avg_invest_score":   cdf["invest_score"].mean() if len(cdf) else 0,
        }
    return summary


def get_area_stats(df: pd.DataFrame, city: str) -> pd.DataFrame:
    cdf = df[df["city"] == city].copy()
    return (
        cdf.groupby("area").agg(
            avg_price=("price", "mean"),
            median_price=("price", "median"),
            avg_psf=("price_per_sqft", "mean"),
            avg_yield=("rental_yield_pct", "mean"),
            avg_invest_score=("invest_score", "mean"),
            count=("id", "count"),
        )
        .reset_index()
        .sort_values("avg_invest_score", ascending=False)
    )
