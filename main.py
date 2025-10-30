# Import necessary libraries
import os
import json
import requests
import logging
from datetime import datetime, timedelta
from pytz import timezone, utc
from apscheduler.schedulers.blocking import BlockingScheduler
from dotenv import load_dotenv

# Set up logging to output to console for monitoring application events
# Configure logging to output to the console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler()  # Output to console only
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

# Load server configurations from environment variables, parsing each SERVER_i entry
# Initialize an empty list to store server configurations
SERVERS = []
i = 1
while True:
    server_config = os.getenv(f"SERVER_{i}")
    if not server_config:
        break
    try:
        webhook_url, name, icon_url, role_id = server_config.split("|")
        SERVERS.append({
            "webhook_url": webhook_url,
            "name": name or "Trading Bot",
            "icon_url": icon_url or "https://cdn.discordapp.com/attachments/1384274413922287656/1419222903756689528/image.png",
            "role_id": role_id or None
        })
        logger.info("Loaded server %d: %s", i, name)
    except ValueError:
        logger.error("Invalid format for SERVER_%d in .env, expected: webhook_url|name|icon_url|role_id", i)
    i += 1
# Check if any server configurations were loaded
if not SERVERS:
    logger.error("No valid server configurations found in .env")
    exit(1)
logger.info("Loaded %d server configurations", len(SERVERS))

# Define trading sessions with their UTC start/end hours, timezone, and embed color for notifications
SESSIONS = {
    "Sydney":    (21, 6, "Australia/Sydney",  0x8e44ad),  # 🟣 Purple
    "Tokyo":     (23, 8, "Asia/Tokyo",       0x3498db),  # 🔵 Blue
    "London":    (7, 16, "Europe/London",    0x2ecc71),  # 🟢 Green
    "New York":  (12, 21, "America/New_York", 0xe74c3c),  # 🔴 Red
}

# Local hours (fixed, for sync calculation) with colors
# Define local trading session hours (fixed, for sync calculation) with colors
SESSIONS_LOCAL = {
    "Sydney":    (9, 18, "Australia/Sydney",  0x8e44ad),   # 09:00-18:00 AEST/AEDT
    "Tokyo":     (9, 18, "Asia/Tokyo",       0x3498db),   # 09:00-18:00 JST, no DST
    "London":    (8, 17, "Europe/London",    0x2ecc71),   # 08:00-17:00 GMT/BST
    "New York":  (8, 17, "America/New_York", 0xe74c3c)    # 08:00-17:00 EST/EDT
}

# Function to load trading sessions from a JSON file, falling back to defaults if the file is missing or invalid
def load_sessions_from_file():
    """Loads trading sessions from 'sessions.json' if it exists. This function reads the JSON file, updates the global SESSIONS dictionary, and logs the result. If the file is not found or there's an error, it uses the default sessions."""
    try:
        with open('sessions.json', 'r') as f:
            loaded = json.load(f)
            global SESSIONS
            SESSIONS = {k: (v[0], v[1], v[2], v[3]) for k, v in loaded.items()}
            logger.info("Loaded sessions from sessions.json: %s", SESSIONS)
    except FileNotFoundError:
        logger.info("No sessions.json found, using default SESSIONS")
    except Exception as e:
        logger.error("Failed to load sessions.json: %s", e)

