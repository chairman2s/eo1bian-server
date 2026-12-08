"""notify.send_message to the frame: shown over the art for a minute. For the time, urgency or a tag, use the
eo1bian.show_notification action."""

from __future__ import annotations

from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Eo1Error
from .coordinator import Eo1ConfigEntry, ServerCoordinator
from .entity import Eo1Entity


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry, add: AddConfigEntryEntitiesCallback) -> None:
    add([Notify(entry.runtime_data.server_coordinator, entry, "notify")])


class Notify(Eo1Entity[ServerCoordinator], NotifyEntity):
    _attr_supported_features = NotifyEntityFeature.TITLE

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        try:
            await self.coordinator.server.notify(message, title=title)
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e
        await self.coordinator.async_request_refresh()
