from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.models.product import ProductSearchResult
from backend.services.nlp_service import NLPService
from backend.services.search_service import ProductSearchService
from backend.services.value_engine import run_value_engine
from backend.adapters.ai_adapter import get_ai_adapter
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError
from backend.config import settings

router = APIRouter(prefix="/search", tags=["search"])


class SearchRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    language: Optional[str] = None  # "he" | "en"


@router.post("/", response_model=ProductSearchResult)
async def search_products(req: SearchRequest):
    """
    Free-text NLP search → SERPAPI Google Shopping → Best Value Engine.
    Accepts Hebrew or English. Returns scored + labeled recommendations.
    """
    try:
        serpapi = RealSERPAPIAdapter()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"SERPAPI not configured: {e}")

    ai = get_ai_adapter("mock")
    nlp = NLPService(ai)
    search_svc = ProductSearchService(serpapi)

    # 1. Extract intent
    intent = nlp.extract_intent(req.query)
    if req.language:
        intent.language = req.language

    # 2. Fetch from SERPAPI
    try:
        products = search_svc.search(intent)
    except SERPAPIError as e:
        raise HTTPException(status_code=502, detail=f"Search failed: {e}")

    # 3. Score + rank
    result = run_value_engine(products, intent)
    return result
