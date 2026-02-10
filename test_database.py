"""
Simple test script for database module
"""
import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import init_db, save_log, get_recent_logs, get_stats

# Initialize database
print("Initializing database...")
init_db()

# Test saving a log
print("\nTesting save_log...")
log_id = save_log(
    prompt="Test screenshot analysis",
    response="This is a test AI response with some code:\n```python\nprint('Hello World')\n```",
    screenshot_count=1,
    image_data=None
)
print(f"Saved log with ID: {log_id}")

# Test retrieving logs
print("\nTesting get_recent_logs...")
logs = get_recent_logs(limit=5)
print(f"Retrieved {len(logs)} logs:")
for log in logs:
    log_id, timestamp, prompt, response, screenshot_count, has_image = log
    print(f"  - ID {log_id}: {timestamp} - {prompt[:30]}...")

# Test stats
print("\nTesting get_stats...")
stats = get_stats()
print(f"Stats: {stats}")

print("\n✅ All database tests passed!")
