from fastapi import APIRouter, UploadFile, File, HTTPException

from backend.services.visual_service import VisualSearchService
from backend.adapters.google_vision_adapter import GoogleVisionAdapter, VisionAPIError
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError

router = APIRouter(prefix="/visual-search", tags=["visual_search"])


@router.post("/")
async def visual_search(file: UploadFile = File(...)):
    """
    Upload product image → Google Vision identifies it → SERPAPI finds similar products.
    Pipeline: image bytes → Vision API → product recognition → SERPAPI search
    """
    ALLOWED = {"image/jpeg", "image/png", "image/webp", "image/gif"}
    if file.content_type not in ALLOWED:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported type: {file.content_type}. Use JPEG, PNG, or WebP."
        )

    try:
        vision = GoogleVisionAdapter()
        serpapi = RealSERPAPIAdapter()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"API not configured: {e}")

    image_bytes = await file.read()
    if len(image_bytes) < 100:
        raise HTTPException(status_code=400, detail="Image file appears to be empty or corrupt.")

    svc = VisualSearchService(vision=vision, serpapi=serpapi)

    try:
        result = svc.recognize_and_search(image_bytes, filename=file.filename or "upload.jpg")
    except VisionAPIError as e:
        raise HTTPException(status_code=502, detail=f"Google Vision failed: {e}")
    except SERPAPIError as e:
        raise HTTPException(status_code=502, detail=f"Product search failed: {e}")

    return {
        "recognized": {
            "product_name": result.recognized_product_name,
            "brand": result.recognized_brand,
            "category": result.recognized_category,
            "confidence": result.confidence,
            "pipeline_stage": result.pipeline_stage,
        },
        "similar_products": result.similar_products,
        "filename": file.filename,
    }
