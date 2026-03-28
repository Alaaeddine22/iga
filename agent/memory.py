"""
Agent Memory System — Fast-Start Edition
==========================================
Three-tier memory:
  1. Short-term  — last N messages in RAM (instant, no deps)
  2. Long-term   — FAISS + sentence-transformers (loaded lazily)
  3. Episodic    — full session logs in JSON

Key design: server starts immediately. FAISS + embedder load in
background and upgrade memory silently when ready.
"""

import os
import json
import pickle
import threading
from datetime import datetime
from typing import List, Dict, Optional
from loguru import logger

# ── Config ─────────────────────────────────────────────────────────
_DATA_DIR      = os.getenv("DATA_DIR", "data")
_FAISS_PATH    = os.path.join(_DATA_DIR, "memory.faiss")
_TEXTS_PATH    = os.path.join(_DATA_DIR, "memory_texts.pkl")
_EPISODIC_PATH = os.path.join(_DATA_DIR, "episodic.json")
_EMBED_MODEL   = "all-MiniLM-L6-v2"
_EMBED_DIM     = 384
_MAX_SHORT     = 20


class Memory:
    """
    Unified memory that works immediately and upgrades to FAISS as
    sentence-transformers becomes available.
    """

    def __init__(self):
        os.makedirs(_DATA_DIR, exist_ok=True)
        self.short_term: List[Dict] = []
        self.episodic:   List[Dict] = []

        # FAISS state (loaded lazily)
        self.index        = None
        self.stored_texts: List[Dict] = []
        self.embedder     = None
        self._faiss_ready = False
        self._lock        = threading.Lock()

        # Load episodic immediately (pure JSON, no deps)
        self._load_episodic()

        # Start loading FAISS + embedder in background
        threading.Thread(target=self._load_heavy, daemon=True).start()
        logger.success("[MEMORY] Short-term memory ready instantly. FAISS loading in background…")

    # ── Heavy loading (background) ────────────────────────────────
    def _load_heavy(self):
        try:
            import numpy as np
            import faiss
            from sentence_transformers import SentenceTransformer

            logger.info("[MEMORY] Loading sentence-transformers…")
            embedder = SentenceTransformer(_EMBED_MODEL)

            # Load or create FAISS index
            if os.path.exists(_FAISS_PATH) and os.path.exists(_TEXTS_PATH):
                logger.info("[MEMORY] Loading FAISS index from disk…")
                index = faiss.read_index(_FAISS_PATH)
                with open(_TEXTS_PATH, "rb") as f:
                    stored_texts = pickle.load(f)
            else:
                logger.info("[MEMORY] Creating new FAISS index…")
                index = faiss.IndexFlatL2(_EMBED_DIM)
                stored_texts = []

            with self._lock:
                self.embedder     = embedder
                self.index        = index
                self.stored_texts = stored_texts
                self._faiss_ready = True

            logger.success(f"[MEMORY] FAISS ready — {index.ntotal} memories loaded ✅")
        except Exception as e:
            logger.warning(f"[MEMORY] FAISS unavailable: {e}. Using keyword search only.")

    def _save_faiss(self):
        try:
            import faiss
            faiss.write_index(self.index, _FAISS_PATH)
            with open(_TEXTS_PATH, "wb") as f:
                pickle.dump(self.stored_texts, f)
        except Exception:
            pass

    # ── Episodic ─────────────────────────────────────────────────
    def _load_episodic(self):
        try:
            if os.path.exists(_EPISODIC_PATH):
                with open(_EPISODIC_PATH) as f:
                    self.episodic = json.load(f)
        except Exception:
            self.episodic = []

    # ── Public API ────────────────────────────────────────────────
    def store(self, text: str, metadata: Dict = None):
        """Store in short-term immediately, long-term when FAISS ready."""
        entry = {
            "text":      text,
            "timestamp": datetime.now().isoformat(),
            "metadata":  metadata or {},
        }
        with self._lock:
            self.short_term.append(entry)
            if len(self.short_term) > _MAX_SHORT:
                self.short_term.pop(0)

            if self._faiss_ready and self.embedder:
                try:
                    import numpy as np
                    emb = self.embedder.encode([text], convert_to_numpy=True)
                    self.index.add(emb.astype(np.float32))
                    self.stored_texts.append(entry)
                    if len(self.stored_texts) % 5 == 0:
                        self._save_faiss()
                except Exception as e:
                    logger.debug(f"[MEMORY] FAISS store error: {e}")

    def retrieve(self, query: str, k: int = 3) -> List[str]:
        """
        Retrieve relevant memories.
        Uses FAISS if ready, otherwise falls back to keyword matching.
        """
        with self._lock:
            if self._faiss_ready and self.embedder and self.index and self.index.ntotal > 0:
                # FAISS semantic search
                try:
                    import numpy as np
                    k   = min(k, self.index.ntotal)
                    emb = self.embedder.encode([query], convert_to_numpy=True).astype(np.float32)
                    _, idxs = self.index.search(emb, k)
                    return [self.stored_texts[i]["text"] for i in idxs[0] if 0 <= i < len(self.stored_texts)]
                except Exception:
                    pass

            # Keyword fallback — search short_term
            q_words = set(query.lower().split())
            scored  = []
            for entry in self.short_term:
                words   = set(entry["text"].lower().split())
                overlap = len(q_words & words)
                if overlap:
                    scored.append((overlap, entry["text"]))
            scored.sort(reverse=True)
            return [t for _, t in scored[:k]]

    def get_short_term_context(self, n: int = 6) -> str:
        with self._lock:
            return "\n".join(m["text"] for m in self.short_term[-n:])

    def save_episode(self, session_id: str, messages: List[Dict], outcome: str):
        episode = {
            "session_id": session_id,
            "timestamp":  datetime.now().isoformat(),
            "messages":   messages,
            "outcome":    outcome,
        }
        self.episodic.append(episode)
        try:
            with open(_EPISODIC_PATH, "w") as f:
                json.dump(self.episodic, f, indent=2)
        except Exception:
            pass

    def get_stats(self) -> Dict:
        with self._lock:
            lt = self.index.ntotal if self._faiss_ready and self.index else 0
            return {
                "short_term_count": len(self.short_term),
                "long_term_count":  lt,
                "episodic_count":   len(self.episodic),
                "faiss_ready":      self._faiss_ready,
            }

    def clear(self):
        with self._lock:
            self.short_term   = []
            self.stored_texts = []
            self.episodic     = []
            if self._faiss_ready and self.index:
                try:
                    import faiss
                    self.index = faiss.IndexFlatL2(_EMBED_DIM)
                    self._save_faiss()
                except Exception:
                    pass
            try:
                with open(_EPISODIC_PATH, "w") as f:
                    json.dump([], f)
            except Exception:
                pass
        logger.warning("[MEMORY] All memory cleared")


# ── Singleton ──────────────────────────────────────────────────────
_memory: Optional[Memory] = None


def get_memory() -> Memory:
    global _memory
    if _memory is None:
        _memory = Memory()
    return _memory
