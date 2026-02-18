"""
Clarification Service
=====================
Generates targeted follow-up questions when required fields are missing.
Maintains per-session state and merges collected answers back into intent.
"""
from backend.models.intent import UserIntent
from backend.models.session import UserSession, ClarifyMessage


# Question templates per missing field
QUESTION_TEMPLATES: dict[str, dict] = {
    "category": {
        "he": "במה אתה מחפש? (לדוגמה: אוזניות, נעליים, מחשב נייד, מכונת קפה)",
        "en": "What type of product are you looking for? (e.g. headphones, running shoes, laptop, coffee maker)",
        "options": ["אוזניות / Headphones", "נעלי ריצה / Running Shoes", "מחשב נייד / Laptop", "מכונת קפה / Coffee Maker"],
        "field": "category",
    },
    "budget": {
        "he": "מה התקציב שלך? (בשקלים)",
        "en": "What is your budget? (in ILS ₪)",
        "options": ["עד ₪200", "₪200–₪500", "₪500–₪1000", "₪1000+"],
        "field": "budget",
    },
    "usage_context": {
        "he": "לאיזה שימוש אתה צריך את המוצר?",
        "en": "What will you mainly use this for?",
        "options_by_category": {
            "headphones": ["ריצה / Running", "עבודה / Office", "נסיעות / Travel", "מוזיקה בבית / Home listening"],
            "shoes": ["ריצה בכביש / Road", "שבילים / Trail", "חדר כושר / Gym", "יום-יום / Casual"],
            "laptops": ["עבודה / Work", "לימודים / Study", "גיימינג / Gaming", "קריאייטיב / Creative"],
            "coffee_makers": ["אספרסו / Espresso", "קפה שחור / Filter coffee", "מבחר רחב / Variety"],
            "default": ["ספורט / Sport", "עבודה / Work", "בית / Home", "אחר / Other"],
        },
        "field": "usage_context",
    },
    "features": {
        "he": "אילו תכונות חשובות לך במיוחד?",
        "en": "Which features matter most to you?",
        "options_by_category": {
            "headphones": ["בידוד רעשים / ANC", "עמיד במים / Waterproof", "שעות סוללה ארוכות / Long battery", "קל משקל / Lightweight"],
            "shoes": ["תמיכה בקשת / Arch support", "כרית רכה / Cushioning", "יציבות / Stability", "קל משקל / Lightweight"],
            "laptops": ["מסך גדול / Large screen", "סוללה ארוכה / Battery life", "מהיר / Fast performance", "קל משקל / Lightweight"],
            "coffee_makers": ["קומפקטי / Compact", "מהיר / Fast heat", "קצף חלב / Milk frother", "קפסולות / Capsule compatible"],
            "default": ["איכות גבוהה / High quality", "עמיד / Durable", "קל / Lightweight", "עיצוב / Design"],
        },
        "field": "features",
    },
}

ANSWER_PARSERS: dict[str, callable] = {
    "category": lambda ans: _parse_category(ans),
    "budget": lambda ans: _parse_budget(ans),
    "usage_context": lambda ans: _parse_usage(ans),
    "features": lambda ans: _parse_features(ans),
}


def _parse_category(ans: str) -> dict:
    lower = ans.lower()
    mapping = {
        "headphones": "headphones",
        "אוזניות": "headphones",
        "shoes": "shoes",
        "נעלי": "shoes",
        "נעליים": "shoes",
        "laptop": "laptops",
        "מחשב": "laptops",
        "coffee": "coffee_makers",
        "קפה": "coffee_makers",
    }
    for k, v in mapping.items():
        if k in lower:
            return {"category": v}
    return {}


def _parse_budget(ans: str) -> dict:
    import re
    nums = re.findall(r"\d+", ans)
    if "200" in ans and "500" in ans:
        return {"budget_min": 200, "budget_max": 500}
    if "500" in ans and "1000" in ans:
        return {"budget_min": 500, "budget_max": 1000}
    if "1000" in ans or "+" in ans:
        return {"budget_min": 1000}
    if nums:
        return {"budget_max": float(nums[-1])}
    return {}


