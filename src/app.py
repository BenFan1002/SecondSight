"""
Main Streamlit UI application for AI Companion Display
"""
import os
import time
import base64
import logging
import streamlit as st

# Import configuration
import config

# Configure logging with config
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info(f"🚀 Starting AI Companion Display (Log Level: {config.LOG_LEVEL})")

# Import custom modules
from backend import analyze_screenshots, pil_to_png_bytes, get_model_name
from capture import (
    take_screenshot, 
    start_hotkey_listener, 
    is_hotkey_available,
    are_hotkeys_registered,
    get_hotkey_error,
    get_capture_flag,
    get_send_flag,
    get_clear_flag,
    set_capture_flag,
    set_send_flag,
    set_clear_flag
)
from phone_sync import (
    start_phone_sync,
    is_phone_sync_available,
    get_phone_sync_error,
    get_clients_count,
    get_local_ip,
    send_to_phones
)

# Import database module
try:
    from database import (
        init_db, 
        save_log, 
        get_recent_logs, 
        get_log_by_id, 
        delete_log, 
        clear_all_logs, 
        get_stats
    )
    DATABASE_AVAILABLE = True
except Exception as e:
    logger.warning(f"⚠️ Database module not available: {e}")
    DATABASE_AVAILABLE = False


# --- STREAMLIT UI ---
st.set_page_config(page_title="AI Second Brain", layout="wide")

# Initialize database on first run (global flag prevents multiple inits)
if DATABASE_AVAILABLE:
    init_db()

# Create tabs for different views
tab1, tab2 = st.tabs(["📱 Capture & Analyze", "📚 History"])

