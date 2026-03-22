import sys
import structlog, httpx
from typing import Optional
from app.core.config import settings
from app.schemas.ai import FairPriceRequest, FairPriceResponse

log = structlog.get_logger()

class MLService:
    def __init__(self):
        self._local = None

    def _get_local(self):
        if self._local is None:
            from app.ml.predictor import LocalPredictor
            self._local = LocalPredictor()
        return self._local

    async def predict_price(self, req: FairPriceRequest) -> FairPriceResponse:
        # Try remote ML service first if configured
        if settings.ML_SERVICE_URL:
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    r = await client.post(f"{settings.ML_SERVICE_URL}/predict/price",
                                          json=req.model_dump())
                    if r.status_code == 200:
                        return FairPriceResponse(**r.json())
            except Exception as e:
                log.warning("ml_remote_failed", error=str(e))
        # Local XGBoost predictor
        return self._get_local().predict_price(req)

    async def get_market_trends(self, city: str, limit: int = 20) -> list:
        if settings.ML_SERVICE_URL:
            try:
                async with httpx.AsyncClient(timeout=8.0) as client:
                    r = await client.get(f"{settings.ML_SERVICE_URL}/market/trends",
                                         params={"city": city, "limit": limit})
                    if r.status_code == 200:
                        return r.json()
            except Exception as e:
                log.warning("market_trends_remote_failed", error=str(e))
        return []
