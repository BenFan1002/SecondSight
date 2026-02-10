"""
Capture module for screenshot handling and hotkey management
"""
import logging
import queue
from typing import Optional
from PIL import Image
import pyautogui

logger = logging.getLogger(__name__)

# Queue-based communication for inter-thread signaling
capture_queue = queue.Queue()
send_queue = queue.Queue()
clear_queue = queue.Queue()

# Keyboard support
try:
    import keyboard
    HOTKEY_AVAILABLE = True
    HOTKEY_ERROR = ""
except Exception as exc:
    keyboard = None
    HOTKEY_AVAILABLE = False
    HOTKEY_ERROR = str(exc)

# Global flag to prevent multiple hotkey registrations
_hotkeys_registered = False


# --- Queue Flag Management ---
def set_capture_flag(value: bool):
    """Set capture flag via queue"""
    if value:
        try:
            capture_queue.put_nowait(True)
        except queue.Full:
            pass


def get_capture_flag() -> bool:
    """Get capture flag from queue"""
    try:
        capture_queue.get_nowait()
        return True
    except queue.Empty:
        return False


def set_send_flag(value: bool):
    """Set send flag via queue"""
    if value:
        try:
            send_queue.put_nowait(True)
        except queue.Full:
            pass


def get_send_flag() -> bool:
    """Get send flag from queue"""
    try:
        send_queue.get_nowait()
        return True
    except queue.Empty:
        return False


def set_clear_flag(value: bool):
    """Set clear flag via queue"""
    if value:
        try:
            clear_queue.put_nowait(True)
        except queue.Full:
            pass


def get_clear_flag() -> bool:
    """Get clear flag from queue"""
    try:
        clear_queue.get_nowait()
        return True
    except queue.Empty:
        return False


# --- Screenshot Functions ---
def take_screenshot() -> Optional[Image.Image]:
    """
    Take a screenshot of the entire screen.
    
    Returns:
        PIL Image object or None if failed
    """
    try:
        logger.debug("📸 Taking screenshot...")
        screenshot = pyautogui.screenshot()
        logger.info("✅ Screenshot captured")
        return screenshot
    except Exception as e:
        logger.error(f"❌ Error taking screenshot: {e}")
        return None


# --- Hotkey Management ---
def start_hotkey_listener():
    """
    Register global hotkeys for capture, send, and clear operations.
    Requires keyboard module and admin privileges on Windows.
    """
    global _hotkeys_registered
    
    if not HOTKEY_AVAILABLE:
        logger.warning(f"⚠️ Hotkeys unavailable: {HOTKEY_ERROR}")
        return False
    
    # Prevent multiple registrations
    if _hotkeys_registered:
        return True
    
    def on_capture_hotkey():
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        logger.debug(f"📸 [{timestamp}] CAPTURE HOTKEY: Ctrl+Shift+9 detected!")
        set_capture_flag(True)
        logger.debug(f"📸 [{timestamp}] Capture flag set in queue")

    def on_send_hotkey():
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        logger.debug(f"🚀 [{timestamp}] SEND HOTKEY: Ctrl+Shift+0 detected!")
        set_send_flag(True)
        logger.debug(f"🚀 [{timestamp}] Send flag set in queue")

    def on_clear_hotkey():
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        logger.debug(f"🗑️ [{timestamp}] CLEAR HOTKEY: Ctrl+Shift+C detected!")
        set_clear_flag(True)
        logger.debug(f"🗑️ [{timestamp}] Clear flag set in queue")

    try:
        import config
        keyboard.add_hotkey(config.HOTKEY_CAPTURE, on_capture_hotkey)
        keyboard.add_hotkey(config.HOTKEY_SEND, on_send_hotkey)
        keyboard.add_hotkey(config.HOTKEY_CLEAR, on_clear_hotkey)
        logger.info(f"✅ Hotkeys registered: {config.HOTKEY_CAPTURE} (capture), {config.HOTKEY_SEND} (send), {config.HOTKEY_CLEAR} (clear)")
        _hotkeys_registered = True
        return True
    except Exception as e:
        logger.error(f"⚠️ Failed to register hotkeys: {e}")
        return False


def is_hotkey_available() -> bool:
    """Check if hotkey functionality is available"""
    return HOTKEY_AVAILABLE


def are_hotkeys_registered() -> bool:
    """Check if hotkeys have been registered"""
    return _hotkeys_registered


def get_hotkey_error() -> str:
    """Get hotkey error message if unavailable"""
    return HOTKEY_ERROR