# Tab 1: Main capture and analysis UI
with tab1:
    st.title("📱 AI Companion Display")
    
    # Create a placeholder for dynamic text
    status_text = st.empty()
    ai_response_box = st.empty()

    # Initialize session state variables
    if "pending_capture" not in st.session_state:
        st.session_state.pending_capture = False
    if "pending_send" not in st.session_state:
        st.session_state.pending_send = False
    if "is_capturing" not in st.session_state:
        st.session_state.is_capturing = False
    if "captured_screenshots" not in st.session_state:
        st.session_state.captured_screenshots = []
    if "last_image" not in st.session_state:
        st.session_state.last_image = None
    if "last_answer" not in st.session_state:
        st.session_state.last_answer = ""
    if "last_error" not in st.session_state:
        st.session_state.last_error = ""

    # API Key check
    if not config.GEMINI_API_KEY:
        st.warning("No Gemini API key found. Set GEMINI_API_KEY or GOOGLE_API_KEY in your environment or .env file.")

    # Hotkey status
    if is_hotkey_available():
        if not are_hotkeys_registered():
            start_hotkey_listener()
        st.caption(f"📸 Capture: {config.HOTKEY_CAPTURE} | 🚀 Send to AI: {config.HOTKEY_SEND} | 🗑️ Clear: {config.HOTKEY_CLEAR} (requires admin)")
        st.caption(f"📷 Captured: {len(st.session_state.captured_screenshots)} screenshot(s)")
        st.caption(f"🤖 Model: {get_model_name()}")
    else:
        st.warning(f"Hotkey unavailable. Install 'keyboard' and run as admin. Error: {get_hotkey_error()}")

    # Phone sync controls
    st.divider()
    st.subheader("📱 Phone Sync")

    if is_phone_sync_available():
        if "phone_sync_started" not in st.session_state:
            st.session_state.phone_sync_started = False

        col1, col2 = st.columns(2)

        with col1:
            if not st.session_state.phone_sync_started:
                if st.button("🚀 Start Phone Sync"):
                    logger.info("🚀 User clicked Start Phone Sync button")
                    st.session_state.phone_sync_started = True
                    start_phone_sync()
                    time.sleep(0.5)
                    st.rerun()
            else:
                st.success("✅ Phone sync active")
                clients = get_clients_count()
                st.caption(f"Connected phones: {clients}")
                if clients == 0:
                    st.caption("⚠️ No phones connected yet")

        with col2:
            if st.session_state.phone_sync_started:
                local_ip = get_local_ip()
                st.info(f"📱 Open on phone: http://{local_ip}:{config.HTTP_PORT}/")
                st.caption(f"WebSocket: {local_ip}:{config.WEBSOCKET_PORT}")
                if config.USE_SCROLL_ZONE:
                    st.caption(f"Scroll zone: Bottom-right {config.SCROLL_ZONE_RIGHT}x{config.SCROLL_ZONE_BOTTOM}px")
                else:
                    st.caption("🖱️ All scrolls synced to phone")
    else:
        st.warning(f"Phone sync unavailable. Install: pip install pynput websockets. Error: {get_phone_sync_error()}")

    st.divider()

    # Control buttons
    col_btn1, col_btn2, col_btn3 = st.columns(3)
    with col_btn1:
        if st.button("📸 Capture Screenshot"):
            st.session_state.pending_capture = True
    with col_btn2:
        if st.button("🚀 Send to AI", disabled=len(st.session_state.captured_screenshots) == 0):
            st.session_state.pending_send = True
    with col_btn3:
        if st.button("🗑️ Clear All", disabled=len(st.session_state.captured_screenshots) == 0):
            st.session_state.captured_screenshots = []
            st.session_state.last_image = None
            st.session_state.last_answer = ""
            st.session_state.last_error = ""
            status_text.text("")
            logger.info("🗑️ All screenshots and responses cleared")
            st.rerun()


    # Handle screenshot capture
    if st.session_state.pending_capture:
        logger.info("📸 Starting capture process...")
        st.session_state.pending_capture = False
        st.session_state.is_capturing = True
        st.session_state.last_error = ""
        status_text.text("📸 Capturing screen...")

        try:
            screenshot = take_screenshot()
            if screenshot:
                st.session_state.captured_screenshots.append(screenshot)
                st.session_state.last_image = screenshot
                screenshot_count = len(st.session_state.captured_screenshots)
                logger.info(f"✅ Screenshot captured (total: {screenshot_count})")
                status_text.text(f"✅ Captured {screenshot_count} screenshot(s)")

                # Send count update to phones
                clients_count = get_clients_count()
                logger.debug(f"📱 Connected phones: {clients_count}")
                if clients_count > 0:
                    logger.debug(f"📤 Sending screenshot count to phones...")
                    status_data = {
                        "type": "screenshot_count",
                        "count": screenshot_count,
                        "message": f"📷 {screenshot_count} screenshot(s) captured",
                        "timestamp": time.time()
                    }
                    send_to_phones(status_data)
                    logger.info("✅ Count sent to phones")
                else:
                    logger.warning("⚠️ No phones connected - screenshot captured but not synced to phone")
                    logger.info("💡 Start Phone Sync and connect your phone to receive updates")
            else:
                st.session_state.last_error = "Failed to capture screenshot"
        except Exception as e:
            logger.error(f"❌ Error during capture: {e}")
            st.session_state.last_error = f"Capture error: {e}"
        finally:
            st.session_state.is_capturing = False


    # Handle sending to LLM
    if st.session_state.pending_send:
        logger.info("🚀 Starting send to LLM process...")
        st.session_state.pending_send = False
        st.session_state.is_capturing = True
        st.session_state.last_error = ""
        
        screenshot_count = len(st.session_state.captured_screenshots)
        status_text.text(f"🤖 Sending {screenshot_count} screenshot(s) to AI...")

        # Send initial status to phones
        clients_count = get_clients_count()
        if clients_count > 0:
            logger.debug("📤 Sending 'thinking' status to phones...")
            status_data = {
                "type": "status",
                "status": "thinking",
                "message": f"🤖 Asking Gemini AI about {screenshot_count} screenshot(s)...",
                "timestamp": time.time()
            }
            send_to_phones(status_data)
            logger.info("✅ Status sent to phones")

        # Send to LLM
        try:
            response_text = analyze_screenshots(st.session_state.captured_screenshots, screenshot_count)
            st.session_state.last_answer = response_text
            
            # Save to database
            if DATABASE_AVAILABLE:
                prompt = f"Analyze {screenshot_count} screenshot(s)"
                image_data = pil_to_png_bytes(st.session_state.last_image) if st.session_state.last_image else None
                save_log(prompt, st.session_state.last_answer, screenshot_count, image_data)

            # Send to connected phones
            clients_count = get_clients_count()
            if clients_count > 0:
                # Convert last image to base64 for sending over WebSocket
                logger.debug("🔄 Converting image to base64...")
                last_image_bytes = pil_to_png_bytes(st.session_state.last_image)
                image_base64 = base64.b64encode(last_image_bytes).decode('utf-8')
                phone_data = {
                    "type": "capture",
                    "image": image_base64,
                    "answer": st.session_state.last_answer,
                    "screenshot_count": screenshot_count,
                    "timestamp": time.time()
                }
                
                logger.debug(f"📤 Broadcasting to {clients_count} phone(s)...")
                send_to_phones(phone_data)
                logger.info(f"✅ Broadcast initiated to {clients_count} phone(s)")
                status_text.text(f"✅ Sent to {clients_count} phone(s)")
            else:
                status_text.text("✅ Analysis complete (no phones connected)")

        except Exception as e:
            logger.error(f"❌ Error sending to LLM: {e}")
            st.session_state.last_error = f"LLM error: {e}"
        finally:
            st.session_state.is_capturing = False


    # Display captured screenshots
    if len(st.session_state.captured_screenshots) > 0:
        st.markdown(f"### 📷 Captured Screenshots ({len(st.session_state.captured_screenshots)})")
        
        # Show thumbnails in grid
        cols = st.columns(min(3, len(st.session_state.captured_screenshots)))
        for idx, screenshot in enumerate(st.session_state.captured_screenshots):
            with cols[idx % 3]:
                st.image(screenshot, caption=f"Screenshot {idx + 1}", width='content')

    # Display AI response
    if st.session_state.last_answer:
        st.markdown("### 🤖 AI Insight:")
        
        # Parse and render the response with proper code formatting
        import re
        response = st.session_state.last_answer
        
        # Split by code blocks (```language\ncode\n```)
        parts = re.split(r'(```[\w]*\n[\s\S]*?\n```)', response)
        
        for part in parts:
            if part.startswith('```'):
                # Extract language and code
                lines = part.split('\n')
                language = lines[0].replace('```', '').strip() or 'python'
                code = '\n'.join(lines[1:-1])
                st.code(code, language=language)
            elif part.strip():
                # Regular markdown text
                st.markdown(part)

    if st.session_state.last_error:
        st.error(st.session_state.last_error)


    # Continuously check for hotkey events
    if is_hotkey_available() and not st.session_state.pending_capture and not st.session_state.pending_send and not st.session_state.is_capturing:
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]

        # Check the queue-based flags
        capture_flag = get_capture_flag()
        send_flag = get_send_flag()
        clear_flag = get_clear_flag()

        logger.debug(f"🔍 [{timestamp}] Checking hotkeys... Capture: {capture_flag}, Send: {send_flag}, Clear: {clear_flag}")

        if capture_flag:
            logger.debug(f"📸 [{timestamp}] Capture flag detected!")
            st.session_state.pending_capture = True
            st.rerun()
        elif send_flag:
            logger.debug(f"🚀 [{timestamp}] Send flag detected!")
            if len(st.session_state.captured_screenshots) > 0:
                st.session_state.pending_send = True
                st.rerun()
            else:
                logger.warning(f"⚠️ [{timestamp}] No screenshots to send!")
                time.sleep(0.5)
                st.rerun()
        elif clear_flag:
            logger.debug(f"🗑️ [{timestamp}] Clear flag detected!")
            st.session_state.captured_screenshots = []
            st.session_state.last_image = None
            st.session_state.last_answer = ""
            status_text.text("🗑️ Cleared all screenshots")
            
            # Send clear notification to phones
            clients_count = get_clients_count()
            if clients_count > 0:
                status_data = {
                    "type": "screenshot_count",
                    "count": 0,
                    "message": "🗑️ All screenshots cleared",
                    "timestamp": time.time()
                }
                send_to_phones(status_data)
            
            st.rerun()
        else:
            # Keep checking for hotkeys
            time.sleep(0.5)
            st.rerun()


