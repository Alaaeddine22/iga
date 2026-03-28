"""
Memory Management Routes
=========================
GET    /api/memory/stats  — view memory statistics
DELETE /api/memory        — clear all memory
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/memory/stats")
def memory_stats():
    from agent.memory import get_memory
    mem = get_memory()
    stats = mem.get_stats()
    return {**stats, "description": {"short_term_count": "RAM buffer", "long_term_count": "FAISS DB", "episodic_count": "Episodes"}}


@router.delete("/memory")
def clear_memory():
    from agent.memory import get_memory
    get_memory().clear()
    return {"message": "All memory cleared.", "status": "ok"}