def _parse_usage(ans: str) -> dict:
    lower = ans.lower()
    mapping = {
        "ריצה": "running", "running": "running", "road": "running",
        "עבודה": "office", "work": "office", "office": "office",
        "גיימינג": "gaming", "gaming": "gaming",
        "נסיעות": "travel", "travel": "travel",
        "בית": "home", "home": "home",
        "gym": "gym", "חדר כושר": "gym",
    }
    for k, v in mapping.items():
        if k in lower:
            return {"usage_context": v}
    return {}


def _parse_features(ans: str) -> dict:
    lower = ans.lower()
    features = []
    if "anc" in lower or "בידוד" in lower or "noise" in lower:
        features.append("noise_cancellation")
    if "waterproof" in lower or "מים" in lower or "water" in lower:
        features.append("water_resistant")
    if "battery" in lower or "סוללה" in lower:
        features.append("long_battery")
    if "lightweight" in lower or "קל" in lower:
        features.append("lightweight")
    if "compact" in lower or "קומפקטי" in lower:
        features.append("compact")
    if "cushion" in lower or "כרית" in lower:
        features.append("cushioning")
    return {"required_features": features} if features else {}


class ClarifyService:
    def get_next_question(
        self, session: UserSession, intent: UserIntent
    ) -> dict | None:
        """
        Returns a question dict or None if no more questions needed.
        Question dict: {field, question_he, question_en, options, is_multiselect}
        """
        if intent.missing_fields is None:
            return None

        for field in intent.missing_fields:
            if field not in session.asked_questions and field in QUESTION_TEMPLATES:
                return self._build_question(field, intent)

        return None

    def _build_question(self, field: str, intent: UserIntent) -> dict:
        tmpl = QUESTION_TEMPLATES[field]
        options = tmpl.get("options")

        # Per-category options
        if "options_by_category" in tmpl:
            cat = intent.category or "default"
            options = tmpl["options_by_category"].get(cat, tmpl["options_by_category"]["default"])

        return {
            "field": field,
            "question_he": tmpl["he"],
            "question_en": tmpl["en"],
            "options": options,
            "is_multiselect": field == "features",
        }

    def apply_answer(
        self, session: UserSession, intent: UserIntent, field: str, answer: str
    ) -> UserIntent:
        """Merge user's answer into the intent and remove from missing_fields."""
        session.collected_answers[field] = answer
        if field not in session.asked_questions:
            session.asked_questions.append(field)

        # Parse the answer
        parser = ANSWER_PARSERS.get(field)
        if parser:
            updates = parser(answer)
            intent_dict = intent.model_dump()
            for k, v in updates.items():
                if k == "required_features" and v:
                    existing = intent_dict.get("required_features", [])
                    intent_dict[k] = list(set(existing + v))
                else:
                    intent_dict[k] = v
            intent = UserIntent(**intent_dict)

        # Remove from missing_fields
        if field in intent.missing_fields:
            intent.missing_fields.remove(field)

        return intent

    def build_clarify_response(
        self,
        session: UserSession,
        intent: UserIntent,
        question: dict | None,
        ready_to_search: bool,
    ) -> dict:
        """Build the full API response for /clarify endpoint."""
        response = {
            "session_id": session.session_id,
            "ready_to_search": ready_to_search,
            "intent_so_far": intent.model_dump(),
            "conversation": [m.model_dump() for m in session.conversation_history],
        }
        if question:
            response["question"] = question
            response["message_he"] = question["question_he"]
            response["message_en"] = question["question_en"]
        elif ready_to_search:
            lang = intent.language
            response["message_he"] = "מצוין! מחפש את המוצרים הכי מתאימים עבורך..."
            response["message_en"] = "Great! Searching for the best products matching your needs..."
        return response
