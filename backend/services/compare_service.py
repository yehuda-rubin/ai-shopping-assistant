"""
Price Comparison Service
========================
Fetches live multi-store price comparison via SERPAPI.
No mock data — all results are real.
"""
import logging
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError, _parse_price
from backend.models.product import StoreOffer

logger = logging.getLogger(__name__)


class CompareService:
    def __init__(self, serpapi: RealSERPAPIAdapter):
        self._serpapi = serpapi

    def get_offers(self, product_name: str, serpapi_product_id: str | None = None) -> dict:
        """
        Fetch price offers across stores for a specific product.
        Returns structured comparison response.
        """
        logger.info("Comparing prices for: '%s' (id: %s)", product_name, serpapi_product_id)
        try:
            offers = self._serpapi.get_store_offers(
                product_name=product_name,
                serpapi_product_id=serpapi_product_id,
            )
        except SERPAPIError as e:
            logger.error("SERPAPI compare failed: %s", e)
            raise

        if not offers:
            return {
                "product_name": product_name,
                "offers": [],
                "cheapest_store": None,
                "price_range": None,
                "data_source": "serpapi",
            }

        sorted_offers = sorted(offers, key=lambda o: o.price + o.shipping_cost)
        cheapest = sorted_offers[0]

        prices = [o.price for o in offers]
        return {
            "product_name": product_name,
            "offers": [self._serialize(o) for o in sorted_offers],
            "cheapest_store": self._serialize(cheapest),
            "price_range": {
                "min": min(prices),
                "max": max(prices),
                "currency": offers[0].currency if offers else "ILS",
            },
            "data_source": "serpapi",
        }

    def _serialize(self, offer: StoreOffer) -> dict:
        return {
            "store_name": offer.store_name,
            "price": offer.price,
            "currency": offer.currency,
            "shipping_cost": offer.shipping_cost,
            "total_price": round(offer.price + offer.shipping_cost, 2),
            "shipping_days": offer.shipping_days,
            "availability": offer.availability,
            "url": offer.url,
            "serpapi_store_id": offer.serpapi_store_id,
            "serpapi_merchant_name": offer.serpapi_merchant_name,
        }
