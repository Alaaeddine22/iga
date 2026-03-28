"""
Goals API Routes
================
POST   /api/goals           — add a goal
GET    /api/goals           — list all goals
PATCH  /api/goals/{id}      — update progress
DELETE /api/goals/{id}      — remove goal
GET    /api/goals/stats     — summary stats
GET    /api/agi/status      — live status of all 10 AGI characteristics
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


# ── Goals ─────────────────────────────────────────────────────────
class GoalCreate(BaseModel):
    description: str
    priority: Optional[int] = 2
    tags: Optional[list] = []


class GoalUpdate(BaseModel):
    progress: int
    note: Optional[str] = ""


@router.post("/goals")
def add_goal(body: GoalCreate):
    from agent.goal_manager import get_goal_manager
    gm   = get_goal_manager()
    goal = gm.add(body.description, priority=body.priority, tags=body.tags)
    return {"id": goal.id, "description": goal.description, "status": "created"}


@router.get("/goals")
def list_goals():
    from agent.goal_manager import get_goal_manager
    return get_goal_manager().get_stats()


@router.patch("/goals/{goal_id}")
def update_goal(goal_id: str, body: GoalUpdate):
    from agent.goal_manager import get_goal_manager
    gm = get_goal_manager()
    ok = gm.update_progress(goal_id, body.progress, body.note)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")
    return {"updated": True, "progress": body.progress}


@router.delete("/goals/{goal_id}")
def delete_goal(goal_id: str):
    from agent.goal_manager import get_goal_manager
    gm = get_goal_manager()
    ok = gm.delete(goal_id)
    if not ok:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")
    return {"deleted": True}


# ── AGI Status ────────────────────────────────────────────────────
@router.get("/agi/status")
def agi_status():
    try:
        from agent.orchestrator import get_orchestrator
        return get_orchestrator().get_agi_status()
    except Exception:
        # Return default structure while model loads
        chars = ["generalization","continual_learning","causal_reasoning","planning",
                 "memory","multi_modal","adaptability","goal_oriented","self_reflection","efficiency"]
        return {c: {"active": False, "detail": "loading…"} for c in chars}


@router.get("/agi/reflection/stats")
def reflection_stats():
    from agent.self_reflection import get_reflection
    return get_reflection().get_stats()


@router.get("/agi/learning/stats")
def learning_stats():
    from agent.continual_learner import get_learner
    return get_learner().get_stats()


@router.get("/agi/knowledge/stats")
def knowledge_stats():
    from agent.knowledge_transfer import get_knowledge_transfer
    return get_knowledge_transfer().get_stats()
