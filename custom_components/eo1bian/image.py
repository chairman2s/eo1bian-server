"""The art the frame is showing now, as the server sends it (no notification, no titles)."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.image import ImageEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import Eo1Error
from .coordinator import Eo1ConfigEntry, ServerCoordinator
from .entity import Eo1Entity


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([NowShowing(hass, entry.runtime_data.server_coordinator, entry, "now_showing_image")])


class NowShowing(Eo1Entity[ServerCoordinator], ImageEntity):
    _attr_content_type = "image/jpeg"

    def __init__(self, hass: HomeAssistant, coordinator: ServerCoordinator, entry: Eo1ConfigEntry, key: str) -> None:
        Eo1Entity.__init__(self, coordinator, entry, key)
        ImageEntity.__init__(self, hass)
        self._shown: str | None = None
        self._check()

    def _now(self) -> dict | None:
        return (self.coordinator.data or {}).get("now")

    def _check(self) -> None:
        now = self._now()
        key = now["preview"] if now else None
        if key != self._shown:
            self._shown = key
            self._attr_image_last_updated = dt_util.utcnow()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._check()
        super()._handle_coordinator_update()

    @property
    def image_last_updated(self) -> datetime | None:
        return self._attr_image_last_updated

    async def async_image(self) -> bytes | None:
        now = self._now()
        if not now:
            return None
        try:
            return await self.coordinator.server.image(now["preview"])
        except Eo1Error:
            return None
