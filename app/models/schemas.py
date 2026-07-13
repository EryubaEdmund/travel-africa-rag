from typing import List, Optional
from pydantic import BaseModel, Field


class Hotel(BaseModel):
    hotel_id: Optional[str] = None
    hotel_name: str
    location: str
    county_or_region: Optional[str] = ""
    country: str = "Kenya"
    description: Optional[str] = ""
    price_range: Optional[str] = ""       # e.g. "$$" or "USD 40-80"
    min_price_usd: Optional[float] = None
    max_price_usd: Optional[float] = None
    amenities: List[str] = Field(default_factory=list)
    room_types: List[str] = Field(default_factory=list)
    rating: Optional[float] = None        # 0-5
    review_summary: Optional[str] = ""
    nearby_attractions: List[str] = Field(default_factory=list)
    hotel_category: Optional[str] = ""    # budget / mid-range / luxury
    contact_info: Optional[str] = ""
    website_url: Optional[str] = ""
    image_url: Optional[str] = ""
    source_url: Optional[str] = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class ScrapeRequest(BaseModel):
    sources: Optional[List[str]] = None   # specific source keys to run; None = all
    use_seed_fallback: bool = True        # fall back to curated seed data if live scraping fails


class UploadDataResponse(BaseModel):
    records_received: int
    records_after_cleaning: int
    message: str


class CreateEmbeddingsResponse(BaseModel):
    records_embedded: int
    collection: str
    message: str


class AskRequest(BaseModel):
    question: str
    top_k: int = 5
    location_filter: Optional[str] = None


class SourceRef(BaseModel):
    hotel_name: str
    location: str
    source_url: Optional[str] = ""


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceRef]


class PlanTripRequest(BaseModel):
    days: int = 6
    interests: List[str] = Field(default_factory=lambda: ["safari", "coast", "culture"])
    budget_level: Optional[str] = None    # budget / mid-range / luxury
    travelers: Optional[int] = 2
    regions: Optional[List[str]] = None   # preferred regions/locations


class ItineraryDay(BaseModel):
    day: int
    theme: str
    location: str
    suggested_hotels: List[SourceRef]
    notes: str


class PlanTripResponse(BaseModel):
    summary: str
    itinerary: List[ItineraryDay]
