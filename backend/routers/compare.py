from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from backend.services.compare_service import CompareService
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError

router = APIRouter(prefix="/compare", tags=["compare"])


@router.get("/")
async def compare_by_name(
    product_name: str = Query(..., description="Product name to compare prices for"),
    product_id: Optional[str] = Query(None, description="SERPAPI product_id for precise matching"),
):
    """
    Compare prices across stores for a product by name.
    Uses SERPAPI google_product engine when product_id is available,
    falls back to google_shopping search.
    """
    try:
        serpapi = RealSERPAPIAdapter()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"SERPAPI not configured: {e}")

    svc = CompareService(serpapi)
    try:
        return svc.get_offers(product_name=product_name, serpapi_product_id=product_id)
    except SERPAPIError as e:
        raise HTTPException(status_code=502, detail=f"Price comparison failed: {e}")
