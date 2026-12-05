"""Tester chat endpoint backed by the triage agent."""

from fastapi import APIRouter, Depends

from app.agents.triage_agent import run_triage
from app.models import ChatRequest, ChatResponse
from app.security import require_role


router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, tester: dict = Depends(require_role("tester"))) -> ChatResponse:
    """Process one tester message in a persistent triage session."""

    result = run_triage(tester["_id"], payload.session_id, payload.message)
    return ChatResponse(**result)
