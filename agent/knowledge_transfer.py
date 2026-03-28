"""
AGI Characteristic #1 & #7 — Generalization + Adaptability
============================================================
Cross-domain knowledge transfer:
  - Detects the knowledge domain of any input
  - Finds analogies between domains
  - Applies skills from one domain to another
  - Handles novel/unknown situations via domain bridging
"""

from typing import Dict, List, Optional, Tuple
from loguru import logger


# ── Domain → Related Domains Graph ────────────────────────────────
DOMAIN_GRAPH: Dict[str, List[str]] = {
    "mathematics":      ["programming", "physics", "economics", "machine_learning", "statistics"],
    "programming":      ["mathematics", "logic", "cybersecurity", "algorithms", "data_science"],
    "physics":          ["mathematics", "engineering", "chemistry", "electronics"],
    "language":         ["reasoning", "communication", "psychology", "philosophy"],
    "reasoning":        ["mathematics", "logic", "philosophy", "programming"],
    "biology":          ["chemistry", "medicine", "machine_learning"],
    "economics":        ["mathematics", "statistics", "psychology"],
    "history":          ["politics", "sociology", "geography"],
    "engineering":      ["mathematics", "physics", "programming"],
    "psychology":       ["neuroscience", "sociology", "medicine"],
    "cybersecurity":    ["programming", "networking", "cryptography", "mathematics"],
    "networking":       ["programming", "cybersecurity", "telecommunications"],
    "machine_learning": ["mathematics", "statistics", "programming", "data_science"],
    "data_science":     ["statistics", "mathematics", "programming", "machine_learning"],
    "philosophy":       ["logic", "ethics", "language", "reasoning"],
    "medicine":         ["biology", "chemistry", "data_science"],
}

# ── Analogies between domain pairs ────────────────────────────────
ANALOGIES: Dict[Tuple[str, str], str] = {
    ("mathematics", "programming"):    "Mathematical functions ↔ Code functions. Variables ↔ Parameters. Proof ↔ Unit test.",
    ("mathematics", "physics"):        "Equations describe physical laws. Calculus describes motion.",
    ("programming", "language"):       "Grammar rules ↔ Syntax rules. Meaning ↔ Semantics. Vocabulary ↔ API.",
    ("reasoning", "programming"):      "Logical deduction ↔ Conditional logic. Hypothesis ↔ Function call.",
    ("biology", "programming"):        "DNA replication ↔ Copying objects. Evolution ↔ Optimization. Cell ↔ Module.",
    ("cybersecurity", "mathematics"):  "Encryption ↔ Number theory. Hash functions ↔ One-way functions.",
    ("machine_learning", "statistics"):"Training ↔ Fitting. Overfitting ↔ Overparameterization. Loss ↔ Error.",
    ("machine_learning", "biology"):   "Neural networks ↔ Brains. Training ↔ Learning. Layers ↔ Cortex regions.",
    ("economics", "physics"):          "Supply/demand equilibrium ↔ Energy equilibrium. Market forces ↔ Physical forces.",
    ("philosophy", "programming"):     "Logic gates ↔ Boolean operators. Deductive proof ↔ Algorithm.",
    ("psychology", "machine_learning"):"Cognitive bias ↔ Model bias. Human learning ↔ Machine learning.",
    ("networking", "biology"):         "Routers ↔ Neurons. Packets ↔ Signals. Network ↔ Nervous system.",
}

# ── Domain Keywords ────────────────────────────────────────────────
DOMAIN_KEYWORDS: Dict[str, List[str]] = {
    "cybersecurity":    ["hack", "security", "vulnerability", "exploit", "cipher", "encrypt", "firewall", "malware", "attack", "breach", "siem"],
    "machine_learning": ["neural network", "train", "model", "dataset", "gradient", "loss", "epoch", "accuracy", "transformer", "embedding"],
    "mathematics":      ["equation", "integral", "derivative", "matrix", "vector", "calculate", "theorem", "algebra", "geometry", "proof"],
    "programming":      ["function", "variable", "loop", "algorithm", "code", "debug", "class", "api", "method", "compile", "runtime"],
    "physics":          ["force", "energy", "velocity", "quantum", "relativity", "thermodynamics", "particle", "wave"],
    "biology":          ["cell", "dna", "protein", "evolution", "organism", "gene", "neuron", "synapse"],
    "economics":        ["market", "price", "supply", "demand", "inflation", "investment", "gdp", "economy"],
    "language":         ["grammar", "syntax", "vocabulary", "translation", "linguistic", "nlp"],
    "data_science":     ["data", "visualization", "pandas", "analysis", "regression", "clustering", "insight"],
    "philosophy":       ["ethics", "logic", "consciousness", "existence", "epistemology", "metaphysics"],
    "networking":       ["tcp", "ip", "router", "packet", "dns", "bandwidth", "latency", "protocol"],
    "medicine":         ["diagnosis", "symptom", "treatment", "drug", "therapy", "patient", "clinical"],
    "reasoning":        ["why", "because", "therefore", "conclude", "infer", "deduce", "logic", "proof"],
}


