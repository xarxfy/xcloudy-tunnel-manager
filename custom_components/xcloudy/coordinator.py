"""Data coordinator: polls all tunnels of the account and their ingress config."""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CloudflareApi, CloudflareAuthError, CloudflareError, RouteManager
from .const import CONF_ACCOUNT_ID, CONF_DOMAINS, DOMAIN, SCAN_INTERVAL

if TYPE_CHECKING:
    from .timer import TimerManager

_LOGGER = logging.getLogger(__name__)

type XCloudyConfigEntry = ConfigEntry[XCloudyCoordinator]


class XCloudyCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """data = {tunnel_id: {"tunnel": {...}, "ingress": [...]}}"""

    config_entry: XCloudyConfigEntry

    def __init__(self, hass: HomeAssistant, entry: XCloudyConfigEntry, api: CloudflareApi) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.api = api
        self.account_id: str = entry.data[CONF_ACCOUNT_ID]
        self.routes = RouteManager(api, self.account_id)
        self.timers: TimerManager | None = None
        self.domains: dict[str, str] = dict(entry.options.get(CONF_DOMAINS, {}))

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            tunnels = await self.api.list_tunnels(self.account_id)
            configs = await asyncio.gather(
                *(self.api.get_config(self.account_id, t["id"]) for t in tunnels)
            )
        except CloudflareAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except CloudflareError as err:
            raise UpdateFailed(str(err)) from err
        return {t["id"]: {"tunnel": t, "ingress": c.get("ingress", [])} for t, c in zip(tunnels, configs)}

    def apply_ingress(self, tunnel_id: str, ingress: list[dict]) -> None:
        """Push a freshly written ingress to entities without waiting for the next poll."""
        if not self.data or tunnel_id not in self.data:
            return
        data = dict(self.data)
        data[tunnel_id] = {**data[tunnel_id], "ingress": ingress}
        self.async_set_updated_data(data)

    def complete_hostname(self, tunnel_id: str, hostname: str | None) -> str | None:
        """'app' -> 'app.<tunnel domain>', '@' -> '<tunnel domain>'; full hostnames stay as they are."""
        domain = self.domains.get(tunnel_id)
        if not hostname or not domain:
            return hostname
        host = hostname.strip()
        if host == "@":
            return domain
        return host if "." in host else f"{host}.{domain}"

    def find_tunnel(self, tunnel: str) -> str | None:
        """Resolve a tunnel by ID or (case-insensitive) name."""
        if not self.data:
            return None
        key = tunnel.strip().lower()
        if key in self.data:
            return key
        for tid, item in self.data.items():
            if (item["tunnel"].get("name") or "").lower() == key:
                return tid
        return None
