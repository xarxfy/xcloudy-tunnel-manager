"""Sensors: tunnel status, active connections and routes."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import is_catch_all, rule_to_route
from .const import STATUS_OPTIONS
from .coordinator import XCloudyConfigEntry, XCloudyCoordinator
from .entity import XCloudyEntity, setup_tunnel_entities
from .timer import AutoOffTimer

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: XCloudyConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    setup_tunnel_entities(entry, async_add_entities, [StatusSensor, ConnectionsSensor, RoutesSensor])
    coordinator = entry.runtime_data
    timers = coordinator.timers.timers if coordinator.timers else {}
    async_add_entities(
        AutoOffSensor(coordinator, tid, timer) for tid, timer in timers.items() if tid in (coordinator.data or {})
    )


class AutoOffSensor(XCloudyEntity, SensorEntity):
    """When the tunnel will be switched off automatically (unknown = no timer running)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str, timer: AutoOffTimer) -> None:
        super().__init__(coordinator, tunnel_id, "auto_off_at")
        self._timer = timer

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._timer.add_listener(self.async_write_ha_state))

    @property
    def native_value(self) -> datetime | None:
        return self._timer.off_at

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "role": "auto_off",
            "tunnel_id": self.tunnel_id,
            "duration_minutes": self._timer.duration,
            "warn_minutes": self._timer.warn_minutes,
            "extend_minutes": self._timer.extend_minutes,
            "started_at": self._timer.started_at.isoformat() if self._timer.started_at else None,
        }


class StatusSensor(XCloudyEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATUS_OPTIONS

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str) -> None:
        super().__init__(coordinator, tunnel_id, "status")

    @property
    def native_value(self) -> str | None:
        status = self.tunnel.get("status")
        return status if status in STATUS_OPTIONS else None


class ConnectionsSensor(XCloudyEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"connections"})

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str) -> None:
        super().__init__(coordinator, tunnel_id, "connections")

    @property
    def native_value(self) -> int:
        return len(self.tunnel.get("connections") or [])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "connections": [
                {
                    "colo": c.get("colo_name"),
                    "origin_ip": c.get("origin_ip"),
                    "client_version": c.get("client_version"),
                    "opened_at": c.get("opened_at"),
                }
                for c in self.tunnel.get("connections") or []
            ]
        }


class RoutesSensor(XCloudyEntity, SensorEntity):
    """State = number of routes; attributes carry the full route list for the dashboard card."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset(
        {"routes", "catch_all", "tunnel_id", "tunnel_name", "tunnel_status", "config_src", "connections", "account_id", "domain"}
    )

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str) -> None:
        super().__init__(coordinator, tunnel_id, "routes")

    @property
    def native_value(self) -> int:
        return sum(1 for r in self.ingress if not is_catch_all(r))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        catch_all = next((r for r in self.ingress if is_catch_all(r)), None)
        return {
            "tunnel_id": self.tunnel_id,
            "tunnel_name": self.tunnel.get("name"),
            "tunnel_status": self.tunnel.get("status"),
            "config_src": self.tunnel.get("config_src"),
            "connections": len(self.tunnel.get("connections") or []),
            "account_id": self.coordinator.account_id,
            "domain": self.coordinator.domains.get(self.tunnel_id),
            "catch_all": catch_all.get("service") if catch_all else None,
            "routes": [rule_to_route(r) for r in self.ingress if not is_catch_all(r)],
        }
