"""
Real SERPAPI Adapter
=====================
Calls the SerpApi Google Shopping endpoint with live data.

SERPAPI docs:
  https://serpapi.com/google-shopping-api
  https://serpapi.com/shopping-results

Engines used:
  - google_shopping  → product search + inline store offers
  - google_product   → single product seller comparison
"""
import requests
import logging
from typing import Optional
from backend.config import settings
from backend.models.product import Product, StoreOffer

logger = logging.getLogger(__name__)


class SERPAPIError(Exception):
    pass


# ── Price normalizer ──────────────────────────────────────────────────────────

def _parse_price(raw) -> float:
    if isinstance(raw, (int, float)):
        return float(raw)
    if not raw:
        return 0.0
    cleaned = str(raw).replace(",", "").replace("₪", "").replace("$", "").replace("€", "").replace("ILS","").strip()
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _extract_brand(title: str, serpapi_brand: Optional[str]) -> str:
    if serpapi_brand:
        return serpapi_brand
    known = [
        "Sony","JBL","Bose","Samsung","Apple","Jabra","Anker","Sennheiser","Beats",
        "Nike","Adidas","ASICS","New Balance","Puma","Reebok","Salomon","Brooks",
        "Lenovo","HP","Dell","ASUS","Acer","MSI","Razer","Huawei",
        "De'Longhi","Nespresso","Philips","Breville","Delonghi","Krups",
        "LG","Xiaomi","OnePlus","Google","Nothing","Oppo",
    ]
    title_lower = title.lower()
    for brand in known:
        if brand.lower() in title_lower:
            return brand
    words = title.split()
    return words[0] if words else "Unknown"


def _detect_category(title: str, query: str) -> str:
    text = (title + " " + query).lower()
    if any(w in text for w in ["headphone","earbud","earphone","אוזניות","earpiece","in-ear"]):
        return "headphones"
    if any(w in text for w in ["shoe","sneaker","נעל","boot","running shoe","trainer"]):
        return "shoes"
    if any(w in text for w in ["laptop","notebook","macbook","מחשב נייד","chromebook"]):
        return "laptops"
    if any(w in text for w in ["coffee","espresso","קפה","nespresso","moka","chemex","drip"]):
        return "coffee_makers"
    if any(w in text for w in ["phone","smartphone","iphone","טלפון","galaxy s","pixel"]):
        return "phones"
    if any(w in text for w in ["tablet","ipad","טאבלט"]):
        return "tablets"
    if any(w in text for w in ["watch","smartwatch","שעון","fitbit","garmin"]):
        return "watches"
    if any(w in text for w in ["camera","מצלמה","dslr","mirrorless"]):
        return "cameras"
    return "general"


def _extract_features(item: dict) -> list[str]:
    features = []
    for ext in item.get("extensions", []):
        feat = str(ext).lower().replace(" ", "_")
        if 3 < len(feat) < 45 and feat not in features:
            features.append(feat)
    title = item.get("title", "").lower()
    feature_map = {
        "noise cancel": "noise_cancellation",
        "anc": "noise_cancellation",
        "water resistant": "water_resistant",
        "waterproof": "water_resistant",
        "wireless": "wireless",
        "bluetooth": "bluetooth",
        "active": "sport_fit",
        "gaming": "gaming",
        "oled": "oled_display",
        "amoled": "oled_display",
    }
    for kw, feat in feature_map.items():
        if kw in title and feat not in features:
            features.append(feat)
    return features[:10]


def _serpapi_item_to_product(item: dict, query: str, idx: int) -> Product:
    product_id = str(item.get("product_id") or item.get("position") or idx)
    title = item.get("title", "Unknown Product")
    price = _parse_price(item.get("extracted_price") or item.get("price"))

    rating = 0.0
    try:
        rating = float(item.get("rating") or 0.0)
    except (ValueError, TypeError):
        rating = 0.0

    reviews_raw = item.get("reviews") or 0
    if isinstance(reviews_raw, str):
        try:
            reviews_raw = int(reviews_raw.replace(",", "").replace(".", ""))
        except ValueError:
            reviews_raw = 0

    brand = _extract_brand(title, item.get("brand"))
    category = _detect_category(title, query)
    thumbnail = item.get("thumbnail") or item.get("image") or ""
    link = item.get("link") or item.get("product_link") or "#"

    return Product(
        id=f"serp_{product_id}",
        name=title,
        brand=brand,
        category=category,
        price=max(price, 0.01),
        currency=settings.DEFAULT_CURRENCY,
        image_url=thumbnail,
        rating=min(max(rating, 0.0), 5.0),
        review_count=max(int(reviews_raw), 0),
        features=_extract_features(item),
        tags=[category],
        description=item.get("snippet", ""),
        store_url=link,
        in_stock=True,
    )


