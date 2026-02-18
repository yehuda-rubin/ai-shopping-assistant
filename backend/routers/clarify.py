from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.models.session import session_store, ClarifyMessage
from backend.services.nlp_service import NLPService
from backend.services.clarify_service import ClarifyService
from backend.services.search_service import ProductSearchService
from backend.services.value_engine import run_value_engine
from backend.models.intent import UserIntent
from backend.adapters.ai_adapter import get_ai_adapter
from backend.adapters.serpapi_adapter import RealSERPAPIAdapter, SERPAPIError

router = APIRouter(prefix="/clarify", tags=["clarify"])


class ClarifyRequest(BaseModel):
    query: Optional[str] = None
    session_id: Optional[str] = None
    field: Optional[str] = None
    answer: Optional[str] = None


@router.post("/")
async def clarify(req: ClarifyRequest):
    """
    Stateful clarification agent.
    First call: send query → returns question or immediate results.
    Follow-up calls: send session_id + field + answer → continues dialog.
    On completion: executes SERPAPI search + value engine.
    """
    ai = get_ai_adapter("mock")
    nlp = NLPService(ai)
    clarify_svc = ClarifyService()

    session = session_store.get_or_create(req.session_id)

    # ── First message: extract intent ─────────────────────────────────────────
    if req.query and not req.answer:
        intent = nlp.extract_intent(req.query)
        session.last_intent = intent.model_dump()
        session.missing_fields = list(intent.missing_fields)
        session.conversation_history.append(ClarifyMessage(role="user", content=req.query))

    # ── Answer to a clarifying question ──────────────────────────────────────
    elif req.answer and req.field and session.last_intent:
        intent = UserIntent(**session.last_intent)
        session.conversation_history.append(ClarifyMessage(role="user", content=req.answer))
        intent = clarify_svc.apply_answer(session, intent, req.field, req.answer)
        session.last_intent = intent.model_dump()
        session.missing_fields = list(intent.missing_fields)
    else:
        intent = UserIntent(**(session.last_intent or {"raw_query": ""}))

    # Reload fresh from session
    intent = UserIntent(**session.last_intent) if session.last_intent else UserIntent(raw_query="")
    ready = not intent.missing_fields or intent.category is not None

    if ready:
        # Execute SERPAPI search + value engine
        try:
            serpapi = RealSERPAPIAdapter()
        except Exception as e:
            raise HTTPException(status_code=503, detail=f"SERPAPI not configured: {e}")

        search_svc = ProductSearchService(serpapi)
        try:
            products = search_svc.search(intent)
        except SERPAPIError as e:
            raise HTTPException(status_code=502, detail=f"Search failed: {e}")

        search_result = run_value_engine(products, intent)
        session.is_complete = True
        session_store.save(session)

        return {
            "session_id": session.session_id,
            "ready_to_search": True,
            "message_he": "מצוין! מצאתי תוצאות עבורך:",
            "message_en": "Great! Here are the results:",
            "intent_so_far": intent.model_dump(),
            "search_result": search_result.model_dump(),
            "conversation": [m.model_dump() for m in session.conversation_history],
        }

    # ── Get next question ─────────────────────────────────────────────────────
    question = clarify_svc.get_next_question(session, intent)
    if question:
        session.asked_questions.append(question["field"])
        msg = question["question_he"] if intent.language == "he" else question["question_en"]
        session.conversation_history.append(ClarifyMessage(role="assistant", content=msg))

    session_store.save(session)
    return clarify_svc.build_clarify_response(session, intent, question, False)


@router.delete("/{session_id}")
async def reset_session(session_id: str):
    session_store.delete(session_id)
    return {"deleted": session_id}
