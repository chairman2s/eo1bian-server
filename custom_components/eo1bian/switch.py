"""Album switches (on the server) and automatic brightness (on the frame)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import slugify

from .api import Eo1Error
from .coordinator import Eo1ConfigEntry, FrameCoordinator, ServerCoordinator
from .entity import Eo1Entity


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    data = entry.runtime_data
    if data.frame_coordinator:
        add([AutoBrightness(data.frame_coordinator, entry, "auto_brightness")])

    known: set[str] = set()

    @callback
    def add_albums() -> None:  # albums added to the library later get a switch too
        names = {a["name"] for a in (data.server_coordinator.data or {}).get("albums", [])}
        new = sorted(names - known)
        known.update(new)
        if new:
            add([Album(data.server_coordinator, entry, name) for name in new])

    add_albums()
    entry.async_on_unload(data.server_coordinator.async_add_listener(add_albums))


class Album(Eo1Entity[ServerCoordinator], SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: ServerCoordinator, entry: Eo1ConfigEntry, name: str) -> None:
        super().__init__(coordinator, entry, f"album_{slugify(name)}")
        self._album = name
        self._attr_translation_key = "album"
        self._attr_translation_placeholders = {"album": name}

    def _info(self) -> dict[str, Any] | None:
        return next((a for a in (self.coordinator.data or {}).get("albums", []) if a["name"] == self._album), None)

    @property
    def available(self) -> bool:
        return super().available and self._info() is not None

    @property
    def is_on(self) -> bool:
        return bool((self._info() or {}).get("enabled"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        a = self._info() or {}
        return {k: a.get(k) for k in ("ready", "waiting", "rejected")}

    async def _set(self, on: bool) -> None:
        try:
            await self.coordinator.server.set_album(self._album, on)
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)


class AutoBrightness(Eo1Entity[FrameCoordinator], SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        return bool((self.coordinator.data or {}).get("auto"))

    async def _set(self, on: bool) -> None:
        try:
            await self.coordinator.frame.cmd("autoBrightness", value="on" if on else "off")
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)
