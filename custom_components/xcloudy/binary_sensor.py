"""Binary sensor: is the tunnel connected?"""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONNECTED_STATES
from .coordinator import XCloudyConfigEntry, XCloudyCoordinator
from .entity import XCloudyEntity, setup_tunnel_entities

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: XCloudyConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    setup_tunnel_entities(entry, async_add_entities, [ConnectedSensor])


class ConnectedSensor(XCloudyEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str) -> None:
        super().__init__(coordinator, tunnel_id, "connected")

    @property
    def is_on(self) -> bool:
        return self.tunnel.get("status") in CONNECTED_STATES
