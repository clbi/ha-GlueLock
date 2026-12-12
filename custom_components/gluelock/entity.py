"""Base entity for Glue Lock."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GlueCoordinator


class GlueEntity(CoordinatorEntity[GlueCoordinator]):
    """Entity tied to one Glue lock."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GlueCoordinator, lock_id: str, key: str) -> None:
        super().__init__(coordinator)
        self._lock_id = lock_id
        self._attr_unique_id = f"{lock_id}_{key}"
        lock = self.lock
        serial = lock.get("serialNumber") or ""
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, lock_id)},
            name=lock.get("description") or serial or lock_id,
            manufacturer="Glue",
            model=serial[:5] or None,
            serial_number=serial or None,
            sw_version=lock.get("firmwareVersion"),
        )

    @property
    def lock(self) -> dict[str, Any]:
        """Latest data for this lock."""
        return self.coordinator.data.get(self._lock_id, {})

    @property
    def available(self) -> bool:
        return super().available and self._lock_id in self.coordinator.data
