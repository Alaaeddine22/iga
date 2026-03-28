"""
FastAPI Application — AGI Agent System
========================================
Endpoints:
  POST /api/chat        — send a message
  GET  /api/chat        — quick test (GET with ?q=)
  GET  /api/memory/stats
  DELETE /api/memory
  GET  /api/agent/info
  GET  /health
"""

import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

# ── App lifecycle ─────────────────────────────────────────────────────────────
import threading

_ready  = False
_status = "starting"

def _load_agent_in_background():
    """Download + load models in background — server binds immediately."""
    global _ready, _status
    try:
        _status = "loading_memory"
        logger.info("[STARTUP] Loading memory module…")
        from agent.memory import get_memory
        get_memory()

        _status = "loading_brain"
        logger.info("[STARTUP] Loading brain (may download model)…")
        from agent.brain import get_brain
        get_brain()

        _status = "loading_agent"
        logger.info("[STARTUP] Initialising full orchestrator…")
        from agent.orchestrator import get_orchestrator
        get_orchestrator()

        _ready  = True
        _status = "ready"
        logger.success("✅  Agent fully loaded — ready for requests!")
    except Exception as e:
        _status = f"error: {e}"
        logger.error(f"[STARTUP] {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 60)
    logger.info("🧠  AGI Agent System v2.0 — Binding port…")
    logger.info("=" * 60)
    threading.Thread(target=_load_agent_in_background, daemon=True).start()
    logger.success("🚀  API live at http://localhost:8000  (model loading in background)")
    yield
    logger.info("👋  Shutdown.")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AGI Agent API",
    description="Multi-Modal AI Agent with Memory, Tools, and Planning",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL, "http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Request timing middleware ─────────────────────────────────────────────────
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    t0 = time.time()
    response = await call_next(request)
    elapsed = round((time.time() - t0) * 1000, 1)
    response.headers["X-Process-Time-MS"] = str(elapsed)
    logger.debug(f"{request.method} {request.url.path} → {response.status_code} ({elapsed}ms)")
    return response

# ── Routes ────────────────────────────────────────────────────────────────────
from api.routes import chat, memory, agent_info, goals, voice, upload, auth  # noqa: E402

app.include_router(chat.router,       prefix="/api", tags=["Chat"])
app.include_router(memory.router,     prefix="/api", tags=["Memory"])
app.include_router(agent_info.router, prefix="/api", tags=["Agent"])
app.include_router(goals.router,      prefix="/api", tags=["Goals & AGI"])
app.include_router(voice.router,      prefix="/api", tags=["Voice"])
app.include_router(upload.router,     prefix="/api", tags=["Upload"])
app.include_router(auth.router,       prefix="/api", tags=["Auth"])


# ── Root / Health ─────────────────────────────────────────────────────────────
@app.get("/", tags=["System"])
def root():
    return {
        "name": "AGI Agent System",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health():
    return {"status": "healthy", "model_ready": _ready, "timestamp": time.time()}


@app.get("/api/status", tags=["System"])
def api_status():
    """Returns whether the AI model has fully loaded yet."""
    messages = {
        "starting":       "Server starting…",
        "loading_memory": "⏳ Loading memory (FAISS)…",
        "loading_brain":  "⏳ Downloading/loading LLM model… (this takes 1-3 min on first run)",
        "loading_agent":  "⏳ Initialising agent modules…",
        "ready":          "✅ Agent fully ready!",
    }
    return {
        "ready":   _ready,
        "phase":   _status,
        "message": messages.get(_status, _status),
    }


# ── Exception handler ─────────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled error on {request.url}: {exc}")
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=os.getenv("DEBUG", "true").lower() == "true",
        log_level="info",
    )
