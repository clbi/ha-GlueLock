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
    "localLock",
    "localUnlock",
    "remoteLock",
    "remoteUnlock",
    "manualLock",
    "manualUnlock",
    "pressAndGo",
    "unknown",
]