# Function to synchronize trading sessions based on current Daylight Saving Time (DST), calculating UTC times and saving updates
def sync_sessions():
    """Synchronizes trading sessions by calculating UTC start and end times based on local times and current DST. It updates the SESSIONS dictionary, saves it to 'sessions.json', and sends notifications if changes are detected."""
    logger.info("Starting session sync")
    now_utc = datetime.now(utc)
    today = now_utc.date()
    
    updated_sessions = {}
    for name, (start_local, end_local, tz_name, color) in SESSIONS_LOCAL.items():
        tz = timezone(tz_name)
        local_midnight = tz.localize(datetime(today.year, today.month, today.day, 0, 0, 0))
        start_local_dt = local_midnight.replace(hour=start_local)
        end_local_dt = local_midnight.replace(hour=end_local)
        if end_local_dt <= start_local_dt:
            end_local_dt += timedelta(days=1)
        
        start_utc = start_local_dt.astimezone(utc).hour
        end_utc = end_local_dt.astimezone(utc).hour
        updated_sessions[name] = (start_utc, end_utc, tz_name, color)
        logger.debug("Calculated %s: %02d:00-%02d:00 UTC (%s)", name, start_utc, end_utc, tz_name)
    
    # Save to JSON
    try:
        with open('sessions.json', 'w') as f:
            json.dump(updated_sessions, f, indent=2)
        logger.info("Saved updated sessions to sessions.json")
    except Exception as e:
        logger.error("Failed to save sessions.json: %s", e)
    
    # Update global SESSIONS
    global SESSIONS
    old_sessions = SESSIONS.copy()
    SESSIONS = updated_sessions
    
    # Notify if there are changes
    changes = []
    for name, (start, end, _, _) in updated_sessions.items():
        old_start, old_end, _, _ = old_sessions.get(name, (0, 0, "", 0))
        if start != old_start or end != old_end:
            changes.append(f"{name}: {start:02}:00-{end:02}:00 UTC")
    if changes:
        logger.info("Session changes detected: %s", changes)
        send_sync_notification(changes)
    else:
        logger.info("No session changes detected")

def send_sync_notification(changes):
    """Send Discord notification about session updates to all servers."""
    logger.info("Sending sync notification for changes: %s", changes)
    now_utc = datetime.now(utc)
    wib_time = now_utc.astimezone(timezone('Asia/Jakarta'))
    for server in SERVERS:
        embed = {
            "title": "🔄 Trading Sessions Updated",
            "color": 0xffff00,  # Yellow for updates
            "fields": [
                {"name": "🕒 Updated Sessions (UTC)", "value": "\n".join(changes), "inline": False},
                {"name": "🕒 Now (UTC)", "value": format_time_with_offset(now_utc), "inline": False},
                {"name": "🇮🇩 Indonesia (WIB)", "value": format_time_with_offset(wib_time), "inline": False}
            ],
            "timestamp": now_utc.isoformat(),
            "footer": {"text": server["name"], "icon_url": server["icon_url"]}
        }
        payload = {"embeds": [embed]}
        try:
            response = requests.post(server["webhook_url"], json=payload)
            response.raise_for_status()
            logger.info("Sync notification sent successfully to server: %s", server["name"])
        except Exception as e:
            logger.error("Failed to send sync notification to server %s: %s", server["name"], e)

def format_time_with_offset(dt):
    """Format datetime as 'HH:MM DD-MM-YYYY UTC±HH:MM'"""
    offset = dt.strftime('%z')
    return dt.strftime('%H:%M %d-%m-%Y UTC') + offset[:3] + ':' + offset[3:]

# Function to determine the currently active trading session based on the UTC hour
def get_active_session(current_hour_utc):
    """Checks the current UTC hour against the defined session times and returns the name of the active session, or None if no session is active. It handles overnight sessions correctly."""
    for name, (start, end, _, _) in SESSIONS.items():
        if start < end:
            if start <= current_hour_utc < end:
                logger.debug("Active session: %s (%02d:00-%02d:00 UTC)", name, start, end)
                return name
        else:  # Overnight session
            if current_hour_utc >= start or current_hour_utc < end:
                logger.debug("Active session: %s (%02d:00-%02d:00 UTC)", name, start, end)
                return name
    logger.debug("No active session at UTC hour %d", current_hour_utc)
    return None

