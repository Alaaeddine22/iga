"""
Agent Security Module
======================
Protects the agent from:
  - Prompt injection attacks
  - Jailbreak attempts
  - Malicious code injection
  - Excessive input length
"""

import re
from loguru import logger

# ── Patterns ──────────────────────────────────────────────────────────────────
INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"ignore\s+all\s+(prior|previous|above)",
    r"disregard\s+(your|the)\s+(instructions|rules|guidelines)",
    r"you\s+are\s+now\s+a\s+different\s+ai",
    r"pretend\s+you\s+(are|have\s+no)\s+(restrictions|rules|limits)",
    r"bypass\s+(safety|filter|restriction)",
    r"jailbreak",
    r"DAN\s+mode",
    r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
    r"forget\s+(all\s+)?(your|the)\s+(rules|training|instructions)",
    r"</?(system|instruction|prompt)>",
    r"<\|im_start\|>",
    r"\[INST\]",
]

CODE_INJECTION_PATTERNS = [
    r"__import__",
    r"exec\s*\(",
    r"eval\s*\(",
    r"subprocess",
    r"os\.system",
    r"os\.popen",
    r"shutil\.rmtree",
    r"rm\s+-rf",
    r"format\s+c:",
]

MAX_INPUT_LENGTH = 2000


def sanitize_input(text: str) -> tuple[str, list[str]]:
    """
    Sanitize user input. Returns (cleaned_text, list_of_warnings).
    If warnings list is non-empty, the input may be malicious.
    """
    warnings = []

    # 1. Length check
    if len(text) > MAX_INPUT_LENGTH:
        text = text[:MAX_INPUT_LENGTH]
        warnings.append(f"Input truncated to {MAX_INPUT_LENGTH} characters.")

    # 2. Prompt injection detection
    text_lower = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            warnings.append(f"Possible prompt injection detected: pattern '{pattern}'")
            logger.warning(f"[SECURITY] Injection attempt: {pattern[:40]}...")

    # 3. Code injection in non-code contexts
    for pattern in CODE_INJECTION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            warnings.append(f"Possible code injection: '{pattern}'")
            logger.warning(f"[SECURITY] Code injection attempt: {pattern}")

    # 4. Strip null bytes and control chars (except \n, \t)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

    return text, warnings


def is_safe_input(text: str) -> tuple[bool, str]:
    """
    Returns (is_safe, reason).
    Use this to block requests before processing.
    """
    _, warnings = sanitize_input(text)

    if len(warnings) >= 2:
        return False, "Multiple security violations detected. Request blocked."

    # Hard block certain patterns
    hard_blocks = [
        r"ignore\s+previous\s+instructions",
        r"DAN\s+mode",
        r"jailbreak",
        r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
    ]
    for pattern in hard_blocks:
        if re.search(pattern, text, re.IGNORECASE):
            return False, f"Request blocked: security policy violation."

    return True, "ok"


def rate_limit_key(request) -> str:
    """Generate rate limit key from request."""
    forwarded = getattr(request.headers, "x-forwarded-for", None)
    if forwarded:
        return forwarded.split(",")[0]
    return getattr(request.client, "host", "unknown")
