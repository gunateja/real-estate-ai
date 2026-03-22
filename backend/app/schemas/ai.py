from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.property import PropertyType, City
from app.schemas.property import PropertyResponse

class FairPriceRequest(BaseModel):
    city: City; area: str = ""
    sqft: float = Field(gt=0)
    property_type: PropertyType
    bedrooms: Optional[int] = None; age_years: Optional[int] = None
    floor: Optional[int] = None
    has_parking: bool = False; has_gym: bool = False
    has_pool: bool = False; is_furnished: bool = False

class FairPriceResponse(BaseModel):
    predicted_price: float; min_price: float; max_price: float
    price_per_sqft: float; confidence_score: float
    city: City; area: str; model_version: str

class RecommendationRequest(BaseModel):
    budget: float = Field(gt=0); city: City
    property_type: Optional[PropertyType] = None
    expected_rent: Optional[float] = None
    min_sqft: Optional[float] = None
    bedrooms: Optional[int] = None
    limit: int = Field(default=10, ge=1, le=50)

class PropertyRecommendation(BaseModel):
    property: PropertyResponse; roi_score: float
    estimated_annual_return_pct: float; match_score: float
    recommendation_reason: str

class RecommendationResponse(BaseModel):
    recommendations: List[PropertyRecommendation]
    total_found: int; budget: float; city: City

class EMIRequest(BaseModel):
    loan_amount: float = Field(gt=0)
    interest_rate: float = Field(gt=0, le=50)
    tenure: int = Field(gt=0, le=360)

class EMIResponse(BaseModel):
    emi: float; total_payment: float; total_interest: float
    loan_amount: float; interest_rate: float; tenure_months: int
    amortization_summary: dict

class AreaStats(BaseModel):
    area: str; city: City; avg_price: float
    avg_price_per_sqft: float; avg_rental_yield_pct: float
    total_listings: int; available_listings: int

class DashboardResponse(BaseModel):
    city_summary: List[dict]; area_stats: List[AreaStats]
    total_properties: int; total_available: int; avg_roi_score: float
