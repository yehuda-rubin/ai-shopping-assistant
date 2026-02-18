"""
Google Vision Adapter
======================
Uses Google Cloud Vision REST API (no SDK dependency).
Requires only GOOGLE_VISION_API_KEY in .env.

Features used:
  - WEB_DETECTION   → best product match from the web (most useful for products)
  - LABEL_DETECTION → semantic labels as fallback

Vision API docs: https://cloud.google.com/vision/docs/reference/rest/v1/images/annotate
"""
import base64
import requests
import logging
from backend.config import settings

logger = logging.getLogger(__name__)


class VisionAPIError(Exception):
    pass


class GoogleVisionAdapter:
    """
    Sends image bytes to Google Vision API.
    Returns structured recognition result.
    """

    def __init__(self):
        if not settings.GOOGLE_VISION_API_KEY:
            raise VisionAPIError("GOOGLE_VISION_API_KEY missing in .env")
        self._url = f"{settings.GOOGLE_VISION_URL}?key={settings.GOOGLE_VISION_API_KEY}"
        self._timeout = settings.SEARCH_TIMEOUT_SECONDS

    def recognize_product(self, image_bytes: bytes) -> dict:
        """
        Analyze image → return:
        {
            product_name: str,
            brand: str,
            category: str,
            confidence: float,
            web_entities: list[str],
            best_guess_label: str,
        }
        """
        b64 = base64.b64encode(image_bytes).decode("utf-8")

        payload = {
            "requests": [
                {
                    "image": {"content": b64},
                    "features": [
                        {"type": "WEB_DETECTION", "maxResults": 10},
                        {"type": "LABEL_DETECTION", "maxResults": 10},
                    ],
                }
            ]
        }

        try:
            resp = requests.post(self._url, json=payload, timeout=self._timeout)
            resp.raise_for_status()
            data = resp.json()
        except requests.exceptions.Timeout:
            raise VisionAPIError(f"Vision API timeout ({self._timeout}s)")
        except requests.exceptions.HTTPError as e:
            body = e.response.text[:300]
            raise VisionAPIError(f"Vision API HTTP {e.response.status_code}: {body}")
        except requests.exceptions.RequestException as e:
            raise VisionAPIError(f"Vision API network error: {e}")

        # Check for API-level errors
        if "error" in data:
            raise VisionAPIError(f"Vision API error: {data['error'].get('message', data['error'])}")

        responses = data.get("responses", [])
        if not responses:
            raise VisionAPIError("Vision API returned empty response")

        annotation = responses[0]

        # Extract web detection results
        web = annotation.get("webDetection", {})
        labels = annotation.get("labelAnnotations", [])

        return self._parse_recognition(web, labels)

    def _parse_recognition(self, web: dict, labels: list) -> dict:
        """
        Parse Vision API output into a clean product recognition dict.
        Priority: web entities > best guess labels > label annotations
        """
        # ── Web entities (most accurate for consumer products) ────────────────
        web_entities = web.get("webEntities", [])
        entity_names = [
            e["description"]
            for e in web_entities
            if e.get("description") and float(e.get("score", 0)) > 0.3
        ]

        # ── Best guess labels (Google's top guess for the image) ──────────────
        best_guess_labels = [
            g["label"] for g in web.get("bestGuessLabels", [])
        ]

        # ── Label annotations (object/scene detection) ────────────────────────
        label_names = [
            a["description"]
            for a in labels
            if float(a.get("score", 0)) > 0.5
        ]

        # Determine product name: prefer web entity with highest score
        product_name = "Unknown Product"
        brand = "Unknown"
        confidence = 0.5

        if web_entities:
            top = web_entities[0]
            product_name = top.get("description", product_name)
            confidence = min(float(top.get("score", 0.5)), 1.0)
        elif best_guess_labels:
            product_name = best_guess_labels[0]
            confidence = 0.65
        elif label_names:
            product_name = label_names[0]
            confidence = 0.4

        # Extract brand from entity names
        known_brands = [
            "Sony", "Apple", "Samsung", "JBL", "Bose", "Jabra", "Anker", "Sennheiser",
            "Beats", "Nike", "Adidas", "ASICS", "New Balance", "Lenovo", "HP", "Dell",
            "ASUS", "De'Longhi", "Nespresso", "Philips", "Google", "Microsoft", "LG",
        ]
        combined_text = " ".join(entity_names + best_guess_labels + label_names).lower()
        for b in known_brands:
            if b.lower() in combined_text:
                brand = b
                break

        # Detect category from all recognized text
        category = self._detect_category(combined_text)

        return {
            "product_name": product_name,
            "brand": brand,
            "category": category,
            "confidence": round(confidence, 3),
            "web_entities": entity_names[:6],
            "best_guess_label": best_guess_labels[0] if best_guess_labels else product_name,
            "label_annotations": label_names[:6],
            "search_query": self._build_search_query(product_name, brand, category),
        }

    def _detect_category(self, text: str) -> str:
        if any(w in text for w in ["headphone","earbud","earphone","audio","speaker","earpiece"]):
            return "headphones"
        if any(w in text for w in ["shoe","sneaker","footwear","boot","trainer","running"]):
            return "shoes"
        if any(w in text for w in ["laptop","notebook","computer","macbook","chromebook"]):
            return "laptops"
        if any(w in text for w in ["coffee","espresso","nespresso","moka","drip"]):
            return "coffee_makers"
        if any(w in text for w in ["phone","smartphone","iphone","galaxy","pixel"]):
            return "phones"
        if any(w in text for w in ["tablet","ipad"]):
            return "tablets"
        if any(w in text for w in ["watch","smartwatch","fitbit","garmin"]):
            return "watches"
        if any(w in text for w in ["camera","dslr","mirrorless","lens"]):
            return "cameras"
        return "general"

    def _build_search_query(self, product_name: str, brand: str, category: str) -> str:
        """Build the best SERPAPI search query from Vision results."""
        parts = []
        # If brand is in product_name already, don't duplicate
        if brand != "Unknown" and brand.lower() not in product_name.lower():
            parts.append(brand)
        parts.append(product_name)
        # Add category if it's not already implied
        if category not in ["general"] and category.replace("_", " ") not in product_name.lower():
            parts.append(category.replace("_", " "))
        return " ".join(parts)[:100]
