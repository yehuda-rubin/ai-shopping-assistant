from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class UserIntent(BaseModel):
    raw_query: str
    language: str = "he"  # "he" | "en"
    category: Optional[str] = None
    subcategory: Optional[str] = None
    budget_max: Optional[float] = None
    budget_min: Optional[float] = None
    currency: str = "ILS"
    usage_context: Optional[str] = None       # e.g. "running", "office", "gaming"
    required_features: List[str] = []
    preferred_features: List[str] = []
    excluded_features: List[str] = []
    brand_preference: Optional[str] = None
    brand_exclusion: Optional[str] = None
    quality_priority: float = 0.5            # 0=price-first, 1=quality-first
    missing_fields: List[str] = []
    confidence: float = 0.0                  # 0-1 how sure we are about extraction
    normalized_query: str = ""              # English normalized form


class VisualSearchResult(BaseModel):
    recognized_product_name: str
    recognized_brand: str
    recognized_category: str
    confidence: float
    similar_products: List[Dict[str, Any]] = []
    pipeline_stage: str = "mock_cv"         # "mock_cv" | "clip" | "google_vision"
