"""
portfolio/manager.py
====================
Manages the user's watchlist and shortlisted properties.
Uses local JSON storage — same pattern as the trader's portfolio manager.
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import config.settings as cfg
from utils.logger import get_logger
from utils.helpers import now_ist

log = get_logger(__name__)

WATCHLIST_FILE  = cfg.DATA_DIR / "watchlist.json"
SHORTLIST_FILE  = cfg.DATA_DIR / "shortlist.json"
COMPARE_FILE    = cfg.DATA_DIR / "compare.json"


def _load(path: Path) -> list:
    if path.exists():
        try:
            return json.loads(path.read_text())
        except Exception:
            pass
    return []


def _save(path: Path, data: list):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str))


# ── Watchlist ─────────────────────────────────────────────────────────────────

def get_watchlist() -> list:
    return _load(WATCHLIST_FILE)


def add_to_watchlist(prop: dict) -> bool:
    wl = get_watchlist()
    if any(p["id"] == prop["id"] for p in wl):
        return False
    prop["added_at"] = now_ist().isoformat()
    wl.append(prop)
    _save(WATCHLIST_FILE, wl)
    log.info(f"Added to watchlist: {prop['id']} | {prop.get('area')} {prop.get('city')}")
    return True


def remove_from_watchlist(prop_id: str) -> bool:
    wl = get_watchlist()
    new_wl = [p for p in wl if p["id"] != prop_id]
    if len(new_wl) == len(wl):
        return False
    _save(WATCHLIST_FILE, new_wl)
    return True


def is_in_watchlist(prop_id: str) -> bool:
    return any(p["id"] == prop_id for p in get_watchlist())


# ── Shortlist (strong buys) ───────────────────────────────────────────────────

def get_shortlist() -> list:
    return _load(SHORTLIST_FILE)


def add_to_shortlist(prop: dict) -> bool:
    sl = get_shortlist()
    if any(p["id"] == prop["id"] for p in sl):
        return False
    prop["shortlisted_at"] = now_ist().isoformat()
    sl.append(prop)
    _save(SHORTLIST_FILE, sl)
    log.info(f"Shortlisted: {prop['id']}")
    return True


def remove_from_shortlist(prop_id: str) -> bool:
    sl = get_shortlist()
    new_sl = [p for p in sl if p["id"] != prop_id]
    if len(new_sl) == len(sl):
        return False
    _save(SHORTLIST_FILE, new_sl)
    return True


def is_in_shortlist(prop_id: str) -> bool:
    return any(p["id"] == prop_id for p in get_shortlist())


# ── Compare list ──────────────────────────────────────────────────────────────

def get_compare_list() -> list:
    return _load(COMPARE_FILE)


def add_to_compare(prop: dict) -> tuple[bool, str]:
    cl = get_compare_list()
    if len(cl) >= 4:
        return False, "Max 4 properties for comparison"
    if any(p["id"] == prop["id"] for p in cl):
        return False, "Already in compare list"
    cl.append(prop)
    _save(COMPARE_FILE, cl)
    return True, "Added"


def remove_from_compare(prop_id: str):
    cl = [p for p in get_compare_list() if p["id"] != prop_id]
    _save(COMPARE_FILE, cl)


def clear_compare():
    _save(COMPARE_FILE, [])


# ── Summary ───────────────────────────────────────────────────────────────────

def get_portfolio_summary() -> dict:
    wl = get_watchlist()
    sl = get_shortlist()
    total_watchlist_value = sum(p.get("price", 0) for p in wl)
    total_shortlist_value = sum(p.get("price", 0) for p in sl)
    avg_yield_wl = (sum(p.get("rental_yield_pct", 0) for p in wl) / max(len(wl), 1))
    avg_yield_sl = (sum(p.get("rental_yield_pct", 0) for p in sl) / max(len(sl), 1))
    return {
        "watchlist_count":      len(wl),
        "shortlist_count":      len(sl),
        "watchlist_value":      total_watchlist_value,
        "shortlist_value":      total_shortlist_value,
        "avg_yield_watchlist":  round(avg_yield_wl, 2),
        "avg_yield_shortlist":  round(avg_yield_sl, 2),
    }