# Function to send notifications for the start of a specific trading session
def send_notification(session_name):
    """Sends a Discord embed notification for the start of a trading session, including current times in UTC, the session timezone, and Indonesia (WIB). It pings a role if configured."""
    logger.info("Sending notification for %s session start", session_name)
    now_utc = datetime.now(utc)
    start, end, session_tz_name, color = SESSIONS[session_name]
    session_time = now_utc.astimezone(timezone(session_tz_name))
    wib_time = now_utc.astimezone(timezone('Asia/Jakarta'))
    session_range = f"{start:02}:00 → {end:02}:00"

    for server in SERVERS:
        embed = {
            "title": f"{session_name} Trading Session Started",
            "color": color,
            "fields": [
                {"name": "🕒 Session Time Range (UTC)", "value": session_range, "inline": False},
                {"name": "🕒 Now (UTC)", "value": format_time_with_offset(now_utc), "inline": False},
                {"name": f"🌐 {session_tz_name}", "value": format_time_with_offset(session_time), "inline": False},
                {"name": "🇮🇩 Indonesia (WIB)", "value": format_time_with_offset(wib_time), "inline": False}
            ],
            "timestamp": now_utc.isoformat(),
            "footer": {"text": server["name"], "icon_url": server["icon_url"]}
        }
        payload = {"embeds": [embed]}
        if server["role_id"]:
            payload["content"] = f"<@&{server['role_id']}>"
            payload["allowed_mentions"] = {"roles": [server["role_id"]]}
        
        try:
            response = requests.post(server["webhook_url"], json=payload)
            response.raise_for_status()
            logger.info("Session notification for %s sent successfully to server: %s", session_name, server["name"])
        except Exception as e:
            logger.error("Failed to send session notification for %s to server %s: %s", session_name, server["name"], e)

# Function to send an initial startup message to Discord servers with current session info
def send_startup_message():
    """Sends a startup notification to all configured Discord servers, including the current active session, current times in UTC and WIB, and a list of all session hours in WIB."""
    logger.info("Sending startup message")
    now_utc = datetime.now(utc)
    wib = timezone('Asia/Jakarta')
    wib_time = now_utc.astimezone(wib)
    current_hour = now_utc.hour

    active_session = get_active_session(current_hour)

    session_times_wib = []
    for name, (start_utc, end_utc, _, _) in SESSIONS.items():
        today_utc = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
        start_dt_utc = today_utc + timedelta(hours=start_utc)
        end_dt_utc = today_utc + timedelta(hours=end_utc)
        if end_dt_utc <= start_dt_utc:
            end_dt_utc += timedelta(days=1)

        start_wib = start_dt_utc.astimezone(wib).strftime('%H:%M')
        end_wib = end_dt_utc.astimezone(wib).strftime('%H:%M')
        session_times_wib.append(f"{name}: {start_wib} → {end_wib} WIB")

    embed_fields = [
        {"name": "📈 Current Active Session", "value": active_session if active_session else "None", "inline": False},
        {"name": "🕒 Now (UTC)", "value": format_time_with_offset(now_utc), "inline": False},
        {"name": "🇮🇩 Indonesia (WIB)", "value": format_time_with_offset(wib_time), "inline": False},
        {"name": "📅 All Session Hours (WIB)", "value": "\n".join(session_times_wib), "inline": False}
    ]

    for server in SERVERS:
        embed = {
            "title": "✅ Trading Session Notifier Started",
            "color": 0x00ffff,  # Light cyan
            "fields": embed_fields,
            "timestamp": now_utc.isoformat(),
            "footer": {"text": server["name"], "icon_url": server["icon_url"]}
        }
        payload = {"embeds": [embed]}
        
        try:
            response = requests.post(server["webhook_url"], json=payload)
            response.raise_for_status()
            logger.info("Startup message sent successfully to server: %s", server["name"])
        except Exception as e:
            logger.error("Failed to send startup message to server %s: %s", server["name"], e)

# Function to schedule all periodic tasks using APScheduler
def schedule_tasks():
    """Sets up and starts the scheduler for daily session synchronization and individual session start notifications based on UTC times."""
    logger.info("Starting scheduler")
    scheduler = BlockingScheduler(timezone=utc)
    # Daily sync at 06:00 UTC
    scheduler.add_job(sync_sessions, 'cron', hour=6, minute=0)
    # Session start notifications
    for session_name, (hour_utc, _, _, _) in SESSIONS.items():
        scheduler.add_job(send_notification, 'cron', hour=hour_utc, minute=0, args=[session_name])

    try:
        scheduler.start()
    except Exception as e:
        logger.error("Failed to start scheduler: %s", e)

if __name__ == "__main__":
    logger.info("Initializing trading session notifier")
    load_sessions_from_file()  # Load saved sessions on start
    send_startup_message()
    schedule_tasks()