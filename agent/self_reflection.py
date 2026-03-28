"""
AGI Characteristic #9 — Self-Reflection / Meta-Cognition
=========================================================
The agent evaluates its own behaviour:
  - Scores response quality (0–1)
  - Detects factual errors and gaps
  - Identifies better strategies for next time
  - Feeds improvement notes back to the continual learner
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from loguru import logger

REFLECTION_LOG = "data/reflections.json"


class SelfReflection:
    """Meta-cognitive evaluator — thinks about its own thinking."""

    def __init__(self):
        os.makedirs("data", exist_ok=True)
        self.history: List[Dict] = self._load()
        self._brain = None
        logger.info(f"[REFLECT] {len(self.history)} past reflections loaded")

    # ── Persistence ───────────────────────────────────────────────
    def _load(self) -> List[Dict]:
        if os.path.exists(REFLECTION_LOG):
            try:
                with open(REFLECTION_LOG) as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save(self):
        with open(REFLECTION_LOG, "w") as f:
            json.dump(self.history[-500:], f, indent=2)

    @property
    def brain(self):
        if self._brain is None:
            from agent.brain import get_brain
            self._brain = get_brain()
        return self._brain

    # ── Core reflection ───────────────────────────────────────────
    def reflect(
        self,
        user_input: str,
        agent_response: str,
        tool_used: Optional[str] = None,
        context: str = "",
    ) -> Dict[str, Any]:
        """
        Evaluate the agent's own response.
        Returns {"quality", "verdict", "issues", "improvement", "should_revise"}
        """
        prompt = (
            f"You are an AI quality evaluator. Judge this response critically.\n\n"
            f"User asked: {user_input}\n"
            f"Tool used: {tool_used or 'none'}\n"
            f"Agent responded: {agent_response[:400]}\n\n"
            f"Rate each dimension (0–10):\n"
            f"  ACCURACY: Is the response factually correct?\n"
            f"  RELEVANCE: Does it truly answer the question?\n"
            f"  COMPLETENESS: Is important info missing?\n"
            f"  CLARITY: Is it clear and well-structured?\n\n"
            f"Then state:\n"
            f"  VERDICT: EXCELLENT / GOOD / ACCEPTABLE / POOR\n"
            f"  ISSUES: (list any problems)\n"
            f"  IMPROVEMENT: (what should change)\n\n"
            f"Evaluation:"
        )

        raw = self.brain.generate(prompt, max_tokens=300)
        result = self._parse(raw, user_input)

        # Record
        self.history.append({
            "timestamp":   datetime.now().isoformat(),
            "input":       user_input[:100],
            "verdict":     result["verdict"],
            "quality":     result["quality"],
            "tool_used":   tool_used,
        })
        if len(self.history) % 10 == 0:
            self._save()

        logger.debug(
            f"[REFLECT] verdict={result['verdict']} quality={result['quality']:.2f} "
            f"revise={result['should_revise']}"
        )
        return result

    def _parse(self, text: str, user_input: str) -> Dict:
        t = text.lower()

        # Verdict
        if "excellent" in t:
            verdict, quality = "EXCELLENT", 0.95
        elif "poor" in t or "needs_improvement" in t or "incorrect" in t:
            verdict, quality = "POOR", 0.35
        elif "acceptable" in t:
            verdict, quality = "ACCEPTABLE", 0.65
        else:
            verdict, quality = "GOOD", 0.80

        # Adjust by tone
        neg_words = ["missing", "wrong", "unclear", "incomplete", "error", "incorrect"]
        quality -= sum(0.05 for w in neg_words if w in t)
        quality = round(max(0.1, min(1.0, quality)), 2)

        # Issues
        issues = [
            line.strip()
            for line in text.split("\n")
            if any(kw in line.lower() for kw in ["issue", "problem", "missing", "error", "incorrect"])
        ][:3]

        # Improvement suggestion
        improvement = ""
        for line in text.split("\n"):
            if "improvement" in line.lower() or "should" in line.lower() or "better" in line.lower():
                improvement = line.strip()
                break

        return {
            "verdict":      verdict,
            "quality":      quality,
            "raw":          text,
            "issues":       issues,
            "improvement":  improvement,
            "should_revise": quality < 0.4,
            "input":        user_input,
        }

    # ── Aggregate stats ───────────────────────────────────────────
    def average_quality(self) -> float:
        if not self.history:
            return 0.0
        return round(sum(r.get("quality", 0.5) for r in self.history) / len(self.history), 2)

    def get_stats(self) -> Dict:
        verdicts = [r.get("verdict", "GOOD") for r in self.history]
        return {
            "total":             len(self.history),
            "average_quality":   self.average_quality(),
            "excellent":         verdicts.count("EXCELLENT"),
            "good":              verdicts.count("GOOD"),
            "acceptable":        verdicts.count("ACCEPTABLE"),
            "poor":              verdicts.count("POOR"),
            "last_verdict":      verdicts[-1] if verdicts else "N/A",
        }


# ── Singleton ─────────────────────────────────────────────────────
_reflection: SelfReflection | None = None


def get_reflection() -> SelfReflection:
    global _reflection
    if _reflection is None:
        _reflection = SelfReflection()
    return _reflection
