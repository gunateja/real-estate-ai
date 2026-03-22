"""
scanner/property_scanner.py
============================
Market scan engine — mirrors the trader's scanner/market_scanner.py.
Runs the full pipeline: load → filter → score → rank → return top picks.
"""

import pandas as pd
from typing import Optional

import config.settings as cfg
from data.property_data import get_properties, filter_properties
from decision.engine import analyze_all
from models.price_model import get_price_model
from utils.logger import get_logger

log = get_logger(__name__)


def run_full_scan(
    city: Optional[str] = None,
    property_type: Optional[str] = None,
    max_budget: float = 1e12,
    min_sqft: float = 0,
    max_sqft: float = 1e6,
    bedrooms: Optional[int] = None,
    area: Optional[str] = None,
    min_yield: float = 0.0,
    top_n: int = 50,
    force_refresh: bool = False,
) -> dict:
    """
    Full property scan.
    Returns:
      {
        top_picks: list[dict],
        all_results: list[dict],
        total_scanned: int,
        buy_count: int,
        watch_count: int,
      }
    """
    log.info(f"Starting scan | city={city} type={property_type} budget={max_budget:,.0f}")

    df = get_properties(force_refresh=force_refresh)

    filtered = filter_properties(
        df,
        city=city,
        property_type=property_type,
        max_price=max_budget,
        min_sqft=min_sqft,
        max_sqft=max_sqft,
        bedrooms=bedrooms,
        area=area,
        status="Available",
        min_roi=min_yield,
    )

    log.info(f"Filtered: {len(filtered)} properties to analyse")

    if filtered.empty:
        return {"top_picks": [], "all_results": [], "total_scanned": 0,
                "buy_count": 0, "watch_count": 0}

    model = get_price_model()
    results = analyze_all(filtered, model=model if model._trained else None)

    buy_count   = sum(1 for r in results if r["signal"] == "BUY")
    watch_count = sum(1 for r in results if r["signal"] == "WATCH")

    # Rank: BUY first, then by composite score
    results.sort(key=lambda x: (
        {"BUY": 0, "WATCH": 1, "PASS": 2}.get(x["signal"], 3),
        -x["composite_score"],
    ))

    return {
        "top_picks":     results[:top_n],
        "all_results":   results,
        "total_scanned": len(results),
        "buy_count":     buy_count,
        "watch_count":   watch_count,
    }


def get_top_areas(city: str, top_n: int = 10) -> pd.DataFrame:
    """Return top investment areas in a city ranked by avg invest score."""
    from data.property_data import get_area_stats
    df = get_properties()
    return get_area_stats(df, city).head(top_n)
