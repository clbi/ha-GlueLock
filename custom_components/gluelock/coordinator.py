"""Data update coordinator for Glue Lock."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import GlueApi, GlueAuthError, GlueError
from .const import DOMAIN, SCAN_INTERVAL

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

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            locks = await self.api.async_get_locks()
        except GlueAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GlueError as err:
            raise UpdateFailed(str(err)) from err
        return {lock["id"]: lock for lock in locks if lock.get("id")}
