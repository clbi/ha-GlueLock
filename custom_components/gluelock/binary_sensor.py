"""Binary sensor platform for Glue Lock."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GlueConfigEntry, GlueCoordinator
from .entity import GlueEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlueConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        GlueConnectivitySensor(coordinator, lock_id) for lock_id in coordinator.data
    )


class GlueConnectivitySensor(GlueEntity, BinarySensorEntity):
    """Whether the lock is connected to the Glue cloud."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: GlueCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id, "connection")

    @property
    def is_on(self) -> bool:
        return self.lock.get("connectionStatus") in ("connected", "busy")

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"connection_status": self.lock.get("connectionStatus")}
