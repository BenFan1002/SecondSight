"""
Phone sync module for WebSocket and HTTP server management
"""
import os
import logging
import threading
import time
import asyncio
import json
import queue
from typing import Set

import config

logger = logging.getLogger(__name__)

# Phone sync dependencies
try:
    from pynput import mouse
    import websockets
    from http.server import HTTPServer, SimpleHTTPRequestHandler
    PHONE_SYNC_AVAILABLE = True
    PHONE_SYNC_ERROR = ""
except Exception as exc:
    mouse = None
    websockets = None
    HTTPServer = None
    SimpleHTTPRequestHandler = None
    PHONE_SYNC_AVAILABLE = False
    PHONE_SYNC_ERROR = str(exc)

# Global state
connected_clients: Set = set()
websocket_loop = None
scroll_monitor = None
http_server = None
loop_ready = False
message_queue = queue.Queue()
_phone_sync_started = False


# --- Helper Functions ---
def get_clients_count() -> int:
    """Get count of connected clients"""
    return len(connected_clients)


def get_loop_ready() -> bool:
    """Check if WebSocket loop is ready"""
    return loop_ready


def queue_message(data: dict):
    """Queue a message to send to phones"""
    try:
        message_queue.put_nowait(data)
    except queue.Full:
        logger.warning("⚠️ Message queue is full")


# --- Scroll Monitor ---
class ScrollZoneMonitor:
    """Monitor mouse position and scroll events in bottom-right corner"""
    def __init__(self):
        self.screen_width = None
        self.screen_height = None
        self.in_scroll_zone = False
        self.get_screen_size()

    def get_screen_size(self):
        try:
            import tkinter as tk
            root = tk.Tk()
            self.screen_width = root.winfo_screenwidth()
            self.screen_height = root.winfo_screenheight()
            root.destroy()
        except Exception:
            self.screen_width = 1920
            self.screen_height = 1080

    def is_in_scroll_zone(self, x, y):
        right_boundary = self.screen_width - config.SCROLL_ZONE_RIGHT
        bottom_boundary = self.screen_height - config.SCROLL_ZONE_BOTTOM
        return x >= right_boundary and y >= bottom_boundary

    def on_move(self, x, y):
        self.in_scroll_zone = self.is_in_scroll_zone(x, y)

    def on_scroll(self, x, y, dx, dy):
        if connected_clients and websocket_loop:
            # If USE_SCROLL_ZONE is False, always sync. Otherwise check zone.
            should_sync = not config.USE_SCROLL_ZONE or self.in_scroll_zone
            if should_sync:
                scroll_data = {"type": "scroll", "dx": dx, "dy": dy, "timestamp": time.time()}
                asyncio.run_coroutine_threadsafe(broadcast_to_phones(scroll_data), websocket_loop)


# --- WebSocket Functions ---
async def broadcast_to_phones(data: dict):
    """Send data to all connected phones"""
    if connected_clients:
        message = json.dumps(data)
        results = await asyncio.gather(
            *[client.send(message) for client in connected_clients],
            return_exceptions=True
        )
        # Log any errors
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.warning(f"⚠️ Error sending to client {i}: {result}")


async def websocket_handler(websocket):
    """Handle phone connections"""
    client_ip = websocket.remote_address[0] if hasattr(websocket, 'remote_address') else "unknown"
    logger.info(f"📱 Phone connected from {client_ip}")
    connected_clients.add(websocket)
    logger.info(f"📱 Total connected clients: {len(connected_clients)}")
    logger.debug(f"📱 Client set contents: {[c.remote_address if hasattr(c, 'remote_address') else 'unknown' for c in connected_clients]}")

    try:
        welcome_message = {"type": "connected", "message": "AI Companion sync ready"}
        await websocket.send(json.dumps(welcome_message))
        logger.debug(f"✅ Welcome message sent to {client_ip}")
        
        async for message in websocket:
            data = json.loads(message)
            if data.get("type") == "ping":
                await websocket.send(json.dumps({"type": "pong"}))
                logger.debug(f"💓 Pong sent to {client_ip}")
    except Exception as e:
        logger.warning(f"⚠️ WebSocket error for {client_ip}: {e}")
    finally:
        connected_clients.discard(websocket)
        logger.info(f"📱 Phone disconnected from {client_ip}, remaining: {len(connected_clients)}")


async def start_websocket_server():
    """Start WebSocket server for phone connections"""
    global loop_ready
    logger.info(f"🌐 Starting WebSocket server on 0.0.0.0:{config.WEBSOCKET_PORT}...")
    server = await websockets.serve(websocket_handler, "0.0.0.0", config.WEBSOCKET_PORT)
    logger.info(f"✅ WebSocket server listening on port {config.WEBSOCKET_PORT}")
    loop_ready = True
    logger.debug(f"✅ WebSocket loop is ready (loop_ready={loop_ready})")

    # Start background task to check for queued messages
    asyncio.create_task(process_message_queue())
    logger.debug("📬 Message queue processor started")

    await server.wait_closed()


