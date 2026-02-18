from pydantic import BaseModel, Field
from typing import Optional, List


class StoreOffer(BaseModel):
    store_name: str
    price: float
    currency: str = "ILS"
    shipping_cost: float = 0.0
    shipping_days: int = 3
    availability: str = "in_stock"  # in_stock | out_of_stock | limited
    url: str
    # SERPAPI-compatible fields
    serpapi_store_id: Optional[str] = None
    serpapi_merchant_name: Optional[str] = None


class Product(BaseModel):
    id: str
    name: str
    brand: str
    category: str
    subcategory: Optional[str] = None
    price: float  # base price
    currency: str = "ILS"
    image_url: str
    rating: float = Field(ge=0.0, le=5.0)
    review_count: int = 0
    features: List[str] = []
    tags: List[str] = []
    description: str = ""
    store_url: str = "#"
    in_stock: bool = True
    # Scoring fields (populated by value engine)
    fit_score: Optional[float] = None
    quality_score: Optional[float] = None
    normalized_price: Optional[float] = None
    value_score: Optional[float] = None
    value_label: Optional[str] = None  # "best_overall" | "cheapest_good" | "best_quality"
    value_reason: Optional[str] = None


class ProductSearchResult(BaseModel):
    products: List[Product]
    best_overall: Optional[Product] = None
    cheapest_good: Optional[Product] = None
    best_quality: Optional[Product] = None
    total_found: int = 0
    query_understood: str = ""
    extracted_intent: dict = {}
