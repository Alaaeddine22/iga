"""
Agent Planner — Task Decomposition
=====================================
Breaks complex tasks into ordered, executable steps.
Uses chain-of-thought prompting to the Brain.
"""

import re
from typing import List, Dict
from loguru import logger


# Keywords that indicate a complex, multi-step task
COMPLEX_KEYWORDS = [
    "build", "create", "analyze", "research", "explain in detail",
    "compare", "generate", "write a", "make a", "develop", "design",
    "implement", "plan", "calculate step", "walk me through",
    "how do i", "step by step",
]


class Planner:
    """Decomposes complex goals into atomic executable steps."""

    def __init__(self):
        # Lazy load brain to avoid circular imports
        self._brain = None

    @property
    def brain(self):
        if self._brain is None:
            from agent.brain import get_brain
            self._brain = get_brain()
        return self._brain

    def is_complex(self, task: str) -> bool:
        """Heuristic: does this task need multi-step planning?"""
        task_lower = task.lower()
        word_count = len(task.split())
        has_keywords = any(kw in task_lower for kw in COMPLEX_KEYWORDS)
        return has_keywords or word_count > 20

    def plan(self, task: str, context: str = "") -> List[Dict]:
        """
        Return an ordered list of plan steps.
        Each step: {"step": int, "action": str, "status": "pending"}
        """
        logger.info(f"[PLANNER] Planning task: {task[:60]}...")

        prompt = (
            f"You are a task planner for an AI agent. Given the user's task, "
            f"create a clear numbered list of steps to complete it.\n\n"
            f"Context: {context}\n\n"
            f"Task: {task}\n\n"
            f"Write exactly 3-5 numbered steps (1. 2. 3. etc). "
            f"Be specific and actionable. Each step should be one sentence.\n\n"
            f"Steps:"
        )

        response = self.brain.generate(prompt, max_tokens=200)
        steps = self._parse_steps(response)

        logger.info(f"[PLANNER] Created {len(steps)} steps")
        return steps

    def _parse_steps(self, text: str) -> List[Dict]:
        """Extract numbered steps from generated text."""
        steps = []
        for line in text.strip().split("\n"):
            line = line.strip()
            match = re.match(r"^(\d+)[\.)\-]\s*(.+)", line)
            if match:
                steps.append({
                    "step": int(match.group(1)),
                    "action": match.group(2).strip(),
                    "status": "pending",
                })

        # Fallback if parsing fails
        if not steps:
            steps = [{"step": 1, "action": text[:200].strip(), "status": "pending"}]

        return steps


# ── Singleton ─────────────────────────────────────────────────────────────────
_planner: Planner | None = None


def get_planner() -> Planner:
    global _planner
    if _planner is None:
        _planner = Planner()
    return _planner
