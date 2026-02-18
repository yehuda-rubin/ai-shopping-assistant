"""
AI Shopping Assistant — Backend Entry Point
============================================
Run: uvicorn backend.main:app --reload --port 8000
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.routers import search, clarify, visual_search, compare

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Warn at startup if keys are missing
missing = settings.validate()
if missing:
    logger.warning("⚠️  Missing API keys: %s — set them in .env", ", ".join(missing))

app = FastAPI(
    title="AI Shopping Assistant API",
    description="NLP-powered shopping: SERPAPI Google Shopping + Google Vision + Best Value Engine",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router)
app.include_router(clarify.router)
app.include_router(visual_search.router)
app.include_router(compare.router)


@app.get("/", tags=["health"])
async def root():
    missing = settings.validate()
    return {
        "service": "AI Shopping Assistant API",
        "version": "2.0.0",
        "status": "ok" if not missing else "degraded",
        "missing_keys": missing,
        "endpoints": ["/search", "/clarify", "/visual-search", "/compare"],
    }


@app.get("/health", tags=["health"])
async def health():
    missing = settings.validate()
    return {
        "status": "ok" if not missing else "degraded",
        "serpapi": "configured" if settings.SERPAPI_KEY else "MISSING",
        "google_vision": "configured" if settings.GOOGLE_VISION_API_KEY else "MISSING",
    }
