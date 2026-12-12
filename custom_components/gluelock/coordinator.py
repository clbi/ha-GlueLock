"""Data update coordinator for Glue Lock."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GlueApi, GlueAuthError, GlueError
from .const import DOMAIN, EVENT_GLUE, SCAN_INTERVAL, event_type_key

_LOGGER = logging.getLogger(__name__)

type GlueConfigEntry = ConfigEntry[GlueCoordinator]


class GlueCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Polls all locks on the account. Data is keyed by lock id."""

    config_entry: GlueConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: GlueConfigEntry, api: GlueApi
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )
        self.api = api
        # Latest event per lock id, from /v1/events.
        self.last_events: dict[str, dict[str, Any]] = {}
        # Latest app event that names a person, per lock id.
        self.last_agent_events: dict[str, dict[str, Any]] = {}
        self._seen_event_ids: set[str] | None = None

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            locks = await self.api.async_get_locks()
        except GlueAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GlueError as err:
            raise UpdateFailed(str(err)) from err
        try:
            events = await self.api.async_get_events()
        except GlueAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GlueError as err:
            _LOGGER.debug("Could not fetch Glue events: %s", err)
        else:
            self._process_events(events)
        return {lock["id"]: lock for lock in locks if lock.get("id")}

    def _process_events(self, events: list[dict[str, Any]]) -> None:
        """Track the newest events and fire HA events for new ones."""
        events = [e for e in events if isinstance(e.get("device"), dict) and e.get("id")]
        events.sort(key=lambda e: e.get("eventTime") or "")
        first_run = self._seen_event_ids is None
        seen = self._seen_event_ids or set()

        for event in events:
            device = event["device"]
            lock_id = device.get("id")
            if not lock_id:
                continue
            self.last_events[lock_id] = event
            if device.get("agent"):
                self.last_agent_events[lock_id] = event
            if not first_run and event["id"] not in seen:
                agent = device.get("agent") or {}
                self.hass.bus.async_fire(
                    EVENT_GLUE,
                    {
                        "lock_id": lock_id,
                        "lock_name": device.get("name"),
                        "type": event_type_key(device.get("type")),
                        "user": agent.get("name"),
                        "event_time": event.get("eventTime"),
                        "event_id": event["id"],
                    },
                )
        # Only remember ids still returned by the API so the set stays small.
        self._seen_event_ids = {e["id"] for e in events}
