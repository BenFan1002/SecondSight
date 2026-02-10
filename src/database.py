import sqlite3
import logging
from datetime import datetime
from typing import List, Tuple, Optional

import config

logger = logging.getLogger(__name__)

# Database file path
DB_PATH = config.DATABASE_PATH

# Global flag to prevent multiple initializations
_db_initialized = False


def init_db():
    """Initialize the database with required tables"""
    global _db_initialized
    
    # Prevent multiple initializations
    if _db_initialized:
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Create logs table
    c.execute('''CREATE TABLE IF NOT EXISTS logs 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT NOT NULL,
                  prompt TEXT NOT NULL,
                  response TEXT NOT NULL,
                  screenshot_count INTEGER DEFAULT 1,
                  image_data BLOB)''')
    
    conn.commit()
    conn.close()
    logger.info(f"✅ Database initialized at: {DB_PATH}")
    _db_initialized = True


def save_log(prompt: str, response: str, screenshot_count: int = 1, image_data: Optional[bytes] = None):
    """Save a log entry to the database
    
    Args:
        prompt: The prompt sent to the AI
        response: The AI's response
        screenshot_count: Number of screenshots analyzed
        image_data: Optional image data (PNG bytes)
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        c.execute('''INSERT INTO logs (timestamp, prompt, response, screenshot_count, image_data)
                     VALUES (?, ?, ?, ?, ?)''',
                  (timestamp, prompt, response, screenshot_count, image_data))
        
        conn.commit()
        log_id = c.lastrowid
        conn.close()
        
        logger.info(f"✅ Log saved to database (ID: {log_id})")
        return log_id
    except Exception as e:
        logger.error(f"❌ Error saving log to database: {e}")
        return None


def get_recent_logs(limit: int = 10) -> List[Tuple]:
    """Get recent log entries from the database
    
    Args:
        limit: Maximum number of logs to retrieve
        
    Returns:
        List of tuples: (id, timestamp, prompt, response, screenshot_count, has_image)
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('''SELECT id, timestamp, prompt, response, screenshot_count,
                     CASE WHEN image_data IS NOT NULL THEN 1 ELSE 0 END as has_image
                     FROM logs 
                     ORDER BY id DESC 
                     LIMIT ?''', (limit,))
        
        logs = c.fetchall()
        conn.close()
        
        return logs
    except Exception as e:
        logger.error(f"❌ Error fetching logs from database: {e}")
        return []


def get_log_by_id(log_id: int) -> Optional[Tuple]:
    """Get a specific log entry by ID, including image data
    
    Args:
        log_id: The log entry ID
        
    Returns:
        Tuple: (id, timestamp, prompt, response, screenshot_count, image_data) or None
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('''SELECT id, timestamp, prompt, response, screenshot_count, image_data
                     FROM logs 
                     WHERE id = ?''', (log_id,))
        
        log = c.fetchone()
        conn.close()
        
        return log
    except Exception as e:
        logger.error(f"❌ Error fetching log {log_id} from database: {e}")
        return None


def delete_log(log_id: int) -> bool:
    """Delete a log entry from the database
    
    Args:
        log_id: The log entry ID to delete
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('DELETE FROM logs WHERE id = ?', (log_id,))
        
        conn.commit()
        deleted = c.rowcount > 0
        conn.close()
        
        if deleted:
            logger.info(f"✅ Log {log_id} deleted from database")
        return deleted
    except Exception as e:
        logger.error(f"❌ Error deleting log {log_id} from database: {e}")
        return False


def clear_all_logs() -> bool:
    """Clear all log entries from the database
    
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('DELETE FROM logs')
        
        conn.commit()
        count = c.rowcount
        conn.close()
        
        logger.info(f"✅ Cleared {count} logs from database")
        return True
    except Exception as e:
        logger.error(f"❌ Error clearing logs from database: {e}")
        return False


def get_stats() -> dict:
    """Get database statistics
    
    Returns:
        dict: Statistics about the database
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        c.execute('SELECT COUNT(*) FROM logs')
        total_logs = c.fetchone()[0]
        
        c.execute('SELECT SUM(screenshot_count) FROM logs')
        total_screenshots = c.fetchone()[0] or 0
        
        c.execute('SELECT MIN(timestamp), MAX(timestamp) FROM logs')
        date_range = c.fetchone()
        
        conn.close()
        
        return {
            'total_logs': total_logs,
            'total_screenshots': total_screenshots,
            'first_log': date_range[0],
            'last_log': date_range[1]
        }
    except Exception as e:
        logger.error(f"❌ Error fetching database stats: {e}")
        return {
            'total_logs': 0,
            'total_screenshots': 0,
            'first_log': None,
            'last_log': None
        }
