"""
Multi-Modal Module
===================
Adds voice and image capabilities to the agent.

Voice: OpenAI Whisper — speech to text
Image: OpenCLIP — image understanding and captioning

Usage:
  from agent.multimodal import transcribe_audio, describe_image
"""

import os
from loguru import logger


# ── Audio (Whisper) ───────────────────────────────────────────
def transcribe_audio(audio_path: str) -> str:
    """
    Transcribe audio file to text using Whisper.
    Supports: mp3, mp4, wav, m4a, webm
    """
    try:
        import whisper

        logger.info(f"[WHISPER] Transcribing: {audio_path}")
        model = whisper.load_model("base")  # base model fits in 4GB VRAM
        result = model.transcribe(audio_path)
        text = result["text"].strip()
        logger.info(f"[WHISPER] Result: {text[:80]}")
        return text

    except ImportError:
        return "Whisper not installed. Run: pip install openai-whisper"
    except FileNotFoundError:
        return f"Audio file not found: {audio_path}"
    except Exception as e:
        return f"Transcription error: {str(e)}"


# ── Image (CLIP / OpenCLIP) ───────────────────────────────────
def describe_image(image_path: str, labels: list = None) -> str:
    """
    Classify/describe an image using OpenCLIP.
    Optionally pass candidate labels for zero-shot classification.
    """
    try:
        import open_clip
        import torch
        from PIL import Image

        logger.info(f"[CLIP] Processing image: {image_path}")

        # Default labels for zero-shot
        if labels is None:
            labels = [
                "a photo of a person", "a photo of nature", "a diagram or chart",
                "code or text on screen", "a building or architecture",
                "an animal", "food", "a car or vehicle", "technology or electronics",
                "abstract or artwork"
            ]

        device = "cuda" if torch.cuda.is_available() else "cpu"

        model, _, preprocess = open_clip.create_model_and_transforms(
            "ViT-B-32", pretrained="openai"
        )
        model = model.to(device)
        tokenizer = open_clip.get_tokenizer("ViT-B-32")

        image = preprocess(Image.open(image_path)).unsqueeze(0).to(device)
        text  = tokenizer(labels).to(device)

        with torch.no_grad():
            image_features = model.encode_image(image)
            text_features  = model.encode_text(text)

            image_features /= image_features.norm(dim=-1, keepdim=True)
            text_features  /= text_features.norm(dim=-1, keepdim=True)

            similarity = (100.0 * image_features @ text_features.T).softmax(dim=-1)

        scores = similarity[0].cpu().numpy()
        results = sorted(zip(labels, scores), key=lambda x: -x[1])

        top3 = results[:3]
        result_text = f"Image analysis:\n"
        for label, score in top3:
            result_text += f"  - {label}: {score * 100:.1f}%\n"

        return result_text.strip()

    except ImportError:
        return "OpenCLIP not installed. Run: pip install open_clip_torch"
    except FileNotFoundError:
        return f"Image file not found: {image_path}"
    except Exception as e:
        return f"Image analysis error: {str(e)}"


# ── Convenience function for the tools registry ───────────────
def process_media(filepath: str) -> str:
    """Auto-detect and process audio or image file."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".mp3", ".wav", ".m4a", ".mp4", ".webm", ".ogg"):
        return transcribe_audio(filepath)
    elif ext in (".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"):
        return describe_image(filepath)
    else:
        return f"Unsupported file type: {ext}"
