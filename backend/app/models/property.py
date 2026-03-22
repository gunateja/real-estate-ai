import uuid, enum
from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, Boolean, DateTime, Enum as SAEnum, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base

class PropertyType(str, enum.Enum):
    APARTMENT         = "apartment"
    VILLA             = "villa"
    PLOT              = "plot"
    COMMERCIAL        = "commercial"
    INDEPENDENT_HOUSE = "independent_house"

class PropertyStatus(str, enum.Enum):
    AVAILABLE          = "available"
    SOLD               = "sold"
    RENTED             = "rented"
    UNDER_CONSTRUCTION = "under_construction"

class City(str, enum.Enum):
    HYDERABAD = "Hyderabad"
    BANGALORE = "Bangalore"
    TIRUPATI  = "Tirupati"

class Property(Base):
    __tablename__ = "properties"
    id:            Mapped[str]               = mapped_column(String(36),  primary_key=True, default=lambda: str(uuid.uuid4()))
    title:         Mapped[str]               = mapped_column(String(500), nullable=False)
    description:   Mapped[str|None]          = mapped_column(Text,        nullable=True)
    city:          Mapped[City]              = mapped_column(SAEnum(City), nullable=False, index=True)
    area:          Mapped[str]               = mapped_column(String(255), nullable=False, index=True)
    address:       Mapped[str]               = mapped_column(String(1000),nullable=False)
    pincode:       Mapped[str]               = mapped_column(String(10),  nullable=False)
    property_type: Mapped[PropertyType]      = mapped_column(SAEnum(PropertyType), nullable=False, index=True)
    status:        Mapped[PropertyStatus]    = mapped_column(SAEnum(PropertyStatus), default=PropertyStatus.AVAILABLE, nullable=False)
    price:         Mapped[float]             = mapped_column(Float, nullable=False)
    price_per_sqft:Mapped[float|None]        = mapped_column(Float, nullable=True)
    expected_rent: Mapped[float|None]        = mapped_column(Float, nullable=True)
    sqft:          Mapped[float]             = mapped_column(Float, nullable=False)
    bedrooms:      Mapped[int|None]          = mapped_column(Integer, nullable=True)
    bathrooms:     Mapped[int|None]          = mapped_column(Integer, nullable=True)
    floor:         Mapped[int|None]          = mapped_column(Integer, nullable=True)
    total_floors:  Mapped[int|None]          = mapped_column(Integer, nullable=True)
    age_years:     Mapped[int|None]          = mapped_column(Integer, nullable=True)
    facing:        Mapped[str|None]          = mapped_column(String(50), nullable=True)
    has_parking:   Mapped[bool]              = mapped_column(Boolean, default=False)
    has_gym:       Mapped[bool]              = mapped_column(Boolean, default=False)
    has_pool:      Mapped[bool]              = mapped_column(Boolean, default=False)
    is_furnished:  Mapped[bool]              = mapped_column(Boolean, default=False)
    roi_score:     Mapped[float|None]        = mapped_column(Float, nullable=True)
    is_active:     Mapped[bool]              = mapped_column(Boolean, default=True, index=True)
    owner_id:      Mapped[str|None]          = mapped_column(String(36), nullable=True)
    created_at:    Mapped[datetime]          = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
    updated_at:    Mapped[datetime]          = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    __table_args__ = (Index("ix_prop_city_type", "city", "property_type"),)
