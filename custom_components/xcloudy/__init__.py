"""xCloudy Tunnel Manager – manage Cloudflare Tunnel routes from Home Assistant."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import CONF_API_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import CloudflareApi
from .const import CARD_URL, DOMAIN
from .coordinator import XCloudyConfigEntry, XCloudyCoordinator
from .services import async_setup_services
from .timer import TimerManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
CARD_FILE = Path(__file__).parent / "frontend" / "xcloudy-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the Lovelace card and the domain services once."""
    async_setup_services(hass)
    if hass.http is not None:
        digest = await hass.async_add_executor_job(
            lambda: hashlib.sha256(CARD_FILE.read_bytes()).hexdigest()[:10]
        )
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL, str(CARD_FILE), cache_headers=True)]
        )
        add_extra_js_url(hass, f"{CARD_URL}?v={digest}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: XCloudyConfigEntry) -> bool:
    api = CloudflareApi(async_get_clientsession(hass), entry.data[CONF_API_TOKEN])
    coordinator = XCloudyCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    coordinator.timers = TimerManager(hass, entry, coordinator)
    await coordinator.timers.async_setup()
    entry.async_on_unload(coordinator.timers.async_unload)
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: XCloudyConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: XCloudyConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
