"""Constants for the Glue Lock integration."""

from datetime import timedelta

DOMAIN = "gluelock"

API_URL = "https://user-api.gluehome.com"
API_KEY_NAME = "home-assistant"
API_SCOPES = ["locks.write", "locks.read", "events.read"]

SCAN_INTERVAL = timedelta(seconds=60)

# Events that leave the lock locked / unlocked.
LOCKED_EVENTS = {"localLock", "remoteLock", "manualLock", "pressAndGo"}
UNLOCKED_EVENTS = {"localUnlock", "remoteUnlock", "manualUnlock"}

EVENT_GLUE = f"{DOMAIN}_event"

EVENT_TYPES = [
    "local_lock",
    "local_unlock",
    "remote_lock",
    "remote_unlock",
    "manual_lock",
    "manual_unlock",
    "press_and_go",
    "unknown",
]


def event_type_key(api_type: str | None) -> str | None:
    """Map an API event type such as 'pressAndGo' to 'press_and_go'."""
    if api_type is None:
        return None
    key = "".join(f"_{c.lower()}" if c.isupper() else c for c in api_type)
    return key if key in EVENT_TYPES else "unknown"
