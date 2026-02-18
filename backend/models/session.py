from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid


class ClarifyMessage(BaseModel):
    role: str  # "assistant" | "user"
    content: str
    timestamp: str = ""

    def __init__(self, **data):
        if not data.get("timestamp"):
            data["timestamp"] = datetime.utcnow().isoformat()
        super().__init__(**data)


class UserSession(BaseModel):
    session_id: str
    created_at: str = ""
    last_active: str = ""
    last_intent: Optional[Dict[str, Any]] = None
    missing_fields: List[str] = []
    asked_questions: List[str] = []
    collected_answers: Dict[str, str] = {}
    conversation_history: List[ClarifyMessage] = []
    is_complete: bool = False

    def __init__(self, **data):
        now = datetime.utcnow().isoformat()
        if not data.get("created_at"):
            data["created_at"] = now
        if not data.get("last_active"):
            data["last_active"] = now
        super().__init__(**data)

    def touch(self):
        self.last_active = datetime.utcnow().isoformat()


# In-memory session store (replace with Redis in production)
class SessionStore:
    def __init__(self):
        self._sessions: Dict[str, UserSession] = {}

    def create(self) -> UserSession:
        sid = str(uuid.uuid4())
        session = UserSession(session_id=sid)
        self._sessions[sid] = session
        return session

    def get(self, session_id: str) -> Optional[UserSession]:
        return self._sessions.get(session_id)

    def get_or_create(self, session_id: Optional[str]) -> UserSession:
        if session_id and session_id in self._sessions:
            s = self._sessions[session_id]
            s.touch()
            return s
        return self.create()

    def save(self, session: UserSession):
        session.touch()
        self._sessions[session.session_id] = session

    def delete(self, session_id: str):
        self._sessions.pop(session_id, None)


# Singleton store instance
session_store = SessionStore()
