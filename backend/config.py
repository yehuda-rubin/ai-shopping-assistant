"""
Centralized configuration — loads from .env file.
All API keys and defaults live here. Nothing is hardcoded in adapters.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (one level up from backend/)
_root = Path(__file__).parent.parent
load_dotenv(_root / ".env", override=False)


class Settings:
    # ── SERPAPI ───────────────────────────────────────────────────────────────
    SERPAPI_KEY: str = os.getenv("SERPAPI_KEY", "")
    SERPAPI_COUNTRY: str = os.getenv("SERPAPI_COUNTRY", "il")
    SERPAPI_LANGUAGE: str = os.getenv("SERPAPI_LANGUAGE", "he")
    SERPAPI_BASE_URL: str = "https://serpapi.com/search"

    # ── Google Vision ─────────────────────────────────────────────────────────
    GOOGLE_VISION_API_KEY: str = os.getenv("GOOGLE_VISION_API_KEY", "")
    GOOGLE_VISION_URL: str = "https://vision.googleapis.com/v1/images:annotate"
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")

    # ── App ───────────────────────────────────────────────────────────────────
    DEFAULT_CURRENCY: str = os.getenv("DEFAULT_CURRENCY", "ILS")
    MAX_SEARCH_RESULTS: int = int(os.getenv("MAX_SEARCH_RESULTS", "20"))
    SEARCH_TIMEOUT_SECONDS: int = int(os.getenv("SEARCH_TIMEOUT_SECONDS", "12"))

    def validate(self):
        """Validate required keys are present. Call at startup."""
        missing = []
        if not self.SERPAPI_KEY:
            missing.append("SERPAPI_KEY")
        if not self.GOOGLE_VISION_API_KEY and not self.GOOGLE_APPLICATION_CREDENTIALS:
            missing.append("GOOGLE_VISION_API_KEY (or GOOGLE_APPLICATION_CREDENTIALS)")
        return missing


settings = Settings()
