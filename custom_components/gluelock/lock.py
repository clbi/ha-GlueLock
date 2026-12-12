"""Lock platform for Glue Lock."""

from __future__ import annotations

from typing import Any

from homeassistant.components.lock import LockEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import GlueError
from .const import LOCKED_EVENTS, UNLOCKED_EVENTS
from .coordinator import GlueConfigEntry, GlueCoordinator
from .entity import GlueEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlueConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(GlueLock(coordinator, lock_id) for lock_id in coordinator.data)


class GlueLock(GlueEntity, LockEntity):
    """A Glue smart lock."""

    _attr_name = None

    def __init__(self, coordinator: GlueCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id, "lock")
        self._pending: str | None = None

    @property
    def is_locked(self) -> bool | None:
        event = (self.lock.get("lastLockEvent") or {}).get("eventType")
        if event in LOCKED_EVENTS:
            return True
        if event in UNLOCKED_EVENTS:
            return False
        return None

    @property
    def is_locking(self) -> bool:
        return self._pending == "lock"

    @property
    def is_unlocking(self) -> bool:
        return self._pending == "unlock"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last = self.lock.get("lastLockEvent") or {}
        return {
            "last_event": last.get("eventType"),
            "last_event_time": last.get("eventTime"),
        }

    async def async_lock(self, **kwargs: Any) -> None:
        await self._operate("lock")

    async def async_unlock(self, **kwargs: Any) -> None:
        await self._operate("unlock")

    async def _operate(self, operation: str) -> None:
        self._pending = operation
        self.async_write_ha_state()
        try:
            await self.coordinator.api.async_operate(self._lock_id, operation)
        except GlueError as err:
            raise HomeAssistantError(
                f"Could not {operation} {self.device_info['name']}: {err}"
            ) from err
        finally:
            self._pending = None
            self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
