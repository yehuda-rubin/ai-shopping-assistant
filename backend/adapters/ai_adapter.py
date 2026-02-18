"""
AI Adapter
==========
Abstract interface for LLM calls.
MockAIAdapter simulates responses for MVP.
Replace with ClaudeAIAdapter (using anthropic SDK) for production.
"""
from abc import ABC, abstractmethod
from typing import Optional


class AIAdapter(ABC):
    """Abstract AI service interface."""

    @abstractmethod
    def extract_intent(self, query: str, context: dict = {}) -> dict:
        """Use LLM to extract structured intent from raw query."""
        pass

    @abstractmethod
    def generate_clarify_question(self, missing_fields: list[str], intent: dict, lang: str) -> str:
        """Generate a natural clarifying question."""
        pass

    @abstractmethod
    def explain_recommendation(self, product: dict, intent: dict, lang: str) -> str:
        """Generate a natural-language recommendation explanation."""
        pass


class MockAIAdapter(AIAdapter):
    """
    Simulated AI responses for MVP.
    Production replacement: ClaudeAIAdapter using anthropic Python SDK.
    """

    def extract_intent(self, query: str, context: dict = {}) -> dict:
        # Rule-based extraction happens in nlp_service.py
        # This adapter would enhance it with LLM for ambiguous cases
        return {}

    def generate_clarify_question(
        self, missing_fields: list[str], intent: dict, lang: str
    ) -> str:
        field = missing_fields[0] if missing_fields else "usage"
        questions = {
            "he": {
                "category": "מה סוג המוצר שאתה מחפש?",
                "budget": "מה התקציב שלך?",
                "usage_context": "לאיזה שימוש תשתמש במוצר?",
            },
            "en": {
                "category": "What type of product are you looking for?",
                "budget": "What's your budget?",
                "usage_context": "What will you use this for?",
            },
        }
        lang_map = questions.get(lang, questions["en"])
        return lang_map.get(field, "Can you tell me more about what you need?")

    def explain_recommendation(self, product: dict, intent: dict, lang: str) -> str:
        name = product.get("name", "this product")
        score = product.get("value_score", 0)
        if lang == "he":
            return f"המלצתי על {name} בגלל ציון ערך גבוה של {score:.2f}, שמשקף את האיזון בין מחיר לאיכות."
        return f"I recommend {name} with a value score of {score:.2f}, reflecting the best balance of price and quality."


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_ai_adapter(mode: str = "mock") -> AIAdapter:
    """
    Factory function.
    mode="mock"   → MockAIAdapter (default for MVP)
    mode="claude" → ClaudeAIAdapter (requires ANTHROPIC_API_KEY in env)
    """
    if mode == "mock":
        return MockAIAdapter()
    raise ValueError(f"Unknown AI adapter mode: {mode}. Only 'mock' is available in MVP.")
