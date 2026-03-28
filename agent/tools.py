"""
Enhanced Tools — Upgraded Capabilities
========================================
  calculator   — safe math evaluation
  python_exec  — sandboxed exec + numpy/matplotlib support
  web_search   — DuckDuckGo + real page content fetching
  web_scrape   — fully read a URL's content
  read_file    — read files from safe dirs
  system_info  — hardware info
  memory_search— search agent's own memory
"""

import ast
import sys
import io
import re
import platform
import tempfile
import os
from typing import Dict, Callable
from loguru import logger


# ── 1. Calculator ─────────────────────────────────────────────────
def calculator(expression: str) -> str:
    """Safe mathematical expression evaluator."""
    try:
        clean = expression.strip()
        allowed = set("0123456789+-*/().,** %^e.EjJ")
        # Replace ^ with ** for power
        clean = clean.replace("^", "**")
        if not all(c in allowed for c in clean.replace(" ", "")):
            return "[Calculator] Unsafe characters. Only math expressions allowed."

        tree = ast.parse(clean, mode="eval")
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id not in ("True", "False", "None", "e", "pi"):
                return f"[Calculator] Variable '{node.id}' not allowed."
            if isinstance(node, ast.Call):
                return "[Calculator] Function calls not allowed."

        result = eval(compile(tree, "<string>", "eval"))
        return f"Result: {result}"
    except ZeroDivisionError:
        return "[Calculator] Division by zero."
    except Exception as e:
        return f"[Calculator] Error: {e}"


# ── 2. Enhanced Python Exec ────────────────────────────────────────
def python_exec(code: str) -> str:
    """
    Sandboxed Python execution.
    Supports: numpy, math, statistics, json, datetime, itertools.
    Blocks: os, sys, subprocess, file operations, imports of dangerous modules.
    """
    BLOCKED = [
        "import os", "import sys", "import subprocess", "import socket",
        "__import__", "open(", "exec(", "eval(", "compile(",
        "globals(", "locals(", "__builtins__", "shutil", "pathlib.Path",
        "urllib.request", "__class__", "__bases__", "__subclasses__",
    ]
    for block in BLOCKED:
        if block in code:
            return f"[PythonExec] Blocked: '{block}' is not permitted."

    old_stdout = sys.stdout
    sys.stdout = buf = io.StringIO()

    try:
        import math, statistics, json, datetime, itertools, functools, collections

        safe_builtins = {
            "print": print, "len": len, "range": range, "enumerate": enumerate,
            "zip": zip, "map": map, "filter": filter, "sorted": sorted,
            "str": str, "int": int, "float": float, "bool": bool,
            "list": list, "dict": dict, "tuple": tuple, "set": set, "frozenset": frozenset,
            "sum": sum, "max": max, "min": min, "abs": abs, "round": round,
            "type": type, "isinstance": isinstance, "any": any, "all": all,
            "True": True, "False": False, "None": None,
            "math": math, "statistics": statistics, "json": json,
            "datetime": datetime, "itertools": itertools,
            "functools": functools, "collections": collections,
        }

        # Try importing numpy if available
        try:
            import numpy as np
            safe_builtins["np"] = np
            safe_builtins["numpy"] = np
        except ImportError:
            pass

        local_vars: dict = {}
        exec(code, {"__builtins__": safe_builtins}, local_vars)  # noqa: S102

        sys.stdout = old_stdout
        output = buf.getvalue()

        if not output and local_vars:
            # Return last assigned variable
            last_val = list(local_vars.values())[-1]
            return f"Output: {last_val}"

        return output.strip() if output else "[PythonExec] Executed (no output)"

    except Exception as e:
        sys.stdout = old_stdout
        return f"[PythonExec] Runtime error: {type(e).__name__}: {e}"


# ── 3. Enhanced Web Search ────────────────────────────────────────
def web_search(query: str) -> str:
    """
    Enhanced DuckDuckGo search — returns snippets + tries to fetch top page content.
    """
    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query.strip(), max_results=5))

        if not results:
            return "[Search] No results found."

        lines = [f"🔍 Search results for: **{query}**\n"]
        for i, r in enumerate(results[:3], 1):
            title = r.get("title", "No title")
            body  = r.get("body", "")[:300]
            href  = r.get("href", "")
            lines.append(f"{i}. **{title}**\n   {body}\n   🔗 {href}")

        summary = "\n\n".join(lines)

        # Try to get real content from first result
        if results and results[0].get("href"):
            page_content = web_scrape(results[0]["href"])
            if page_content and not page_content.startswith("["):
                summary += f"\n\n📄 **Top page content:**\n{page_content[:600]}"

        return summary

    except ImportError:
        return "[Search] duckduckgo-search not installed. Run: pip install duckduckgo-search"
    except Exception as e:
        return f"[Search] Error: {e}"


