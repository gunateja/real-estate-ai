"""
models/price_model.py
======================
XGBoost price prediction model.
Trains on the synthetic dataset; saves/loads via joblib.
Mirrors the trader's models/base_model.py pattern.
"""

import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional, Tuple
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, mean_squared_error
import xgboost as xgb

import config.settings as cfg
from features.engineering import build_features, FEATURE_COLS
from utils.logger import get_logger

log = get_logger(__name__)


class PriceModel:
    """XGBoost price prediction model — log(price) target."""

    def __init__(self):
        self._model: Optional[xgb.XGBRegressor] = None
        self._city_psf_map: dict = {}
        self._metrics: dict = {}
        self._trained = False

    # ── Training ──────────────────────────────────────────────────────────────

    def train(self, df: pd.DataFrame) -> dict:
        log.info(f"Training price model on {len(df):,} rows...")

        # Build city PSF lookup for target encoding
        self._city_psf_map = {}
        for city in df["city"].unique():
            cdf = df[df["city"] == city]
            self._city_psf_map[city] = float(cdf["price_per_sqft"].mean())
            for ptype in cdf["property_type"].unique():
                cpdf = cdf[cdf["property_type"] == ptype]
                self._city_psf_map[(city, ptype)] = float(cpdf["price_per_sqft"].mean())

        # Filter valid rows
        df_sale = df[df["price"] > 0].copy()

        X = build_features(df_sale, self._city_psf_map)
        y = np.log1p(df_sale["price"].values)

        X_tr, X_te, y_tr, y_te = train_test_split(
            X.values, y, test_size=0.15, random_state=42
        )

        self._model = xgb.XGBRegressor(
            n_estimators=500,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=-1,
            tree_method="hist",
            verbosity=0,
        )
        self._model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)

        y_pred_log = self._model.predict(X_te)
        y_pred = np.expm1(y_pred_log)
        y_true = np.expm1(y_te)

        self._metrics = {
            "mae":           round(float(mean_absolute_error(y_true, y_pred)), 2),
            "rmse":          round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
            "r2":            round(float(r2_score(y_true, y_pred)), 4),
            "mape":          round(float(np.mean(np.abs((y_true - y_pred) / np.clip(y_true, 1, None))) * 100), 2),
            "training_rows": len(X_tr),
        }
        self._trained = True
        log.info(f"Model trained | MAE: ₹{self._metrics['mae']:,.0f} | R²: {self._metrics['r2']:.4f} | MAPE: {self._metrics['mape']:.1f}%")
        return self._metrics

    # ── Inference ─────────────────────────────────────────────────────────────

    def predict(self, row: dict) -> dict:
        """
        Predict price for a single property dict.
        Returns: {predicted_price, min_price, max_price, price_per_sqft, confidence}
        """
        df_row = pd.DataFrame([row])
        X = build_features(df_row, self._city_psf_map)

        if self._model is not None:
            log_price = float(self._model.predict(X.values)[0])
            predicted = float(np.expm1(log_price))
            confidence = min(0.88, 0.70 + self._metrics.get("r2", 0) * 0.2)
        else:
            predicted = self._heuristic(row)
            confidence = 0.55

        predicted = max(predicted, 100_000)
        margin = predicted * 0.11
        sqft = max(row.get("sqft", 1000), 1)

        return {
            "predicted_price": round(predicted, -3),
            "min_price":       round(predicted - margin, -3),
            "max_price":       round(predicted + margin, -3),
            "price_per_sqft":  round(predicted / sqft, 2),
            "confidence":      round(confidence, 3),
        }

    def _heuristic(self, row: dict) -> float:
        city  = row.get("city", "Hyderabad")
        ptype = row.get("property_type", "Apartment")
        area  = row.get("area", "default")
        sqft  = row.get("sqft", 1200)
        city_cfg = cfg.CITY_BASE_PSF.get(city, {})
        ptype_cfg = city_cfg.get(ptype, {})
        psf = ptype_cfg.get(area, ptype_cfg.get("default", 7000))
        mult = 1.0
        mult += row.get("has_pool", 0) * 0.08
        mult += row.get("has_gym", 0) * 0.04
        mult += row.get("is_furnished", 0) * 0.06
        mult += row.get("has_parking", 0) * 0.03
        mult -= min(row.get("age_years", 5) * 0.004, 0.20)
        return psf * mult * sqft

    # ── Persistence ───────────────────────────────────────────────────────────

    def save(self):
        joblib.dump({
            "model": self._model,
            "city_psf_map": self._city_psf_map,
            "metrics": self._metrics,
        }, cfg.ML_MODEL_FILE)
        log.info(f"Model saved → {cfg.ML_MODEL_FILE}")

    def load(self) -> bool:
        if cfg.ML_MODEL_FILE.exists():
            try:
                data = joblib.load(cfg.ML_MODEL_FILE)
                self._model       = data["model"]
                self._city_psf_map= data["city_psf_map"]
                self._metrics     = data["metrics"]
                self._trained     = True
                log.info(f"Model loaded ← {cfg.ML_MODEL_FILE} | R²={self._metrics.get('r2','?')}")
                return True
            except Exception as e:
                log.error(f"Model load failed: {e}")
        return False


# ── Singleton ─────────────────────────────────────────────────────────────────
_model_instance: Optional[PriceModel] = None


def get_price_model() -> PriceModel:
    global _model_instance
    if _model_instance is None:
        _model_instance = PriceModel()
        if not _model_instance.load():
            log.info("No saved model — will train on first use")
    return _model_instance


def train_and_save(df: pd.DataFrame) -> dict:
    """Train price model on df and save. Returns metrics."""
    m = get_price_model()
    metrics = m.train(df)
    m.save()
    return metrics
