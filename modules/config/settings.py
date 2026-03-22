"""modules/config/settings.py — used by feature modules when running inside FastAPI."""
import os
from pathlib import Path

BASE_DIR   = Path("/app")
CACHE_DIR  = BASE_DIR / "cache"
LOG_DIR    = BASE_DIR / "logs"
DATA_DIR   = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "ml_models"

for _d in [CACHE_DIR, LOG_DIR, DATA_DIR, MODELS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

APP_TITLE   = "Real Estate AI Platform"
APP_VERSION = "2.0.0"

SUPPORTED_CITIES = ["Hyderabad", "Bangalore", "Tirupati"]

CITY_AREAS = {
    "Hyderabad": [
        "Gachibowli", "Hitech City", "Kondapur", "Madhapur", "Nanakramguda",
        "Financial District", "Kukatpally", "Miyapur", "Manikonda", "Puppalaguda",
        "Banjara Hills", "Jubilee Hills", "Film Nagar", "Ameerpet", "Begumpet",
        "Secunderabad", "Uppal", "LB Nagar", "Dilsukhnagar", "Mehdipatnam",
        "Tolichowki", "Attapur", "Shamshabad", "Kompally", "Bachupally",
        "Chandanagar", "Nizampet", "Serilingampally", "Kokapet", "Tellapur",
    ],
    "Bangalore": [
        "Whitefield", "Electronic City", "Koramangala", "Indiranagar", "HSR Layout",
        "Bellandur", "Sarjapur Road", "Marathahalli", "Hebbal", "Yelahanka",
        "JP Nagar", "Jayanagar", "BTM Layout", "Bannerghatta Road", "Kanakapura Road",
        "Rajajinagar", "Malleshwaram", "RT Nagar", "Hennur", "Thanisandra",
        "Devanahalli", "Banashankari", "Vijayanagar", "Nagarbhavi", "Kengeri",
    ],
    "Tirupati": [
        "Renigunta", "Tiruchanur", "Tirupati Urban", "Chandragiri", "Srikalahasti",
        "Alipiri", "SVU Colony", "Bhavani Nagar", "Balajinagar", "Korlagunta",
        "Lakshmipuram", "Gandhi Road", "Old Town", "Karakambadi",
    ],
}

PROPERTY_TYPES = ["Apartment", "Villa", "Independent House", "Plot", "Commercial"]

CITY_BASE_PSF = {
    "Hyderabad": {
        "Apartment": {"Gachibowli": 9200, "Hitech City": 10500, "Kondapur": 8800,
                      "Madhapur": 9800, "Financial District": 11000, "Nanakramguda": 10200,
                      "Banjara Hills": 13000, "Jubilee Hills": 14500, "Kukatpally": 6500,
                      "Kokapet": 9500, "Tellapur": 8200, "default": 7500},
        "Villa":             {"Banjara Hills": 18000, "default": 10000},
        "Independent House": {"default": 7000},
        "Plot":              {"default": 4500},
        "Commercial":        {"Hitech City": 12000, "default": 8500},
    },
    "Bangalore": {
        "Apartment": {"Whitefield": 9500, "Koramangala": 13000, "Indiranagar": 14000,
                      "Electronic City": 7500, "HSR Layout": 11500, "default": 9000},
        "Villa":             {"Koramangala": 18000, "default": 13000},
        "Independent House": {"default": 8500},
        "Plot":              {"default": 5500},
        "Commercial":        {"default": 10000},
    },
    "Tirupati": {
        "Apartment":        {"default": 4500},
        "Villa":            {"default": 6000},
        "Independent House":{"default": 4200},
        "Plot":             {"default": 2800},
        "Commercial":       {"default": 5000},
    },
}

ML_MODEL_FILE   = MODELS_DIR / "price_model.joblib"
ML_ENCODER_FILE = MODELS_DIR / "encoders.joblib"
ML_TRAIN_SAMPLES = 8000

INVESTMENT_CAPITAL = float(os.getenv("INVESTMENT_CAPITAL", "5000000"))
MIN_RENTAL_YIELD   = 3.0
TARGET_ROI_PCT     = 8.0

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_MODEL      = "gpt-4o-mini"
LLM_ENABLED    = bool(OPENAI_API_KEY)

TELEGRAM_ENABLED   = False
TELEGRAM_BOT_TOKEN = ""
TELEGRAM_CHAT_ID   = ""

CACHE_TTL_MINUTES = 15
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE  = LOG_DIR / "reai.log"

INDEX_TICKERS = {
    "NIFTY 50":     "^NSEI",
    "SENSEX":       "^BSESN",
    "NIFTY REALTY": "^CNXREALTY",
    "NIFTY BANK":   "^NSEBANK",
    "GOLD":         "GC=F",
    "USD/INR":      "INR=X",
}
