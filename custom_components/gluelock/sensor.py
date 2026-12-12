"""Sensor platform for Glue Lock."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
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
        GlueBatterySensor(coordinator, lock_id) for lock_id in coordinator.data
    )


class GlueBatterySensor(GlueEntity, SensorEntity):
    """Battery level of a Glue lock."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: GlueCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id, "battery")

    @property
    def native_value(self) -> int | None:
        return self.lock.get("batteryStatus")
