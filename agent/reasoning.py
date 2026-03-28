"""
AGI Characteristic #3 — Causal Reasoning & Logic
==================================================
Implements structured chain-of-thought reasoning:
  - Causal inference chains (If X → then Y because Z)
  - Multi-step logical deduction
  - Hypothesis formation and testing
  - Contradiction detection
"""

import re
from typing import Dict, Any, List
from loguru import logger


# Trigger words that indicate reasoning is needed
REASONING_TRIGGERS = [
    "why", "how does", "explain why", "what causes", "because of",
    "prove", "analyze", "compare", "if ", "reason", "logic",
    "deduce", "infer", "conclude", "therefore", "what would happen",
    "is it true", "can you verify", "what follows", "given that",
]


class CausalReasoning:
    """Structured causal chain-of-thought engine."""

    def __init__(self):
        self._brain = None

    @property
    def brain(self):
        if self._brain is None:
            from agent.brain import get_brain
            self._brain = get_brain()
        return self._brain

    # ── Core reasoning ────────────────────────────────────────────
    def reason(self, question: str, context: str = "") -> Dict[str, Any]:
        """
        Apply causal chain-of-thought reasoning.
        Returns: {"conclusion", "confidence", "trace", "method"}
        """
        logger.info(f"[REASON] Applying causal reasoning to: {question[:60]}")

        prompt = (
            f"You are a rigorous logical reasoning engine. Apply causal chain-of-thought.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            f"Follow these steps EXACTLY:\n"
            f"STEP 1 — IDENTIFY: What is the core question?\n"
            f"STEP 2 — FACTS: List 2-3 known facts relevant to this.\n"
            f"STEP 3 — CAUSAL CHAIN: Apply 'If A then B because C' logic.\n"
            f"STEP 4 — DEDUCE: What must follow logically?\n"
            f"STEP 5 — CHECK: Are there contradictions?\n"
            f"CONCLUSION: State the final answer with confidence (Low/Medium/High).\n\n"
            f"Reasoning:"
        )

        trace = self.brain.generate(prompt, max_tokens=400)
        result = self._parse(trace, question)
        logger.debug(f"[REASON] Confidence: {result['confidence']:.2f} | Verdict: {result['verdict']}")
        return result

    def _parse(self, text: str, question: str) -> Dict:
        conclusion = text.strip()
        # Try to extract the CONCLUSION line
        for line in text.split("\n"):
            if "conclusion" in line.lower() or "therefore" in line.lower():
                conclusion = line.strip()
                break

        confidence = self._score_confidence(text)
        verdict = "HIGH" if confidence > 0.75 else "MEDIUM" if confidence > 0.45 else "LOW"

        return {
            "question": question,
            "trace": text,
            "conclusion": conclusion,
            "confidence": confidence,
            "verdict": verdict,
            "method": "causal_chain_of_thought",
        }

    def _score_confidence(self, text: str) -> float:
        t = text.lower()
        pos = sum(1 for w in ["clearly", "definitely", "certain", "proven", "must"] if w in t)
        neg = sum(1 for w in ["maybe", "might", "uncertain", "unclear", "possibly", "error"] if w in t)
        return round(min(1.0, max(0.2, 0.65 + pos * 0.06 - neg * 0.08)), 2)

    # ── Multi-step deduction ──────────────────────────────────────
    def multi_step_deduce(self, premises: List[str], goal: str) -> str:
        """Formal multi-step deductive reasoning from premises to goal."""
        joined = "\n".join(f"  P{i+1}: {p}" for i, p in enumerate(premises))
        prompt = (
            f"Given these premises:\n{joined}\n\n"
            f"Prove or derive: {goal}\n\n"
            f"Show each deductive step clearly (Step 1 → Step 2 → ...):"
        )
        return self.brain.generate(prompt, max_tokens=300)

    # ── Utility ───────────────────────────────────────────────────
    def needs_reasoning(self, question: str) -> bool:
        """Heuristic: does this input need structured reasoning?"""
        q = question.lower()
        return any(kw in q for kw in REASONING_TRIGGERS) or len(question.split()) > 25


# ── Singleton ─────────────────────────────────────────────────────
_reasoner: CausalReasoning | None = None


def get_reasoner() -> CausalReasoning:
    global _reasoner
    if _reasoner is None:
        _reasoner = CausalReasoning()
    return _reasoner
