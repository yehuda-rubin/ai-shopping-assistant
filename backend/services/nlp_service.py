"""
NLP Service — extracts UserIntent from raw free-text queries.
Uses rule-based extraction with an AI adapter fallback.
Designed so real LLM calls can be plugged in via the AIAdapter interface.
"""
import re
from typing import Optional
from backend.models.intent import UserIntent
from backend.adapters.ai_adapter import AIAdapter


# ─── Vocabulary maps ──────────────────────────────────────────────────────────

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "headphones": [
        "headphones", "earbuds", "earphones", "headset", "אוזניות", "אוזניה",
        "wireless earbuds", "אוזניות אלחוטיות"
    ],
    "shoes": [
        "shoes", "sneakers", "running shoes", "נעליים", "נעלי ריצה", "נעלי ספורט",
        "boots", "footwear"
    ],
    "laptops": [
        "laptop", "notebook", "computer", "מחשב", "מחשב נייד", "לפטופ",
        "macbook", "chromebook"
    ],
    "coffee_makers": [
        "coffee", "espresso", "קפה", "מכונת קפה", "nespresso", "capsule machine",
        "coffee maker", "מכונה"
    ],
    "phones": [
        "phone", "smartphone", "iphone", "android", "טלפון", "סמארטפון", "פלאפון"
    ],
}

USAGE_KEYWORDS: dict[str, list[str]] = {
    "running": ["running", "ריצה", "run", "jog", "jogging", "sport", "ספורט", "workout", "אימון"],
    "office": ["office", "משרד", "work", "עבודה", "business", "עסקי"],
    "gaming": ["gaming", "גיימינג", "game", "משחק", "esports"],
    "travel": ["travel", "נסיעה", "trip", "commute", "אוטובוס", "מטוס", "flight"],
    "gym": ["gym", "חדר כושר", "fitness", "כושר", "workout"],
}

FEATURE_KEYWORDS: list[tuple[str, str]] = [
    (r"noise.cancel|anc|בידוד רעשים|הפחתת רעש", "noise_cancellation"),
    (r"water.resist|waterproof|עמיד במים|עמידות", "water_resistant"),
    (r"won.t fall|secure fit|stay.in|לא נופל|מחזיק", "secure_fit"),
    (r"long battery|battery life|סוללה ארוכה|שעות סוללה", "long_battery"),
    (r"wireless|אלחוטי", "wireless"),
    (r"ear.hook|hook|ווים|ווי אוזן", "ear_hook"),
    (r"oled|amoled|מסך אולד", "oled_display"),
    (r"fast.charg|טעינה מהירה", "fast_charging"),
    (r"lightweight|קל משקל|קל", "lightweight"),
    (r"compact|קומפקטי|קטן", "compact"),
]

QUALITY_TRIGGERS: list[str] = [
    "best", "premium", "top", "quality", "professional",
    "הכי טוב", "פרמיום", "איכות", "מקצועי"
]
PRICE_TRIGGERS: list[str] = [
    "cheap", "budget", "affordable", "זול", "תקציב", "חסכוני", "לא יקר", "הכי זול"
]


# ─── Budget extraction ─────────────────────────────────────────────────────────

def _extract_budget(text: str) -> tuple[Optional[float], Optional[float], str]:
    """Returns (min, max, currency)"""
    lower = text.lower()
    currency = "ILS"
    if re.search(r"\$|usd|dollar", lower):
        currency = "USD"
    elif re.search(r"€|eur|euro", lower):
        currency = "EUR"

    # Pattern: "under / below / עד / מתחת ל 300"
    match = re.search(r"(?:under|below|עד|מתחת ל[- ]?)[\s]*(\d{2,5})", lower)
    if match:
        return None, float(match.group(1)), currency

    # Pattern: "between 200 and 400" / "בין 200 ל 400"
    match = re.search(r"(?:between|בין)\s*(\d+)\s*(?:and|to|ל|ל-)\s*(\d+)", lower)
    if match:
        return float(match.group(1)), float(match.group(2)), currency

    # Bare number with currency context e.g. "300 ₪" / "300 שקל"
    match = re.search(r"(\d{2,5})\s*(?:₪|ils|שקל|שח|nis)", lower)
    if match:
        return None, float(match.group(1)), currency

    # Standalone number near budget phrase
    match = re.search(r"(?:תקציב|budget|afford)\D{0,10}(\d{2,5})", lower)
    if match:
        return None, float(match.group(1)), currency

    return None, None, currency


# ─── Main extractor ────────────────────────────────────────────────────────────

class NLPService:
    def __init__(self, ai_adapter: AIAdapter):
        self._ai = ai_adapter

    def extract_intent(self, raw_query: str) -> UserIntent:
        lower = raw_query.lower()

        # Language detection (basic heuristic)
        hebrew_chars = len(re.findall(r"[\u0590-\u05FF]", raw_query))
        language = "he" if hebrew_chars > 2 else "en"

        # Category
        category = self._match_category(lower)

        # Usage context
        usage = self._match_usage(lower)

        # Features
        required_features = self._match_features(lower)

        # Budget
        budget_min, budget_max, currency = _extract_budget(raw_query)

        # Quality priority signal
        quality_priority = 0.5
        if any(kw in lower for kw in QUALITY_TRIGGERS):
            quality_priority = 0.8
        elif any(kw in lower for kw in PRICE_TRIGGERS):
            quality_priority = 0.2

        # Missing fields
        missing = []
        if not category:
            missing.append("category")
        if budget_max is None and budget_min is None:
            missing.append("budget")

        # Normalized English query
        normalized = self._normalize(raw_query, category, usage, budget_max, currency)

        intent = UserIntent(
            raw_query=raw_query,
            language=language,
            category=category,
            budget_min=budget_min,
            budget_max=budget_max,
            currency=currency,
            usage_context=usage,
            required_features=required_features,
            quality_priority=quality_priority,
            missing_fields=missing,
            confidence=self._confidence(category, budget_max, usage),
            normalized_query=normalized,
        )
        return intent

    def _match_category(self, lower: str) -> Optional[str]:
        for cat, keywords in CATEGORY_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                return cat
        return None

    def _match_usage(self, lower: str) -> Optional[str]:
        for usage, keywords in USAGE_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                return usage
        return None

    def _match_features(self, lower: str) -> list[str]:
        features = []
        for pattern, feature in FEATURE_KEYWORDS:
            if re.search(pattern, lower):
                features.append(feature)
        return features

    def _confidence(self, category, budget_max, usage) -> float:
        score = 0.0
        if category:
            score += 0.5
        if budget_max:
            score += 0.3
        if usage:
            score += 0.2
        return round(score, 2)

    def _normalize(self, raw: str, category, usage, budget, currency) -> str:
        parts = []
        if usage:
            parts.append(usage)
        if category:
            parts.append(category.replace("_", " "))
        if budget:
            parts.append(f"under {budget} {currency}")
        return " ".join(parts) if parts else raw[:80]
