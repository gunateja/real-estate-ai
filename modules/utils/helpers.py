import hashlib
from datetime import datetime
import pytz

IST = pytz.timezone("Asia/Kolkata")

def now_ist():
    return datetime.now(IST)

def format_inr(amount: float) -> str:
    if amount >= 1_00_00_000:
        return f"₹{amount/1_00_00_000:.2f} Cr"
    if amount >= 1_00_000:
        return f"₹{amount/1_00_000:.2f} L"
    return f"₹{amount:,.0f}"

def format_pct(val: float) -> str:
    return f"{'+' if val>=0 else ''}{val:.2f}%"

def roi_color(roi: float) -> str:
    return "#00c896" if roi >= 8 else "#f5c542" if roi >= 5 else "#ff4d6a"

def risk_color(risk: str) -> str:
    return {"low":"#00c896","medium":"#f5c542","high":"#ff4d6a"}.get(risk.lower(),"#6b7280")

def cache_key(*args) -> str:
    return hashlib.md5("_".join(str(a) for a in args).encode()).hexdigest()
