"""The EO1 frame: eo1bian-server (what plays, albums, notifications) and the frame's own agent (screen)."""

from __future__ import annotations

import base64

import aiohttp
import voluptuous as vol
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import Eo1Error, Frame, Server
from .const import CONF_FRAME, CONF_FRAME_TOKEN, CONF_NOTIFY_KEY, CONF_SERVER, DOMAIN
from .coordinator import Eo1ConfigEntry, Eo1Data, FrameCoordinator, ServerCoordinator

PLATFORMS = [
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.IMAGE,
    Platform.LIGHT,
    Platform.NOTIFY,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_NOTIFY = "show_notification"
SERVICE_CLEAR = "clear_notification"
SERVICE_PICTURE = "show_picture"
MAX_PICTURE_BYTES = 10 * 1024 * 1024
ATTR_ENTRY = "config_entry_id"

NOTIFY_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY): cv.string,
        vol.Required("message"): vol.All(cv.string, vol.Length(min=1, max=1000)),
        vol.Optional("title"): vol.All(cv.string, vol.Length(max=200)),
        vol.Optional("seconds"): vol.All(vol.Coerce(float), vol.Range(min=5, max=3600)),
        vol.Optional("urgent"): cv.boolean,
        vol.Optional("tag"): vol.All(cv.string, vol.Length(max=100)),
    }
)
PICTURE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ENTRY): cv.string,
        vol.Exclusive("entity_id", "source"): cv.entity_domain(["camera", "image"]),
        vol.Exclusive("url", "source"): vol.All(cv.url, vol.Match(r"^https?://")),
        vol.Optional("title"): vol.All(cv.string, vol.Length(max=200)),
        vol.Optional("message"): vol.All(cv.string, vol.Length(max=1000)),
        vol.Optional("seconds"): vol.All(vol.Coerce(float), vol.Range(min=5, max=3600)),
        vol.Optional("urgent"): cv.boolean,
        vol.Optional("tag"): vol.All(cv.string, vol.Length(max=100)),
    }
)
CLEAR_SCHEMA = vol.Schema({vol.Optional(ATTR_ENTRY): cv.string, vol.Optional("tag"): cv.string})


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async def _server(call: ServiceCall) -> Server:
        entries = [e for e in hass.config_entries.async_loaded_entries(DOMAIN)]
        if ATTR_ENTRY in call.data:
            entries = [e for e in entries if e.entry_id == call.data[ATTR_ENTRY]]
        if len(entries) != 1:
            raise ServiceValidationError("choose the frame: config_entry_id")
        return entries[0].runtime_data.server

    async def show(call: ServiceCall) -> None:
        fields = {k: v for k, v in call.data.items() if k not in (ATTR_ENTRY, "message")}
        try:
            await (await _server(call)).notify(call.data["message"], **fields)
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e

    async def clear(call: ServiceCall) -> None:
        try:
            await (await _server(call)).clear(call.data.get("tag"))
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e

    async def picture(call: ServiceCall) -> None:
        data = await _picture(hass, call)
        fields = {k: v for k, v in call.data.items() if k not in (ATTR_ENTRY, "entity_id", "url", "message")}
        try:
            await (await _server(call)).notify(
                call.data.get("message", ""), picture=base64.b64encode(data).decode(), **fields
            )
        except Eo1Error as e:
            raise HomeAssistantError(str(e)) from e

    hass.services.async_register(DOMAIN, SERVICE_NOTIFY, show, schema=NOTIFY_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_PICTURE, picture, schema=PICTURE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_CLEAR, clear, schema=CLEAR_SCHEMA)
    return True


async def _picture(hass: HomeAssistant, call: ServiceCall) -> bytes:
    """The picture to show: a camera's snapshot, an image entity's picture, or one fetched from a URL."""
    if entity_id := call.data.get("entity_id"):
        try:
            if entity_id.startswith("camera."):
                from homeassistant.components.camera import async_get_image as get
            else:
                from homeassistant.components.image import async_get_image as get
            content = (await get(hass, entity_id)).content
        except HomeAssistantError as e:
            raise HomeAssistantError(f"no picture from {entity_id}: {e}") from e
    elif url := call.data.get("url"):
        try:
            async with async_get_clientsession(hass).get(url, timeout=aiohttp.ClientTimeout(total=15)) as r:
                r.raise_for_status()
                content = await r.content.read(MAX_PICTURE_BYTES + 1)
        except (aiohttp.ClientError, TimeoutError) as e:
            raise HomeAssistantError(f"cannot fetch {url}: {e}") from e
    else:
        raise ServiceValidationError("give a camera or image entity, or a url")
    if len(content) > MAX_PICTURE_BYTES:
        raise ServiceValidationError("the picture is larger than 10 MB")
    return content


async def async_setup_entry(hass: HomeAssistant, entry: Eo1ConfigEntry) -> bool:
    session = async_get_clientsession(hass)
    server = Server(session, entry.data[CONF_SERVER], entry.data.get(CONF_NOTIFY_KEY, ""))
    server_coordinator = ServerCoordinator(hass, entry, server)
    await server_coordinator.async_config_entry_first_refresh()
    data = Eo1Data(server, server_coordinator)

    host = entry.data.get(CONF_FRAME)
    token = entry.data.get(CONF_FRAME_TOKEN)
    if host and token:
        data.frame = Frame(session, host, token)
        data.frame_coordinator = FrameCoordinator(hass, entry, data.frame)
        # not first_refresh: a frame that is away must not hold up the server's entities; its own show
        # unavailable until it answers
        await data.frame_coordinator.async_refresh()

    entry.runtime_data = data
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Eo1ConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
