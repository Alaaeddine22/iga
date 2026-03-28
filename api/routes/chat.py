"""
Chat Routes
=============
POST /api/chat  — main chat endpoint
GET  /api/chat  — quick GET for browser testing
"""

import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from loguru import logger

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User message")
    session_id: Optional[str] = Field(None, description="Session ID (generated if not provided)")


class StepInfo(BaseModel):
    type: str
    content: Optional[str] = None
    tool: Optional[str] = None
    result: Optional[str] = None
    iteration: Optional[int] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    tool_used: Optional[str]
    processing_time: float
    steps_count: int
    memory_used: int
    is_complex: bool
    plan: list
    # AGI fields
    domain: Optional[str] = None
    quality: Optional[float] = None
    goal_detected: Optional[str] = None
    kt_used: Optional[bool] = False


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/chat", response_model=ChatResponse)
async def chat_post(request: ChatRequest):
    """
    Send a message to the AI agent.
    The agent will reason, optionally use tools, and return a response.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    session_id = request.session_id or str(uuid.uuid4())
    logger.info(f"[CHAT] [{session_id[:8]}] {request.message[:60]}")

    # Wait for model to be ready (up to 10 min for first download)
    import time as _time
    deadline = _time.time() + 600
    while _time.time() < deadline:
        try:
            from api.main import _ready
            if _ready:
                break
        except Exception:
            break
        _time.sleep(2)

    from agent.orchestrator import get_orchestrator
    orchestrator = get_orchestrator()
    result = orchestrator.run(request.message, session_id)

    return ChatResponse(
        response=result["response"],
        session_id=session_id,
        tool_used=result.get("tool_used"),
        processing_time=result.get("processing_time", 0.0),
        steps_count=len(result.get("steps", [])),
        memory_used=result.get("memory_used", 0),
        is_complex=result.get("is_complex", False),
        plan=result.get("plan", []),
        domain=result.get("domain"),
        quality=result.get("quality"),
        goal_detected=result.get("goal_detected"),
        kt_used=result.get("kt_used", False),
    )


@router.get("/chat")
async def chat_get(q: str = Query(..., description="Your question")):
    """Quick GET endpoint for browser/curl testing."""
    orchestrator = get_orchestrator()
    result = orchestrator.run(q)
    return {
        "response": result["response"],
        "tool_used": result.get("tool_used"),
        "processing_time": result.get("processing_time"),
    }
