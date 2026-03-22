"""
monitoring/monitor.py
======================
Live market index fetcher + Telegram alert sender.
Mirrors the trader's monitoring/monitor.py.
"""

import requests
import yfinance as yf
from typing import Optional

import config.settings as cfg
from utils.logger import get_logger
from utils.helpers import format_inr, now_ist

log = get_logger(__name__)


# ── Live market indices via yfinance ─────────────────────────────────────────

def fetch_indices() -> dict:
    """Fetch live prices for key market indices."""
    result = {}
    for name, ticker in cfg.INDEX_TICKERS.items():
        try:
            t = yf.Ticker(ticker)
            info = t.fast_info
            price   = float(info.last_price or 0)
            prev    = float(info.previous_close or price)
            chg_pct = ((price - prev) / prev * 100) if prev > 0 else 0
            result[name] = {
                "price":      round(price, 2),
                "change_pct": round(chg_pct, 2),
                "prev_close": round(prev, 2),
            }
        except Exception as e:
            log.warning(f"Index fetch failed {name}: {e}")
            result[name] = {"price": 0, "change_pct": 0, "prev_close": 0}
    return result


# ── Telegram ──────────────────────────────────────────────────────────────────

def send_telegram(text: str, token: str = "", chat_id: str = "") -> dict:
    token   = token   or cfg.TELEGRAM_BOT_TOKEN
    chat_id = chat_id or cfg.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return {"ok": False, "description": "No token/chat_id"}
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"},
            timeout=10,
        )
        return r.json()
    except Exception as e:
        return {"ok": False, "description": str(e)}


def format_property_alert(prop: dict, action: str = "SHORTLISTED") -> str:
    price = format_inr(prop.get("price", 0))
    rent  = format_inr(prop.get("rent_monthly", 0))
    return (
        f"🏠 *Property {action}*\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"📍 *Area:* {prop.get('area')} · {prop.get('city')}\n"
        f"🏗 *Type:* {prop.get('property_type')}\n"
        f"📐 *Size:* {prop.get('sqft')} sqft | {prop.get('bedrooms')}BHK\n"
        f"💰 *Price:* {price} (₹{prop.get('price_per_sqft',0):,.0f}/sqft)\n"
        f"🔑 *Rent:* {rent}/month\n"
        f"📈 *Yield:* {prop.get('rental_yield_pct',0):.2f}%\n"
        f"⭐ *Score:* {prop.get('invest_score',0):.3f}\n"
        f"🤖 *Signal:* *{prop.get('signal','?')}*\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"_Sent from Real Estate AI_"
    )


def format_market_alert(indices: dict) -> str:
    lines = ["📊 *Market Update*\n━━━━━━━━━━━━━━━━━"]
    for name, data in indices.items():
        icon = "🟢" if data["change_pct"] > 0 else "🔴" if data["change_pct"] < 0 else "🟡"
        lines.append(
            f"{icon} *{name}:* {data['price']:,.2f} "
            f"({data['change_pct']:+.2f}%)"
        )
    lines.append(f"\n_As of {now_ist().strftime('%d %b %H:%M')} IST_")
    return "\n".join(lines)
