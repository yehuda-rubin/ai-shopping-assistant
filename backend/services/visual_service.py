"""
Visual Search Service
======================
Real pipeline:
  Step 1: Google Vision API → recognize product from image
  Step 2: SERPAPI Google Shopping → find real similar products

Architecture designed for easy model swap:
  - Replace GoogleVisionAdapter with CLIP or AWS Rekognition
  - The rest of the pipeline is model-agnostic
"""
import logging
from backend.adapters.google_vision_adapter import GoogleVisionAdapter, VisionAPIError
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError
from backend.models.intent import VisualSearchResult

logger = logging.getLogger(__name__)


class VisualSearchService:
    def __init__(self, vision: GoogleVisionAdapter, serpapi: RealSERPAPIAdapter):
        self._vision = vision
        self._serpapi = serpapi

    def recognize_and_search(self, image_bytes: bytes, filename: str = "") -> VisualSearchResult:
        """
        Full visual search pipeline:
        1. Google Vision identifies the product
        2. SERPAPI finds real similar products
        """
        # ── Step 1: Vision recognition ─────────────────────────────────────────
        logger.info("Running Vision API on image: %s (%d bytes)", filename, len(image_bytes))
        try:
            recognition = self._vision.recognize_product(image_bytes)
        except VisionAPIError as e:
            logger.error("Vision API failed: %s", e)
            raise

        logger.info(
            "Vision result: '%s' | brand: %s | category: %s | confidence: %.2f",
            recognition["product_name"],
            recognition["brand"],
            recognition["category"],
            recognition["confidence"],
        )

        # ── Step 2: SERPAPI similar product search ─────────────────────────────
        search_query = recognition["search_query"]
        similar_products = []
        try:
            products = self._serpapi.search_by_label(
                label=recognition["best_guess_label"],
                category=recognition["category"],
                num=6,
            )
            similar_products = [self._product_summary(p) for p in products]
        except SERPAPIError as e:
            logger.warning("SERPAPI similar search failed: %s", e)
            # Return vision result without similar products

        return VisualSearchResult(
            recognized_product_name=recognition["product_name"],
            recognized_brand=recognition["brand"],
            recognized_category=recognition["category"],
            confidence=recognition["confidence"],
            similar_products=similar_products,
            pipeline_stage="google_vision_api",
        )

    def _product_summary(self, p) -> dict:
        return {
            "id": p.id,
            "name": p.name,
            "brand": p.brand,
            "price": p.price,
            "currency": p.currency,
            "rating": p.rating,
            "image_url": p.image_url,
            "store_url": p.store_url,
            "category": p.category,
        }
