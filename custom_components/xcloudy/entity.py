"""Base entity: one device per tunnel."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import XCloudyConfigEntry, XCloudyCoordinator


class XCloudyEntity(CoordinatorEntity[XCloudyCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str, key: str) -> None:
        super().__init__(coordinator)
        self.tunnel_id = tunnel_id
        self._attr_unique_id = f"{tunnel_id}_{key}"
        self._attr_translation_key = key
        tunnel = coordinator.data[tunnel_id]["tunnel"]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, tunnel_id)},
            name=tunnel.get("name") or tunnel_id,
            manufacturer="Cloudflare",
            model="Cloudflare Tunnel",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://one.dash.cloudflare.com/",
        )

    @property
    def available(self) -> bool:
        return super().available and bool(self.coordinator.data) and self.tunnel_id in self.coordinator.data

    @property
    def tunnel(self) -> dict[str, Any]:
        return self.coordinator.data[self.tunnel_id]["tunnel"]

    @property
    def ingress(self) -> list[dict]:
        return self.coordinator.data[self.tunnel_id]["ingress"]


def setup_tunnel_entities(
    entry: XCloudyConfigEntry,
    async_add_entities: Callable[[list[Entity]], None],
    factories: list[Callable[[XCloudyCoordinator, str], Entity]],
) -> None:
    """Add entities for every tunnel, including tunnels created later in Cloudflare."""
    coordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new = [tid for tid in (coordinator.data or {}) if tid not in known]
        if not new:
            return
        known.update(new)
        async_add_entities([factory(coordinator, tid) for tid in new for factory in factories])

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))
