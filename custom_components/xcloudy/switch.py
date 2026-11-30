"""Switch to start/stop cloudflared via SSH. State follows the real tunnel status at Cloudflare."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_call_later

from .const import CONF_CONTROL, CONNECTED_STATES, DOMAIN
from .coordinator import XCloudyConfigEntry, XCloudyCoordinator
from .entity import XCloudyEntity
from .ssh import SshError, run_ssh

PARALLEL_UPDATES = 1
PENDING_TIMEOUT = 90          # s to wait for Cloudflare to reflect the new state
REFRESH_AFTER = (5, 12, 25, 45, 70, 95)


async def async_setup_entry(
    hass: HomeAssistant, entry: XCloudyConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    controls: dict[str, dict] = entry.options.get(CONF_CONTROL, {})

    # drop control entities (switch, auto-off number/sensor) whose control was removed in the options
    registry = er.async_get(hass)
    for ent in er.async_entries_for_config_entry(registry, entry.entry_id):
        for suffix in ("_tunnel", "_auto_off", "_auto_off_at"):
            if ent.unique_id.endswith(suffix) and ent.unique_id.removesuffix(suffix) not in controls:
                registry.async_remove(ent.entity_id)
                break

    known: set[str] = set()

    @callback
    def _add_new() -> None:
        new = [tid for tid in controls if tid in (coordinator.data or {}) and tid not in known]
        if new:
            known.update(new)
            async_add_entities([TunnelSwitch(coordinator, tid, controls[tid]) for tid in new])

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class TunnelSwitch(XCloudyEntity, SwitchEntity):
    _attr_device_class = SwitchDeviceClass.SWITCH

    def __init__(self, coordinator: XCloudyCoordinator, tunnel_id: str, control: dict[str, Any]) -> None:
        super().__init__(coordinator, tunnel_id, "tunnel")
        self._control = control
        self._pending: tuple[bool, float] | None = None
        self._unsubs: list = []

    @property
    def available(self) -> bool:
        # stay usable on the last known data even if Cloudflare is briefly unreachable
        return bool(self.coordinator.data) and self.tunnel_id in self.coordinator.data

    def _actual(self) -> bool:
        return self.tunnel.get("status") in CONNECTED_STATES

    @property
    def is_on(self) -> bool:
        if self._pending:
            target, deadline = self._pending
            if self._actual() == target or time.monotonic() > deadline:
                self._pending = None
            else:
                return target
        return self._actual()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        pending = None
        if self._pending and self._actual() != self._pending[0] and time.monotonic() <= self._pending[1]:
            pending = "starting" if self._pending[0] else "stopping"
        return {"host": self._control.get("host"), "pending": pending}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._switch(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._switch(False)

    async def _switch(self, on: bool) -> None:
        command = self._control["start_command" if on else "stop_command"]
        try:
            await run_ssh(self.hass, self._control, command)
        except SshError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="ssh_failed", translation_placeholders={"message": str(err)}
            ) from err
        self._pending = (on, time.monotonic() + PENDING_TIMEOUT)
        if (timer := self.coordinator.timers and self.coordinator.timers.timers.get(self.tunnel_id)) is not None:
            if on:
                timer.start()
            else:
                timer.cancel()
        self.async_write_ha_state()
        self._cancel_refreshes()
        self._unsubs = [async_call_later(self.hass, delay, self._refresh) for delay in REFRESH_AFTER]

    async def _refresh(self, _now: Any) -> None:
        await self.coordinator.async_request_refresh()
        self.async_write_ha_state()

    def _cancel_refreshes(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    async def async_will_remove_from_hass(self) -> None:
        self._cancel_refreshes()
        await super().async_will_remove_from_hass()
