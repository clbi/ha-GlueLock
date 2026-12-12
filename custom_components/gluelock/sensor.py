"""Sensor platform for Glue Lock."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import EVENT_TYPES
from .coordinator import GlueConfigEntry, GlueCoordinator
from .entity import GlueEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GlueConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = []
    for lock_id in coordinator.data:
        entities += [
            GlueBatterySensor(coordinator, lock_id),
            GlueLastEventSensor(coordinator, lock_id),
            GlueLastUserSensor(coordinator, lock_id),
        ]
    async_add_entities(entities)


def _event_attrs(event: dict[str, Any] | None) -> dict[str, Any]:
    if not event:
        return {}
    agent = event["device"].get("agent") or {}
    return {
        "user": agent.get("name"),
        "event_time": event.get("eventTime"),
        "event_id": event.get("id"),
    }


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


class GlueLastEventSensor(GlueEntity, SensorEntity):
    """Type of the most recent event on the lock."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = EVENT_TYPES
    _attr_translation_key = "last_event"

    def __init__(self, coordinator: GlueCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id, "last_event")

    @property
    def _event(self) -> dict[str, Any] | None:
        return self.coordinator.last_events.get(self._lock_id)

    @property
    def native_value(self) -> str | None:
        event = self._event
        if event:
            value = event["device"].get("type")
        else:
            value = (self.lock.get("lastLockEvent") or {}).get("eventType")
        if value is None:
            return None
        return value if value in EVENT_TYPES else "unknown"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if self._event:
            return _event_attrs(self._event)
        last = self.lock.get("lastLockEvent") or {}
        return {"event_time": last.get("eventTime")} if last else {}


class GlueLastUserSensor(GlueEntity, SensorEntity):
    """Name of the last person who operated the lock from the app."""

    _attr_translation_key = "last_user"

    def __init__(self, coordinator: GlueCoordinator, lock_id: str) -> None:
        super().__init__(coordinator, lock_id, "last_user")

    @property
    def _event(self) -> dict[str, Any] | None:
        return self.coordinator.last_agent_events.get(self._lock_id)

    @property
    def native_value(self) -> str | None:
        event = self._event
        return (event["device"].get("agent") or {}).get("name") if event else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        event = self._event
        if not event:
            return {}
        return {
            "type": event["device"].get("type"),
            "event_time": event.get("eventTime"),
        }