# ── 4. Web Scraper ────────────────────────────────────────────────
def web_scrape(url: str) -> str:
    """
    Fetch and extract clean text from a URL.
    """
    try:
        import requests
        from bs4 import BeautifulSoup

        url = url.strip()
        if not url.startswith("http"):
            url = "https://" + url

        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove scripts/styles
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)
        # Clean up excessive whitespace
        lines   = [l.strip() for l in text.splitlines() if l.strip()]
        content = "\n".join(lines)[:3000]

        return f"📄 Content from {url}:\n\n{content}"

    except ImportError:
        return "[WebScrape] beautifulsoup4 not installed. Run: pip install beautifulsoup4 requests"
    except Exception as e:
        return f"[WebScrape] Error fetching {url}: {e}"


# ── 5. Read File ──────────────────────────────────────────────────
def read_file(filepath: str) -> str:
    """Read a file from safe directories (data/, uploads/, training/data/)."""
    clean = filepath.strip().replace("\\", "/")
    safe  = ("data/", "uploads/", "training/data/")

    if not any(clean.startswith(p) for p in safe):
        return "[ReadFile] Access denied — only data/, uploads/, or training/data/."

    if not os.path.exists(filepath):
        return f"[ReadFile] File not found: {filepath}"

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(10000)
        n_lines = content.count("\n")
        return f"📄 {filepath} ({n_lines} lines):\n\n{content}"
    except Exception as e:
        return f"[ReadFile] Error: {e}"


# ── 6. System Info ────────────────────────────────────────────────
def system_info(_: str = "") -> str:
    """Return detailed hardware and system information."""
    try:
        import psutil
        import torch

        ram  = psutil.virtual_memory()
        disk = psutil.disk_usage(".")

        info = {
            "OS":           f"{platform.system()} {platform.release()}",
            "CPU":          platform.processor()[:60] or "Unknown",
            "CPU_Cores":    f"{psutil.cpu_count(logical=False)} physical / {psutil.cpu_count()} logical",
            "CPU_Usage":    f"{psutil.cpu_percent(interval=0.5)}%",
            "RAM_Total":    f"{ram.total / (1024**3):.1f} GB",
            "RAM_Used":     f"{ram.used / (1024**3):.1f} GB ({ram.percent}%)",
            "Disk_Free":    f"{disk.free / (1024**3):.1f} GB free",
            "GPU":          "Not available",
            "VRAM":         "N/A",
            "PyTorch":      torch.__version__,
            "CUDA":         torch.version.cuda or "Not available",
        }

        if torch.cuda.is_available():
            gpu = torch.cuda.get_device_properties(0)
            info["GPU"]           = gpu.name
            info["VRAM"]          = f"{gpu.total_memory / (1024**3):.1f} GB"
            info["CUDA_Version"]  = torch.version.cuda

        return "🖥️ System Information:\n" + "\n".join(f"  {k}: {v}" for k, v in info.items())

    except Exception as e:
        return f"OS: {platform.system()} | CPU: {platform.processor()} | Error: {e}"


# ── 7. Memory Search ─────────────────────────────────────────────
def memory_search(query: str) -> str:
    """Search the agent's own long-term memory for relevant past information."""
    try:
        from agent.memory import get_memory
        results = get_memory().retrieve(query, k=5)
        if not results:
            return "[Memory] No relevant memories found for this query."
        lines = [f"💾 Memory search for: '{query}'\n"]
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r[:250]}")
        return "\n\n".join(lines)
    except Exception as e:
        return f"[Memory] Error: {e}"


# ═══════════════════════════════════════════════════════════════════
# TOOL REGISTRY
# ═══════════════════════════════════════════════════════════════════

TOOLS: Dict[str, Callable] = {
    "calculator":    calculator,
    "python_exec":   python_exec,
    "web_search":    web_search,
    "web_scrape":    web_scrape,
    "read_file":     read_file,
    "system_info":   system_info,
    "memory_search": memory_search,
}

TOOLS_DESCRIPTION = """
Available tools (use EXACTLY this format):
  ACTION: calculator(<math expression>)    — e.g. "25 * 4 + sqrt(100)"
  ACTION: python_exec(<python code>)       — runs safe Python (numpy available)
  ACTION: web_search(<query>)              — search internet + fetch top page
  ACTION: web_scrape(<url>)               — fetch full content from a URL
  ACTION: read_file(<data/filename>)       — read file from data/ or uploads/
  ACTION: system_info()                    — hardware stats
  ACTION: memory_search(<query>)           — search past conversation memory
""".strip()


def run_tool(tool_name: str, args: str) -> str:
    """Execute a named tool with arguments."""
    tool_name = tool_name.strip().lower()
    if tool_name not in TOOLS:
        return f"[Tools] Unknown: '{tool_name}'. Available: {', '.join(TOOLS.keys())}"
    logger.info(f"[TOOL] {tool_name}({str(args)[:80]})")
    result = TOOLS[tool_name](args.strip())
    logger.info(f"[TOOL] → {str(result)[:100]}")
    return result
