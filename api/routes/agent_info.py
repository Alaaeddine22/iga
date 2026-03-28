"""
Agent Info Route
=================
GET /api/agent/info  — model info, hardware, available tools
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/agent/info")
def agent_info():
    """Return information about the running agent."""
    try:
        from agent.brain import get_brain
        from agent.tools import TOOLS
        brain = get_brain()
        return {
            "brain":    brain.get_info(),
            "tools":    list(TOOLS.keys()),
            "version":  "2.0.0",
            "features": ["memory", "tools", "planning", "react_loop", "security",
                         "reasoning", "continual_learning", "goals", "self_reflection", "knowledge_transfer"],
        }
    except Exception as e:
        return {"brain": {"mode": "loading", "device": "cpu", "model": "loading…"}, "tools": [], "error": str(e)}