async def process_message_queue():
    """Check for and send queued messages from other threads"""
    while True:
        try:
            try:
                phone_data = message_queue.get_nowait()
                
                if connected_clients:
                    logger.debug(f"📬 Sending queued message (type: {phone_data.get('type')}) to {len(connected_clients)} phone(s)...")
                    await broadcast_to_phones(phone_data)
                    logger.info(f"✅ Queued message sent!")
                else:
                    logger.debug(f"⚠️ Queued message found (type: {phone_data.get('type')}) but no clients connected, requeueing...")
                    # Put it back in the queue to try again later
                    queue_message(phone_data)
            except queue.Empty:
                pass

            await asyncio.sleep(0.5)
        except Exception as e:
            logger.error(f"❌ Error processing message queue: {e}")
            await asyncio.sleep(1)


def start_websocket_thread():
    """Run WebSocket server in background"""
    global websocket_loop
    websocket_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(websocket_loop)
    websocket_loop.run_until_complete(start_websocket_server())


# --- Scroll Monitor ---
def start_scroll_monitor():
    """Start monitoring mouse for scroll events"""
    global scroll_monitor
    if PHONE_SYNC_AVAILABLE and mouse:
        scroll_monitor = ScrollZoneMonitor()
        listener = mouse.Listener(on_move=scroll_monitor.on_move, on_scroll=scroll_monitor.on_scroll)
        listener.daemon = True
        listener.start()


# --- HTTP Server ---
def get_local_ip() -> str:
    """Get laptop's local IP address"""
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Unknown"


def start_http_server():
    """Start HTTP server to serve phone display HTML"""
    global http_server
    
    # Change to the web directory to serve index.html
    script_dir = os.path.dirname(os.path.abspath(__file__))
    web_dir = os.path.join(script_dir, "web")
    os.chdir(web_dir)

    class CustomHandler(SimpleHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # Suppress HTTP logs

    try:
        http_server = HTTPServer(("0.0.0.0", config.HTTP_PORT), CustomHandler)
        logger.info(f"🌐 HTTP server started on port {config.HTTP_PORT}")
        http_server.serve_forever()
    except Exception as e:
        logger.error(f"❌ HTTP server error: {e}")


def start_http_thread():
    """Run HTTP server in background"""
    thread = threading.Thread(target=start_http_server, daemon=True)
    thread.start()


# --- Public API ---
def is_phone_sync_available() -> bool:
    """Check if phone sync functionality is available"""
    return PHONE_SYNC_AVAILABLE


def get_phone_sync_error() -> str:
    """Get phone sync error message if unavailable"""
    return PHONE_SYNC_ERROR


def start_phone_sync():
    """Start all phone sync services"""
    global _phone_sync_started
    
    if not PHONE_SYNC_AVAILABLE:
        logger.warning(f"⚠️ Phone sync unavailable: {PHONE_SYNC_ERROR}")
        return False
    
    # Prevent multiple starts
    if _phone_sync_started:
        logger.info("ℹ️ Phone sync already started")
        return True
    
    logger.info("🚀 Starting phone sync services...")
    
    # Start HTTP server for phone display
    logger.debug("📡 Starting HTTP server...")
    start_http_thread()
    
    # Start WebSocket server
    logger.debug("📡 Starting WebSocket server...")
    ws_thread = threading.Thread(target=start_websocket_thread, daemon=True)
    ws_thread.start()
    
    # Start scroll monitor
    logger.debug("🖱️ Starting scroll monitor...")
    start_scroll_monitor()
    
    logger.info("✅ Phone sync services started successfully!")
    logger.info(f"💡 Open http://{get_local_ip()}:{config.HTTP_PORT}/ on your phone to connect")
    _phone_sync_started = True
    return True


def send_to_phones(data: dict):
    """
    Send data to connected phones.
    Uses queue if WebSocket loop not ready, otherwise sends directly.
    """
    if websocket_loop and len(connected_clients) > 0:
        try:
            asyncio.run_coroutine_threadsafe(broadcast_to_phones(data), websocket_loop)
            logger.debug(f"📤 Message sent directly to {len(connected_clients)} phone(s): {data.get('type')}")
        except Exception as e:
            logger.error(f"❌ Error sending to phones: {e}")
            queue_message(data)
    else:
        if not websocket_loop:
            logger.debug("⚠️ WebSocket loop not ready, queuing message")
        elif len(connected_clients) == 0:
            logger.debug("⚠️ No phones connected, queuing message")
        queue_message(data)