def _serpapi_seller_to_offer(seller: dict, product_id: str) -> StoreOffer:
    price = _parse_price(
        seller.get("base_price") or
        seller.get("extracted_price") or
        seller.get("price")
    )
    ship_info = seller.get("additional_price", {})
    shipping_cost = _parse_price(ship_info.get("shipping", 0) if isinstance(ship_info, dict) else 0)
    store_name = seller.get("name", "Unknown Store")
    link = seller.get("link") or seller.get("product_link") or "#"

    details = (seller.get("details", "") or "").lower()
    if "out of stock" in details or "unavailable" in details:
        availability = "out_of_stock"
    elif "limited" in details or "few left" in details:
        availability = "limited"
    else:
        availability = "in_stock"

    return StoreOffer(
        store_name=store_name,
        price=max(price, 0.01),
        currency=settings.DEFAULT_CURRENCY,
        shipping_cost=shipping_cost,
        shipping_days=int(seller.get("delivery_days") or 3),
        availability=availability,
        url=link,
        serpapi_store_id=seller.get("merchant_id") or store_name.lower().replace(" ", "_"),
        serpapi_merchant_name=store_name,
    )


class RealSERPAPIAdapter:
    """Live Google Shopping via SerpApi."""

    def __init__(self):
        if not settings.SERPAPI_KEY:
            raise SERPAPIError("SERPAPI_KEY missing in .env")
        self._key = settings.SERPAPI_KEY
        self._country = settings.SERPAPI_COUNTRY
        self._lang = settings.SERPAPI_LANGUAGE
        self._timeout = settings.SEARCH_TIMEOUT_SECONDS

    def search_products(self, query: str, budget_max: float | None = None, num: int = 20) -> list[Product]:
        params = {
            "engine": "google_shopping",
            "q": query,
            "gl": self._country,
            "hl": self._lang,
            "api_key": self._key,
            "num": num,
        }
        if budget_max:
            params["tbs"] = f"mr:1,price:1,ppr_max:{int(budget_max)}"

        data = self._get(params)
        items = data.get("shopping_results", [])

        if not items:
            logger.warning("SERPAPI: 0 results for '%s'", query)

        products = []
        for idx, item in enumerate(items):
            try:
                p = _serpapi_item_to_product(item, query, idx)
                if p.price > 0.01:
                    products.append(p)
            except Exception as e:
                logger.warning("Bad SERPAPI item skipped: %s", e)
        return products

    def get_store_offers(self, product_name: str, serpapi_product_id: str | None = None) -> list[StoreOffer]:
        """Fetch multi-store price comparison for a product."""
        # Try google_product engine for detailed offers
        if serpapi_product_id:
            offers = self._fetch_product_engine(serpapi_product_id)
            if offers:
                return offers
        # Fallback: shopping search
        return self._fetch_shopping_offers(product_name)

    def _fetch_product_engine(self, google_product_id: str) -> list[StoreOffer]:
        params = {
            "engine": "google_product",
            "product_id": google_product_id,
            "gl": self._country,
            "hl": self._lang,
            "api_key": self._key,
        }
        try:
            data = self._get(params)
            sellers = data.get("sellers_results", {}).get("online_sellers", [])
            return [
                _serpapi_seller_to_offer(s, google_product_id)
                for s in sellers if s.get("price") or s.get("base_price")
            ]
        except SERPAPIError as e:
            logger.warning("google_product engine failed: %s", e)
            return []

    def _fetch_shopping_offers(self, product_name: str) -> list[StoreOffer]:
        params = {
            "engine": "google_shopping",
            "q": product_name,
            "gl": self._country,
            "hl": self._lang,
            "api_key": self._key,
            "num": 8,
        }
        data = self._get(params)
        items = data.get("shopping_results", [])[:8]
        offers = []
        for item in items:
            try:
                price = _parse_price(item.get("extracted_price") or item.get("price"))
                if price <= 0:
                    continue
                store = item.get("source") or "Unknown Store"
                ship_raw = item.get("delivery", "")
                shipping_cost = 0.0
                if ship_raw and any(c.isdigit() for c in str(ship_raw)):
                    shipping_cost = _parse_price(ship_raw)
                offers.append(StoreOffer(
                    store_name=store,
                    price=price,
                    currency=settings.DEFAULT_CURRENCY,
                    shipping_cost=shipping_cost,
                    availability="in_stock",
                    url=item.get("link", "#"),
                    serpapi_store_id=store.lower().replace(" ", "_"),
                    serpapi_merchant_name=store,
                ))
            except Exception as e:
                logger.warning("Offer parse error: %s", e)
        return offers

    def search_by_label(self, label: str, category: str, num: int = 6) -> list[Product]:
        """Post-vision search: find real products by recognized label."""
        query = f"{label} {category}".strip()
        return self.search_products(query, num=num)

    def _get(self, params: dict) -> dict:
        try:
            resp = requests.get(settings.SERPAPI_BASE_URL, params=params, timeout=self._timeout)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                raise SERPAPIError(f"SERPAPI: {data['error']}")
            return data
        except requests.exceptions.Timeout:
            raise SERPAPIError(f"SERPAPI timeout ({self._timeout}s)")
        except requests.exceptions.HTTPError as e:
            raise SERPAPIError(f"SERPAPI HTTP {e.response.status_code}: {e.response.text[:200]}")
        except requests.exceptions.RequestException as e:
            raise SERPAPIError(f"SERPAPI network error: {e}")
