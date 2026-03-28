"""
Upload API Routes — Files & Images
=====================================
POST /api/upload/image   — analyze image with CLIP
POST /api/upload/file    — read and process text/PDF file
GET  /api/upload/list    — list uploaded files
"""

import os
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from loguru import logger

from agent.multimodal import describe_image, process_media

router = APIRouter()

UPLOAD_DIR      = "uploads"
ALLOWED_IMAGES  = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}
ALLOWED_TEXT    = {".txt", ".md", ".py", ".js", ".json", ".csv", ".log", ".yaml", ".yml"}
MAX_SIZE_MB     = 10

os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload/image")
async def analyze_image(
    file: UploadFile = File(...),
    analyze_with_agent: Optional[bool] = Form(False),
):
    """
    Upload an image and get a CLIP-based description + optional agent analysis.
    """
    suffix = Path(file.filename or "image.png").suffix.lower()
    if suffix not in ALLOWED_IMAGES:
        raise HTTPException(400, f"Unsupported image format: {suffix}")

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_SIZE_MB:
        raise HTTPException(413, f"File too large ({size_mb:.1f}MB). Max: {MAX_SIZE_MB}MB")

    # Save permanently
    save_path = os.path.join(UPLOAD_DIR, file.filename or f"image{suffix}")
    with open(save_path, "wb") as f:
        f.write(content)

    logger.info(f"[UPLOAD] Image received: {file.filename} ({size_mb:.2f}MB)")

    # CLIP analysis
    description = describe_image(save_path)

    # Optionally: agent processes the description
    agent_analysis = None
    if analyze_with_agent:
        from agent.orchestrator import get_orchestrator
        result = get_orchestrator().run(f"Analyze this image description and give insights: {description}")
        agent_analysis = result["response"]

    return {
        "filename":       file.filename,
        "description":    description,
        "agent_analysis": agent_analysis,
        "saved_to":       save_path,
        "size_mb":        round(size_mb, 3),
    }


@router.post("/upload/file")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload a text/code file and have the agent read and analyze it.
    """
    suffix = Path(file.filename or "file.txt").suffix.lower()

    content_bytes = await file.read()
    size_mb = len(content_bytes) / (1024 * 1024)
    if size_mb > MAX_SIZE_MB:
        raise HTTPException(413, f"File too large. Max: {MAX_SIZE_MB}MB")

    # Decode text
    try:
        text_content = content_bytes.decode("utf-8", errors="replace")
    except Exception:
        raise HTTPException(400, "Could not decode file as text")

    # Save
    save_path = os.path.join(UPLOAD_DIR, file.filename or "upload.txt")
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(text_content)

    # Agent reads it
    preview = text_content[:2000]
    from agent.orchestrator import get_orchestrator
    result = get_orchestrator().run(
        f"I've uploaded a file called '{file.filename}'. Here's the content:\n\n{preview}\n\nPlease analyze and summarize it."
    )

    return {
        "filename":       file.filename,
        "lines":          text_content.count("\n"),
        "chars":          len(text_content),
        "preview":        preview[:500],
        "agent_analysis": result["response"],
        "saved_to":       save_path,
    }


@router.get("/upload/list")
def list_uploads():
    """List all uploaded files."""
    files = []
    for f in Path(UPLOAD_DIR).iterdir():
        if f.is_file():
            files.append({
                "name":     f.name,
                "size_mb":  round(f.stat().st_size / (1024*1024), 3),
                "type":     f.suffix,
            })
    return {"files": files, "count": len(files)}
