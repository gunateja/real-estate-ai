"""
features/engineering.py
========================
Feature engineering for the price prediction and investment scoring models.
Mirrors the trader's features/engineering.py pattern.
"""

import numpy as np
import pandas as pd

import config.settings as cfg

CITY_ENC  = {c: i for i, c in enumerate(cfg.SUPPORTED_CITIES)}
PTYPE_ENC = {p: i for i, p in enumerate(cfg.PROPERTY_TYPES)}

FEATURE_COLS = [
    "sqft", "sqft_log", "bedrooms", "bathrooms", "floor", "floor_ratio",
    "age_years", "age_bucket", "city_enc", "ptype_enc",
    "has_parking", "has_gym", "has_pool", "is_furnished",
    "has_lift", "has_security",
    "amenity_count", "beds_per_sqft",
    "city_avg_psf", "city_ptype_avg_psf",
]


def build_features(df: pd.DataFrame, city_psf_map: dict = None) -> pd.DataFrame:
    """
    Transform a property DataFrame into ML feature matrix.
    city_psf_map: precomputed dict {(city, ptype): avg_psf} — fitted on training data.
    """
    X = pd.DataFrame(index=df.index)

    X["sqft"]         = df["sqft"].clip(200, 50_000)
    X["sqft_log"]     = np.log1p(X["sqft"])
    X["bedrooms"]     = df["bedrooms"].fillna(2).clip(0, 10)
    X["bathrooms"]    = df["bathrooms"].fillna(1).clip(0, 10)
    X["floor"]        = df["floor"].fillna(1).clip(0, 100)
    X["total_floors"] = df.get("total_floors", pd.Series(5, index=df.index)).fillna(5).clip(1, 100)
    X["floor_ratio"]  = (X["floor"] / X["total_floors"].replace(0, 1)).clip(0, 1)
    X["age_years"]    = df["age_years"].fillna(5).clip(0, 80)
    X["age_bucket"]   = pd.cut(X["age_years"], bins=[-1, 3, 7, 15, 30, 80],
                               labels=[0, 1, 2, 3, 4]).astype(float)
    X["city_enc"]     = df["city"].map(CITY_ENC).fillna(0)
    X["ptype_enc"]    = df["property_type"].map(PTYPE_ENC).fillna(0)

    for col in ["has_parking", "has_gym", "has_pool", "is_furnished",
                "has_lift", "has_security"]:
        X[col] = df.get(col, pd.Series(0, index=df.index)).fillna(0).astype(int)

    X["amenity_count"] = (X["has_parking"] + X["has_gym"] + X["has_pool"]
                          + X["is_furnished"] + X["has_lift"] + X["has_security"])
    X["beds_per_sqft"] = (X["bedrooms"] / X["sqft"].replace(0, 1)).clip(0, 0.01)

    # Target-encode city avg PSF
    global_avg = 8000.0
    if city_psf_map:
        def _city_avg(row):
            return city_psf_map.get(row["city"], global_avg)
        def _city_ptype_avg(row):
            return city_psf_map.get((row["city"], row["property_type"]), global_avg)
        X["city_avg_psf"]       = df.apply(_city_avg, axis=1)
        X["city_ptype_avg_psf"] = df.apply(_city_ptype_avg, axis=1)
    else:
        X["city_avg_psf"]       = global_avg
        X["city_ptype_avg_psf"] = global_avg

    return X[FEATURE_COLS].astype(np.float32)


def compute_roi_score(price: float, rent_monthly: float, age: int,
                      amenities: dict) -> float:
    """Composite investment attractiveness score 0–1."""
    if price <= 0:
        return 0.0
    yield_pct = (rent_monthly * 12 / price * 100) if rent_monthly > 0 else 0

    score = 0.0
    score += min(yield_pct / 8.0, 1.0) * 35
    score += max(0, 1 - age / 30) * 20
    n_am = sum(amenities.values())
    score += (n_am / max(len(amenities), 1)) * 20
    if 500_000 <= price <= 15_000_000:
        score += 15
    elif price < 500_000:
        score += 5
    else:
        score += 8
    score += 10
    return round(min(score, 100) / 100, 4)


def compute_emi(loan_amount: float, annual_rate: float, months: int) -> dict:
    """Standard reducing-balance EMI calculation."""
    r = annual_rate / 100 / 12
    if r == 0:
        emi = loan_amount / months
    else:
        emi = loan_amount * r * (1 + r) ** months / ((1 + r) ** months - 1)
    total    = emi * months
    interest = total - loan_amount
    return {
        "emi":            round(emi, 2),
        "total_payment":  round(total, 2),
        "total_interest": round(interest, 2),
        "interest_pct":   round(interest / loan_amount * 100, 2),
    }
