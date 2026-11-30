"""Number: auto-off duration per controlled tunnel."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import XCloudyConfigEntry, XCloudyCoordinator
from .entity import XCloudyEntity
from .timer import AutoOffTimer

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant, entry: XCloudyConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    timers = coordinator.timers.timers if coordinator.timers else {}
    async_add_entities(
        AutoOffDuration(coordinator, tid, timer) for tid, timer in timers.items() if tid in (coordinator.data or {})
    )


class AutoOffDuration(XCloudyEntity, NumberEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = 0
    _attr_native_max_value = 1440
    _attr_native_step = 5
    _attr_mode = NumberMode.BOX
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str, timer: AutoOffTimer) -> None:
        super().__init__(coordinator, tunnel_id, "auto_off")
        self._timer = timer

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._timer.add_listener(self.async_write_ha_state))

    @property
    def available(self) -> bool:
        return True

    @property
    def native_value(self) -> float:
        return self._timer.duration

    @callback
    def _set(self, value: float) -> None:
        self._timer.set_duration(int(value))

    async def async_set_native_value(self, value: float) -> None:
        self._set(value)
