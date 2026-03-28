"""
AGI Characteristic #2 & #10 — Continual Learning + Efficiency
==============================================================
Learns from interactions WITHOUT retraining:
  - Records successful strategies in real-time
  - Retrieves similar past patterns → avoids repeating mistakes
  - Few-shot: learns from small number of examples
  - No catastrophic forgetting (isolated memory per domain)
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from loguru import logger

PATTERNS_FILE = "data/learned_patterns.json"
MAX_PATTERNS  = 2000


class ContinualLearner:
    """Online learning system — improves with every interaction."""

    def __init__(self):
        os.makedirs("data", exist_ok=True)
        self.patterns: List[Dict] = self._load()
        logger.info(f"[LEARN] {len(self.patterns)} patterns loaded")

    # ── Persistence ───────────────────────────────────────────────
    def _load(self) -> List[Dict]:
        if os.path.exists(PATTERNS_FILE):
            try:
                with open(PATTERNS_FILE) as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _save(self):
        with open(PATTERNS_FILE, "w") as f:
            json.dump(self.patterns[-MAX_PATTERNS:], f, indent=2)

    # ── Learning ──────────────────────────────────────────────────
    def record(
        self,
        user_input: str,
        response: str,
        tool_used: Optional[str],
        strategy: str,
        quality: float = 0.7,
        domain: str = "general",
    ):
        """Record a completed interaction as a learned pattern."""
        pattern = {
            "input_type":   self._classify(user_input),
            "domain":       domain,
            "strategy":     strategy,
            "tool_used":    tool_used,
            "quality":      quality,
            "input_sample": user_input[:120],
            "response_len": len(response),
            "timestamp":    datetime.now().isoformat(),
        }
        self.patterns.append(pattern)

        # Persist every 10 interactions
        if len(self.patterns) % 10 == 0:
            self._save()

        logger.debug(f"[LEARN] Recorded: type={pattern['input_type']} strategy={strategy} quality={quality:.2f}")

    # ── Recall ────────────────────────────────────────────────────
    def recall_best_strategy(self, user_input: str, domain: str = "general") -> Optional[str]:
        """
        Retrieve the highest-quality strategy for a similar past input.
        This is the 'efficiency' AGI characteristic — learn from few examples.
        """
        input_type = self._classify(user_input)

        # Filter by same type AND domain
        candidates = [
            p for p in self.patterns
            if p.get("input_type") == input_type
            and (p.get("domain") == domain or p.get("domain") == "general")
        ]

        if not candidates:
            return None

        # Pick highest quality pattern
        best = max(candidates, key=lambda p: p.get("quality", 0))
        logger.info(f"[LEARN] Recalled strategy='{best['strategy']}' quality={best['quality']:.2f}")
        return best["strategy"]

    def get_few_shot_examples(self, user_input: str, n: int = 2) -> List[Dict]:
        """Return n similar past interactions as few-shot context."""
        input_type = self._classify(user_input)
        matches = [p for p in self.patterns if p.get("input_type") == input_type]
        # Return most recent high-quality examples
        ranked = sorted(matches, key=lambda p: p.get("quality", 0), reverse=True)
        return ranked[:n]

    # ── Classification ────────────────────────────────────────────
    def _classify(self, text: str) -> str:
        """Map input to a category for pattern matching."""
        t = text.lower()
        if any(k in t for k in ["calculate", "math", "solve", "+", "-", "*", "/"]):     return "math"
        if any(k in t for k in ["search", "find", "look up", "latest news"]):            return "search"
        if any(k in t for k in ["code", "python", "function", "write a program"]):       return "code"
        if any(k in t for k in ["explain", "what is", "how does", "define"]):            return "explanation"
        if any(k in t for k in ["plan", "steps", "how to", "guide", "roadmap"]):         return "planning"
        if any(k in t for k in ["analyze", "compare", "versus", "difference"]):          return "analysis"
        if any(k in t for k in ["why", "reason", "cause", "because", "logic"]):          return "reasoning"
        if any(k in t for k in ["secure", "hack", "vulnerability", "encrypt", "cyber"]):  return "security"
        return "general"

    # ── Stats ─────────────────────────────────────────────────────
    def get_stats(self) -> Dict:
        if not self.patterns:
            return {"total_patterns": 0, "domains": [], "avg_quality": 0}

        domains       = list(set(p.get("domain", "general") for p in self.patterns))
        tools_used    = list(set(p.get("tool_used") for p in self.patterns if p.get("tool_used")))
        avg_quality   = round(sum(p.get("quality", 0) for p in self.patterns) / len(self.patterns), 2)
        types         = {}
        for p in self.patterns:
            t = p.get("input_type", "general")
            types[t] = types.get(t, 0) + 1

        return {
            "total_patterns": len(self.patterns),
            "domains": domains,
            "tools_learned": tools_used,
            "avg_quality": avg_quality,
            "type_distribution": types,
        }


# ── Singleton ─────────────────────────────────────────────────────
_learner: ContinualLearner | None = None


def get_learner() -> ContinualLearner:
    global _learner
    if _learner is None:
        _learner = ContinualLearner()
    return _learner
