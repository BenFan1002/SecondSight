"""
Backend module for Gemini AI API interactions
"""
import logging
from io import BytesIO
from typing import List
from PIL import Image

from google import genai
from google.genai import types

import config

logger = logging.getLogger(__name__)

# --- CONFIGURATION ---
client = genai.Client()


def resolve_model_name(preferred: str) -> str:
    """
    Pick a model that supports generateContent; fall back to preferred.
    
    Args:
        preferred: Preferred model name
        
    Returns:
        str: Resolved model name
    """
    try:
        models = list(client.models.list())
    except Exception:
        return preferred

    for model in models:
        supported = getattr(model, "supported_generation_methods", None) or getattr(model, "supported_actions", None) or []
        if (preferred == model.name or model.name.endswith("/" + preferred)) and "generateContent" in supported:
            return model.name

    for model in models:
        supported = getattr(model, "supported_generation_methods", None) or getattr(model, "supported_actions", None) or []
        if "generateContent" in supported:
            return model.name

    return preferred


def pil_to_png_bytes(image: Image.Image) -> bytes:
    """
    Convert PIL Image to PNG bytes.
    
    Args:
        image: PIL Image object
        
    Returns:
        bytes: PNG image data
    """
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


# Initialize model name
MODEL_NAME = resolve_model_name(config.GEMINI_MODEL)


def analyze_screenshots(screenshots: List[Image.Image], screenshot_count: int = None) -> str:
    """
    Send screenshots to Gemini AI for analysis.
    
    Args:
        screenshots: List of PIL Image objects
        screenshot_count: Optional count (defaults to len(screenshots))
        
    Returns:
        str: AI response text
        
    Raises:
        Exception: If API call fails
    """
    if screenshot_count is None:
        screenshot_count = len(screenshots)
    
    logger.info(f"🤖 Preparing to call Gemini API with {screenshot_count} images...")
    
    # Build content list with text prompt and all images
    contents = [
        types.Part.from_text(
            text=(
                f"You are a coding assistant. I'm showing you {screenshot_count} screenshot(s). "
                "If the screens show a coding problem, solve it with a clear approach, then provide the final answer. "
                "If code is shown, explain what it does and point out issues. "
                "Analyze all screenshots in sequence and provide a comprehensive response."
            )
        )
    ]
    
    # Add all screenshots
    for idx, screenshot in enumerate(screenshots, 1):
        image_bytes = pil_to_png_bytes(screenshot)
        logger.debug(f"📦 Image {idx} size: {len(image_bytes)} bytes")
        contents.append(types.Part.from_bytes(data=image_bytes, mime_type="image/png"))

    logger.info("🤖 Calling Gemini API...")
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
    )
    
    response_text = response.text or "(No response text)"
    logger.info(f"✅ Gemini response received: {len(response_text)} chars")
    
    return response_text


def get_model_name() -> str:
    """
    Get the current model name.
    
    Returns:
        str: Current model name
    """
    return MODEL_NAME
