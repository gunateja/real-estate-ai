from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from app.models.property import PropertyType, PropertyStatus, City

class PropertyCreate(BaseModel):
    title: str = Field(min_length=5, max_length=500)
    description: Optional[str] = None
    city: City; area: str; address: str
    pincode: str = Field(pattern=r"^\d{6}$")
    property_type: PropertyType
    price: float = Field(gt=0)
    expected_rent: Optional[float] = None
    sqft: float = Field(gt=0)
    bedrooms: Optional[int] = None; bathrooms: Optional[int] = None
    floor: Optional[int] = None; total_floors: Optional[int] = None
    age_years: Optional[int] = None; facing: Optional[str] = None
    has_parking: bool = False; has_gym: bool = False
    has_pool: bool = False; is_furnished: bool = False

class PropertyUpdate(BaseModel):
    title: Optional[str] = None; price: Optional[float] = None
    expected_rent: Optional[float] = None; status: Optional[PropertyStatus] = None
    has_parking: Optional[bool] = None; has_gym: Optional[bool] = None
    has_pool: Optional[bool] = None; is_furnished: Optional[bool] = None
    is_active: Optional[bool] = None

class PropertyResponse(BaseModel):
    id: str; title: str; description: Optional[str]
    city: City; area: str; address: str; pincode: str
    latitude: Optional[float] = None; longitude: Optional[float] = None
    property_type: PropertyType; status: PropertyStatus
    price: float; price_per_sqft: Optional[float]
    expected_rent: Optional[float]; sqft: float
    bedrooms: Optional[int]; bathrooms: Optional[int]
    floor: Optional[int]; total_floors: Optional[int]
    age_years: Optional[int]; facing: Optional[str]
    has_parking: bool; has_gym: bool; has_pool: bool; is_furnished: bool
    roi_score: Optional[float]; is_active: bool
    created_at: datetime; updated_at: datetime
    model_config = {"from_attributes": True}

class PropertyListResponse(BaseModel):
    items: List[PropertyResponse]; total: int
    page: int; page_size: int; total_pages: int

class PropertyFilter(BaseModel):
    city: Optional[City] = None; property_type: Optional[PropertyType] = None
    status: Optional[PropertyStatus] = None
    min_price: Optional[float] = None; max_price: Optional[float] = None
    min_sqft: Optional[float] = None; max_sqft: Optional[float] = None
    bedrooms: Optional[int] = None; area: Optional[str] = None
    pincode: Optional[str] = None