class KnowledgeTransfer:
    """Cross-domain generalization and analogical reasoning engine."""

    def __init__(self):
        self._brain = None

    @property
    def brain(self):
        if self._brain is None:
            from agent.brain import get_brain
            self._brain = get_brain()
        return self._brain

    # ── Domain Detection ──────────────────────────────────────────
    def detect_domain(self, text: str) -> str:
        """Classify input text into its primary knowledge domain."""
        t = text.lower()
        scores: Dict[str, int] = {}
        for domain, keywords in DOMAIN_KEYWORDS.items():
            scores[domain] = sum(1 for kw in keywords if kw in t)

        best = max(scores, key=scores.get)
        return best if scores[best] > 0 else "general"

    def get_related(self, domain: str) -> List[str]:
        """Return domains related to the given one."""
        return DOMAIN_GRAPH.get(domain, [])

    def get_analogy(self, a: str, b: str) -> Optional[str]:
        """Find an analogy between two domains."""
        return ANALOGIES.get((a, b)) or ANALOGIES.get((b, a))

    # ── Cross-Domain Transfer ─────────────────────────────────────
    def transfer(self, question: str, source_domain: str, context: str = "") -> str:
        """
        Answer a question by drawing cross-domain analogies.
        This is the 'generalization' AGI characteristic.
        """
        related = self.get_related(source_domain)
        if not related:
            return ""

        # Build analogy context
        analogy_lines = []
        for rel in related[:3]:
            analogy = self.get_analogy(source_domain, rel)
            if analogy:
                analogy_lines.append(f"  {source_domain} ↔ {rel}: {analogy}")

        if not analogy_lines:
            return ""

        analogy_block = "\n".join(analogy_lines)
        prompt = (
            f"You are an expert in cross-domain reasoning.\n\n"
            f"The question is in the domain of: {source_domain}\n\n"
            f"Cross-domain analogies available:\n{analogy_block}\n\n"
            f"Context: {context}\n\n"
            f"Question: {question}\n\n"
            f"Use the analogies to give a richer, multi-domain answer that connects different fields:"
        )
        logger.info(f"[KT] Transferring from {source_domain} → {related[:2]}")
        return self.brain.generate(prompt, max_tokens=350)

    # ── Adaptability: Handle Unknown ──────────────────────────────
    def handle_unknown(self, question: str, context: str = "") -> str:
        """
        Handle a question from an unknown/novel domain.
        AGI Characteristic #7: Adaptability.
        """
        prompt = (
            f"You are an adaptive AI agent facing an unfamiliar question.\n"
            f"Context: {context}\n\n"
            f"Novel question: {question}\n\n"
            f"Strategy:\n"
            f"1. Identify the closest known domain\n"
            f"2. Break the question into components you do know\n"
            f"3. Apply first-principles reasoning\n"
            f"4. Be honest about uncertainty\n\n"
            f"Adaptive response:"
        )
        return self.brain.generate(prompt, max_tokens=300)

    # ── Stats ─────────────────────────────────────────────────────
    def get_stats(self) -> Dict:
        return {
            "domains_mapped":    len(DOMAIN_GRAPH),
            "analogies":         len(ANALOGIES),
            "total_connections": sum(len(v) for v in DOMAIN_GRAPH.values()),
        }


# ── Singleton ─────────────────────────────────────────────────────
_kt: KnowledgeTransfer | None = None


def get_knowledge_transfer() -> KnowledgeTransfer:
    global _kt
    if _kt is None:
        _kt = KnowledgeTransfer()
    return _kt
