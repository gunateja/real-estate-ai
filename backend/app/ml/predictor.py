import sys
import numpy as np
from app.schemas.ai import FairPriceRequest, FairPriceResponse

CITY_PSF = {
    "Hyderabad": {"Apartment":7500,"Villa":10000,"Plot":4500,"Commercial":8500,"Independent House":7000},
    "Bangalore": {"Apartment":9000,"Villa":13000,"Plot":5500,"Commercial":10000,"Independent House":8500},
    "Tirupati":  {"Apartment":4500,"Villa":6000, "Plot":2800,"Commercial":5000,"Independent House":4200},
}

class LocalPredictor:
    """Arithmetic fallback — no sklearn import needed."""

    def predict_price(self, req: FairPriceRequest) -> FairPriceResponse:
        psf  = CITY_PSF.get(req.city, CITY_PSF["Hyderabad"]).get(req.property_type, 7000)
        mult = 1.0
        mult += getattr(req,"has_pool",   False)*0.08
        mult += getattr(req,"has_gym",    False)*0.04
        mult += getattr(req,"is_furnished",False)*0.06
        mult += getattr(req,"has_parking",False)*0.03
        mult -= min((getattr(req,"age_years",5) or 5)*0.004, 0.20)
        predicted = max(psf * mult * req.sqft, 200_000)

        # Try XGBoost if model file exists
        try:
            import joblib
            from pathlib import Path
            mp = Path("/app/ml_models/price_model.joblib")
            if mp.exists():
                from features.engineering import build_features, FEATURE_COLS
                import pandas as pd
                row = pd.DataFrame([{
                    "city": req.city, "area": getattr(req,"area",""),
                    "property_type": req.property_type, "sqft": req.sqft,
                    "bedrooms": getattr(req,"bedrooms",2) or 2,
                    "bathrooms": getattr(req,"bathrooms",2) or 2,
                    "floor": getattr(req,"floor",1) or 1,
                    "total_floors": getattr(req,"total_floors",5) or 5,
                    "age_years": getattr(req,"age_years",5) or 5,
                    "is_furnished": int(getattr(req,"is_furnished",False)),
                    "has_parking":  int(getattr(req,"has_parking",False)),
                    "has_gym":      int(getattr(req,"has_gym",False)),
                    "has_pool":     int(getattr(req,"has_pool",False)),
                    "has_lift": 1, "has_security": 1,
                    "price_per_sqft": None, "transaction_type": "sale",
                }])
                model = joblib.load(mp)
                X = build_features(row, {}).values
                predicted = float(np.expm1(model.predict(X)[0]))
        except Exception:
            pass

        margin = predicted * 0.12
        return FairPriceResponse(
            predicted_price=round(predicted, 2),
            min_price=round(predicted - margin, 2),
            max_price=round(predicted + margin, 2),
            price_per_sqft=round(predicted / req.sqft, 2) if req.sqft > 0 else 0,
            confidence_score=0.72,
            city=req.city,
            area=getattr(req, "area", ""),
            model_version="local-v2",
        )
