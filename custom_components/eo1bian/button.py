"""Next and previous: on to the next item in the cycle, or back (a notification on screen is dismissed)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Eo1Error
from .coordinator import Eo1ConfigEntry, ServerCoordinator
from .entity import Eo1Entity


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data.server_coordinator
    add([Step(c, entry, "next"), Step(c, entry, "previous")])


class Step(Eo1Entity[ServerCoordinator], ButtonEntity):
    async def async_press(self) -> None:
        server = self.coordinator.server
        try:
            await (server.next() if self._attr_translation_key == "next" else server.prev())
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e
        await self.coordinator.async_request_refresh()
