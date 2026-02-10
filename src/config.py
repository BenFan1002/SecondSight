"""
Centralized configuration file for AI Companion Display

This file loads configuration from environment variables and provides
default values for all configurable options.
"""
import os
from pathlib import Path

# --- PROJECT PATHS ---
# Get the project root directory (parent of src/)
PROJECT_ROOT = Path(__file__).parent.parent
DATABASE_PATH = os.getenv("DATABASE_PATH", str(PROJECT_ROOT / "history.db"))

# --- API CONFIGURATION ---
# Gemini API key (required)
# Get your API key from: https://aistudio.google.com/app/apikey
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

# Preferred Gemini model
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3-pro-preview")

# --- LOGGING CONFIGURATION ---
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# --- PHONE SYNC CONFIGURATION ---
# WebSocket port for real-time communication with phones
WEBSOCKET_PORT = int(os.getenv("WEBSOCKET_PORT", "8765"))

# HTTP port for serving the phone display interface
HTTP_PORT = int(os.getenv("HTTP_PORT", "8766"))

# Scroll zone configuration (in pixels from edge)
SCROLL_ZONE_RIGHT = int(os.getenv("SCROLL_ZONE_RIGHT", "200"))
SCROLL_ZONE_BOTTOM = int(os.getenv("SCROLL_ZONE_BOTTOM", "200"))

# Whether to only sync scroll in bottom-right corner
USE_SCROLL_ZONE = os.getenv("USE_SCROLL_ZONE", "False").lower() in ("true", "1", "yes")

# --- HOTKEY CONFIGURATION ---
# Keyboard shortcuts (only used if keyboard module is available)
HOTKEY_CAPTURE = os.getenv("HOTKEY_CAPTURE", "ctrl+shift+9")
HOTKEY_SEND = os.getenv("HOTKEY_SEND", "ctrl+shift+0")
HOTKEY_CLEAR = os.getenv("HOTKEY_CLEAR", "ctrl+shift+c")

# --- UI CONFIGURATION ---
# Number of recent logs to display in history tab
HISTORY_LIMIT = int(os.getenv("HISTORY_LIMIT", "10"))

# --- VALIDATION ---
def validate_config():
    """Validate critical configuration values"""
    issues = []
    
    if not GEMINI_API_KEY:
        issues.append("GEMINI_API_KEY or GOOGLE_API_KEY must be set")
    
    if WEBSOCKET_PORT == HTTP_PORT:
        issues.append(f"WEBSOCKET_PORT and HTTP_PORT must be different (both are {WEBSOCKET_PORT})")
    
    if WEBSOCKET_PORT < 1024 or WEBSOCKET_PORT > 65535:
        issues.append(f"WEBSOCKET_PORT must be between 1024 and 65535, got {WEBSOCKET_PORT}")
    
    if HTTP_PORT < 1024 or HTTP_PORT > 65535:
        issues.append(f"HTTP_PORT must be between 1024 and 65535, got {HTTP_PORT}")
    
    return issues


def get_config_summary():
    """Get a summary of current configuration (safe for logging)"""
    return {
        "database_path": DATABASE_PATH,
        "gemini_model": GEMINI_MODEL,
        "log_level": LOG_LEVEL,
        "websocket_port": WEBSOCKET_PORT,
        "http_port": HTTP_PORT,
        "use_scroll_zone": USE_SCROLL_ZONE,
        "scroll_zone_right": SCROLL_ZONE_RIGHT,
        "scroll_zone_bottom": SCROLL_ZONE_BOTTOM,
        "hotkey_capture": HOTKEY_CAPTURE,
        "hotkey_send": HOTKEY_SEND,
        "hotkey_clear": HOTKEY_CLEAR,
        "history_limit": HISTORY_LIMIT,
        "api_key_set": bool(GEMINI_API_KEY),
    }
