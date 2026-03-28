"""
AGI Characteristic #4 & #8 — Planning + Goal-Oriented Behavior
===============================================================
Hierarchical goal management:
  - Long-term goals persist across sessions
  - Short-term sub-goals per task
  - Progress tracking (0→100%)
  - Dynamic replanning when stuck
  - Goal detection from natural language
"""

import os
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional, Any
from loguru import logger

GOALS_FILE = "data/goals.json"


class Goal:
    def __init__(self, description: str, parent_id: str = None, priority: int = 2):
        self.id          = str(uuid.uuid4())[:8]
        self.description = description
        self.parent_id   = parent_id
        self.priority    = priority           # 1=critical 2=normal 3=low
        self.status      = "active"           # active | completed | failed | paused
        self.sub_goals:  List[str] = []
        self.progress    = 0                  # 0–100
        self.created_at  = datetime.now().isoformat()
        self.updated_at  = self.created_at
        self.notes:      List[str] = []
        self.tags:       List[str] = []

    def to_dict(self) -> Dict:
        return self.__dict__

    @classmethod
    def from_dict(cls, d: Dict) -> "Goal":
        g = cls.__new__(cls)
        g.__dict__.update(d)
        return g


class GoalManager:
    """Hierarchical goal tracker with persistence."""

    def __init__(self):
        os.makedirs("data", exist_ok=True)
        self.goals: Dict[str, Goal] = {}
        self._load()
        logger.info(f"[GOALS] {len(self.goals)} goals loaded")

    # ── Persistence ───────────────────────────────────────────────
    def _load(self):
        if os.path.exists(GOALS_FILE):
            try:
                with open(GOALS_FILE) as f:
                    raw = json.load(f)
                self.goals = {gid: Goal.from_dict(gd) for gid, gd in raw.items()}
            except Exception:
                self.goals = {}

    def _save(self):
        with open(GOALS_FILE, "w") as f:
            json.dump({gid: g.to_dict() for gid, g in self.goals.items()}, f, indent=2)

    # ── CRUD ──────────────────────────────────────────────────────
    def add(self, description: str, parent_id: str = None, priority: int = 2, tags: List[str] = None) -> Goal:
        goal = Goal(description, parent_id, priority)
        goal.tags = tags or []
        self.goals[goal.id] = goal

        if parent_id and parent_id in self.goals:
            self.goals[parent_id].sub_goals.append(goal.id)

        self._save()
        logger.info(f"[GOALS] Added: [{goal.id}] {description[:50]}")
        return goal

    def update_progress(self, goal_id: str, progress: int, note: str = "") -> bool:
        if goal_id not in self.goals:
            return False
        g = self.goals[goal_id]
        g.progress    = max(0, min(100, progress))
        g.updated_at  = datetime.now().isoformat()
        if note:
            g.notes.append(f"[{datetime.now().strftime('%H:%M')}] {note}")
        if g.progress >= 100:
            g.status = "completed"
            logger.success(f"[GOALS] ✅ Completed: {g.description[:50]}")
        self._save()
        return True

    def complete(self, goal_id: str):
        self.update_progress(goal_id, 100)

    def delete(self, goal_id: str) -> bool:
        if goal_id in self.goals:
            del self.goals[goal_id]
            self._save()
            return True
        return False

    # ── Queries ───────────────────────────────────────────────────
    def get_active(self) -> List[Goal]:
        return sorted(
            [g for g in self.goals.values() if g.status == "active"],
            key=lambda g: g.priority,
        )

    def detect_in_input(self, text: str) -> Optional[str]:
        """Extract a goal statement from natural language."""
        triggers = [
            "i want to", "my goal is", "i need to", "i am trying to",
            "i plan to", "i would like to", "help me", "i'm working on",
        ]
        t = text.lower()
        for trigger in triggers:
            if trigger in t:
                idx = t.index(trigger)
                return text[idx:][:150]
        return None

    def get_context_summary(self) -> str:
        """Format active goals for injection into agent context."""
        active = self.get_active()
        if not active:
            return "No active long-term goals."
        lines = ["🎯 Active Goals:"]
        for g in active[:3]:
            bar   = "█" * (g.progress // 10) + "░" * (10 - g.progress // 10)
            lines.append(f"  [{g.id}] {g.description[:60]} [{bar}] {g.progress}%")
        return "\n".join(lines)

    # ── Stats ─────────────────────────────────────────────────────
    def get_stats(self) -> Dict:
        all_g = list(self.goals.values())
        return {
            "total":     len(all_g),
            "active":    sum(1 for g in all_g if g.status == "active"),
            "completed": sum(1 for g in all_g if g.status == "completed"),
            "goals":     [
                {"id": g.id, "description": g.description, "progress": g.progress,
                 "status": g.status, "priority": g.priority}
                for g in all_g[-10:]
            ],
        }


# ── Singleton ─────────────────────────────────────────────────────
_gm: GoalManager | None = None


def get_goal_manager() -> GoalManager:
    global _gm
    if _gm is None:
        _gm = GoalManager()
    return _gm
