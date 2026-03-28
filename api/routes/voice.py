"""
Voice API Route — Speech-to-Text
==================================
POST /api/voice   — upload audio, get transcription
GET  /api/voice/models — list Whisper models
"""

import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, UploadFile, HTTPException
from loguru import logger

from agent.multimodal import transcribe_audio

router = APIRouter()

ALLOWED_AUDIO = {".mp3", ".mp4", ".wav", ".m4a", ".webm", ".ogg", ".flac"}
MAX_SIZE_MB   = 25


@router.post("/voice")
async def transcribe_voice(file: UploadFile = File(...)):
    """
    Transcribe an audio file using Whisper.
    Accepts: mp3, wav, m4a, webm, ogg, flac (max 25MB).
    Returns the transcribed text.
    """
    # Validate extension
    suffix = Path(file.filename or "audio.webm").suffix.lower() or ".webm"
    if suffix not in ALLOWED_AUDIO:
        raise HTTPException(status_code=400, detail=f"Unsupported audio format: {suffix}. Use: {ALLOWED_AUDIO}")

    # Read content
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)

    if size_mb > MAX_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"File too large ({size_mb:.1f}MB). Max: {MAX_SIZE_MB}MB")

    logger.info(f"[VOICE] Transcribing {file.filename} ({size_mb:.2f}MB)")

    # Save to temp file
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        text = transcribe_audio(tmp_path)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

    if not text or text.startswith("[") or "not installed" in text.lower():
        raise HTTPException(
            status_code=503,
            detail="Whisper not available. Install with: pip install openai-whisper"
        )

    logger.success(f"[VOICE] Transcribed: {text[:80]}")
    return {
        "text":     text,
        "duration": round(size_mb * 0.6, 1),  # rough estimate
        "success":  True,
    }


@router.get("/voice/models")
def list_whisper_models():
    """List available Whisper model sizes."""
    return {
        "models": ["tiny", "base", "small", "medium", "large"],
        "recommended_for_4gb_gpu": "base",
        "current": "base",
        "note": "Larger models are more accurate but need more VRAM"
    }