# Tab 2: History view
with tab2:
    st.title("📚 Analysis History")
    
    if not DATABASE_AVAILABLE:
        st.warning("⚠️ Database module not available. History feature is disabled.")
    else:
        # Get database stats
        stats = get_stats()
        
        # Display stats
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Analyses", stats['total_logs'])
        with col2:
            st.metric("Screenshots Analyzed", stats['total_screenshots'])
        with col3:
            if st.button("🗑️ Clear All History"):
                if clear_all_logs():
                    st.success("✅ History cleared!")
                    st.rerun()
        
        st.divider()
        
        # Display recent logs
        st.subheader("Recent Analyses")
        logs = get_recent_logs(limit=config.HISTORY_LIMIT)
        
        if not logs:
            st.info("📭 No history yet. Start capturing and analyzing screenshots!")
        else:
            for log in logs:
                log_id, timestamp, prompt, response, screenshot_count, has_image = log
                
                with st.expander(f"🕐 {timestamp} - {prompt} ({screenshot_count} screenshot{'s' if screenshot_count > 1 else ''})"):
                    # Display image if available
                    if has_image:
                        full_log = get_log_by_id(log_id)
                        if full_log and full_log[5]:  # image_data
                            from PIL import Image
                            from io import BytesIO
                            image = Image.open(BytesIO(full_log[5]))
                            st.image(image, caption=f"Screenshot from {timestamp}", width='content')
                    
                    # Display response
                    st.markdown("**AI Response:**")
                    
                    # Parse and render markdown with code blocks
                    import re
                    parts = re.split(r'(```[\w]*\n[\s\S]*?\n```)', response)
                    
                    for part in parts:
                        if part.startswith('```'):
                            lines = part.split('\n')
                            language = lines[0].replace('```', '').strip() or 'python'
                            code = '\n'.join(lines[1:-1])
                            st.code(code, language=language)
                        elif part.strip():
                            st.markdown(part)
                    
                    # Delete button
                    if st.button(f"🗑️ Delete", key=f"delete_{log_id}"):
                        if delete_log(log_id):
                            st.success(f"✅ Log {log_id} deleted!")
                            st.rerun()
