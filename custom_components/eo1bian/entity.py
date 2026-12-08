"""Shared base for the integration's entities: one device, the EO1 frame."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .const import DOMAIN
from .coordinator import Eo1ConfigEntry


def device_info(entry: Eo1ConfigEntry) -> DeviceInfo:
    data = entry.runtime_data
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="EO1 frame",
        manufacturer="Electric Objects",
        model="EO1 (eo1bian)",
        configuration_url=data.server.base + "/",
    )


class Eo1Entity[C: DataUpdateCoordinator](CoordinatorEntity[C]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: C, entry: Eo1ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = device_info(entry)
        self._attr_translation_key = key
