"""What is showing (title, album, time left, what comes next), and the frame's room light and temperature."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import LIGHT_LUX, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import media_url
from .coordinator import Eo1ConfigEntry, FrameCoordinator, ServerCoordinator
from .entity import Eo1Entity


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    data = entry.runtime_data
    entities: list[SensorEntity] = [NowShowing(data.server_coordinator, entry, "now_showing")]
    if data.frame_coordinator:
        entities += [
            FrameValue(data.frame_coordinator, entry, "room_light", "lux", SensorDeviceClass.ILLUMINANCE, LIGHT_LUX),
            FrameValue(
                data.frame_coordinator,
                entry,
                "temperature",
                "temp",
                SensorDeviceClass.TEMPERATURE,
                UnitOfTemperature.CELSIUS,
                EntityCategory.DIAGNOSTIC,
            ),
        ]
    add(entities)


class NowShowing(Eo1Entity[ServerCoordinator], SensorEntity):
    """The title of the art on screen; a notification over it is in the attributes."""

    @property
    def native_value(self) -> str | None:
        now = (self.coordinator.data or {}).get("now")
        return (now.get("title") or "Untitled")[:255] if now else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        d = self.coordinator.data or {}
        now, nxt = d.get("now") or {}, d.get("next") or {}
        note = (d.get("notification") or {}).get("showing")
        base = self.coordinator.server.base
        return {
            "album": now.get("album"),
            "kind": now.get("kind"),
            "id": now.get("id"),
            "picture_url": media_url(base, now.get("preview")),
            "seconds_left": now.get("remaining_s"),
            "next_title": nxt.get("title"),
            "next_album": nxt.get("album"),
            "notification": (note.get("title") or note.get("message")) if note else None,
            "notifications_waiting": (d.get("notification") or {}).get("waiting", 0),
        }


class FrameValue(Eo1Entity[FrameCoordinator], SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry, key, field, device_class, unit, category=None) -> None:
        super().__init__(coordinator, entry, key)
        self._field = field
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_entity_category = category

    @property
    def native_value(self) -> float | None:
        v = (self.coordinator.data or {}).get(self._field)
        return round(float(v), 1) if v is not None else None
