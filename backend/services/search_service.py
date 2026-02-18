"""
Product Search Service
======================
All product data comes from SERPAPI Google Shopping — zero local catalog.
Applies NLP-extracted intent as search parameters.
"""
import logging
from backend.models.product import Product
from backend.models.intent import UserIntent
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError

logger = logging.getLogger(__name__)


class ProductSearchService:
    def __init__(self, serpapi: RealSERPAPIAdapter):
        self._serpapi = serpapi

    def search(self, intent: UserIntent) -> list[Product]:
        """
        Convert UserIntent → SERPAPI query → Product list.
        Applies category, budget, usage, and feature context.
        """
        query = self._build_query(intent)
        logger.info("SERPAPI query: '%s' | budget_max: %s", query, intent.budget_max)

        try:
            products = self._serpapi.search_products(
                query=query,
                budget_max=intent.budget_max,
                num=20,
            )
        except SERPAPIError as e:
            logger.error("SERPAPI search failed: %s", e)
            raise

        # Post-filter: enforce brand exclusion
        if intent.brand_exclusion:
            excl = intent.brand_exclusion.lower()
            products = [p for p in products if p.brand.lower() != excl]

        # Post-filter: hard budget cap (SERPAPI price filter is approximate)
        if intent.budget_max is not None:
            hard_cap = intent.budget_max * 1.3
            products = [p for p in products if p.price <= hard_cap]

        return products

    def _build_query(self, intent: UserIntent) -> str:
        """
        Construct the most effective Google Shopping search query
        from extracted intent fields.
        """
        parts = []

        # Use normalized English query if available (from NLP)
        if intent.normalized_query:
            base = intent.normalized_query
        elif intent.raw_query:
            base = intent.raw_query
        else:
            base = ""

        # If the NLP already built a clean normalized query, use it
        if intent.normalized_query and len(intent.normalized_query) > 5:
            parts.append(intent.normalized_query)
        else:
            # Fallback: compose from fields
            if intent.usage_context:
                parts.append(intent.usage_context)
            if intent.category:
                parts.append(intent.category.replace("_", " "))
            if not parts and base:
                parts.append(base)

        # Append brand preference if specified
        if intent.brand_preference:
            parts.append(intent.brand_preference)

        # Append key required features that improve search relevance
        feature_keywords = {
            "noise_cancellation": "noise cancelling",
            "water_resistant": "waterproof",
            "wireless": "wireless",
            "ear_hook": "sport",
            "secure_fit": "sport",
            "long_battery": "long battery",
        }
        for feat in (intent.required_features or []):
            kw = feature_keywords.get(feat)
            if kw and kw not in " ".join(parts).lower():
                parts.append(kw)

        query = " ".join(parts).strip()
        return query if query else (intent.raw_query or "product")
