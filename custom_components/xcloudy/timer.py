"""Auto-off timer per controlled tunnel: turns the tunnel off after a set time, warns before."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CONTROL,
    CONNECTED_STATES,
    DEFAULT_AUTO_OFF,
    DEFAULT_EXTEND,
    DEFAULT_WARN,
    DOMAIN,
    EVENT_AUTO_OFF,
    EVENT_AUTO_OFF_FAILED,
    EVENT_AUTO_OFF_WARNING,
)

if TYPE_CHECKING:
    from .coordinator import XCloudyConfigEntry, XCloudyCoordinator

_LOGGER = logging.getLogger(__name__)


class AutoOffTimer:
    def __init__(self, manager: TimerManager, tunnel_id: str, control: dict[str, Any], stored: dict[str, Any]) -> None:
        self.manager = manager
        self.hass = manager.hass
        self.tunnel_id = tunnel_id
        self.warn_minutes = int(control.get("warn_minutes", DEFAULT_WARN))
        self.extend_minutes = int(control.get("extend_minutes", DEFAULT_EXTEND))
        self.duration = int(stored.get("duration", DEFAULT_AUTO_OFF))
        self.off_at: datetime | None = dt_util.parse_datetime(stored["off_at"]) if stored.get("off_at") else None
        self.started_at: datetime | None = dt_util.parse_datetime(stored["started_at"]) if stored.get("started_at") else None
        self.warned = bool(stored.get("warned"))
        self._prev_connected: bool | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._listeners: list[Callable[[], None]] = []

    # ---------------------------------------------------------------- state
    def as_dict(self) -> dict[str, Any]:
        return {
            "duration": self.duration,
            "off_at": self.off_at.isoformat() if self.off_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "warned": self.warned,
        }

    @property
    def tunnel_name(self) -> str:
        data = (self.manager.coordinator.data or {}).get(self.tunnel_id) or {}
        return (data.get("tunnel") or {}).get("name") or self.tunnel_id

    def connected(self) -> bool:
        data = (self.manager.coordinator.data or {}).get(self.tunnel_id)
        return bool(data) and data["tunnel"].get("status") in CONNECTED_STATES

    def switch_entity_id(self) -> str | None:
        return er.async_get(self.hass).async_get_entity_id("switch", DOMAIN, f"{self.tunnel_id}_tunnel")

    @callback
    def add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    @callback
    def _changed(self) -> None:
        self.manager.save()
        for listener in list(self._listeners):
            listener()

    # ---------------------------------------------------------------- lifecycle
    @callback
    def resume(self) -> None:
        self._prev_connected = self.connected()
        if self.off_at and not self._prev_connected:
            self.off_at = self.started_at = None          # went off while HA was down
            self._changed()
        elif self.off_at:
            self._schedule()
        elif self._prev_connected and self.duration > 0:
            self.start()

    @callback
    def on_coordinator_update(self) -> None:
        now_connected = self.connected()
        if self._prev_connected and not now_connected and self.off_at:
            self.cancel()                                  # turned off elsewhere
        elif self._prev_connected is False and now_connected and not self.off_at and self.duration > 0:
            self.start()                                   # turned on elsewhere
        self._prev_connected = now_connected

    @callback
    def start(self, minutes: int | None = None) -> None:
        minutes = self.duration if minutes is None else minutes
        if minutes <= 0:
            self.cancel()
            return
        now = dt_util.utcnow()
        self.started_at = now
        self.off_at = now + timedelta(minutes=minutes)
        self.warned = False
        self._schedule()
        self._changed()

    @callback
    def extend(self, minutes: int | None = None) -> datetime:
        minutes = self.extend_minutes if minutes is None else minutes
        now = dt_util.utcnow()
        base = max(self.off_at or now, now)
        self.off_at = base + timedelta(minutes=minutes)
        self.started_at = self.started_at or now
        self.warned = self.off_at - now <= timedelta(minutes=self.warn_minutes)
        self._schedule()
        self._changed()
        return self.off_at

    @callback
    def set_duration(self, minutes: int) -> None:
        self.duration = minutes
        if self.off_at and self.started_at:
            if minutes <= 0:
                self.cancel()
                return
            now = dt_util.utcnow()
            self.off_at = max(self.started_at + timedelta(minutes=minutes), now + timedelta(minutes=1))
            self.warned = self.off_at - now <= timedelta(minutes=self.warn_minutes)
            self._schedule()
        elif minutes > 0 and self.connected():
            self.start()
            return
        self._changed()

    @callback
    def cancel(self) -> None:
        self._unschedule()
        if self.off_at or self.started_at:
            self.off_at = self.started_at = None
            self.warned = False
        self._changed()

    # ---------------------------------------------------------------- scheduling
    @callback
    def _unschedule(self) -> None:
        for unsub in self._unsubs:
            unsub()
        self._unsubs = []

    @callback
    def _schedule(self) -> None:
        self._unschedule()
        if not self.off_at:
            return
        now = dt_util.utcnow()
        warn_at = self.off_at - timedelta(minutes=self.warn_minutes)
        if not self.warned and self.warn_minutes > 0:
            if warn_at > now:
                self._unsubs.append(async_track_point_in_utc_time(self.hass, self._warn, warn_at))
            elif self.off_at > now:
                self.hass.loop.call_soon(self._warn, now)
        self._unsubs.append(async_track_point_in_utc_time(self.hass, self._off, max(self.off_at, now)))

    def _event_data(self) -> dict[str, Any]:
        left = max(0, round((self.off_at - dt_util.utcnow()).total_seconds() / 60)) if self.off_at else 0
        return {
            "tunnel_id": self.tunnel_id,
            "tunnel_name": self.tunnel_name,
            "off_at": self.off_at.isoformat() if self.off_at else None,
            "minutes_left": left,
            "extend_minutes": self.extend_minutes,
            "switch_entity_id": self.switch_entity_id(),
        }

    @callback
    def _warn(self, _now: datetime) -> None:
        if not self.off_at or self.warned:
            return
        self.warned = True
        self._changed()
        self.hass.bus.async_fire(EVENT_AUTO_OFF_WARNING, self._event_data())

    async def _off(self, _now: datetime) -> None:
        if not self.off_at or self.off_at > dt_util.utcnow() + timedelta(seconds=1):
            return
        data = self._event_data()
        self._unschedule()
        self.off_at = self.started_at = None
        self.warned = False
        self._changed()
        entity_id = data["switch_entity_id"]
        try:
            if not entity_id:
                raise HomeAssistantError("switch entity not found")
            await self.hass.services.async_call("switch", "turn_off", {"entity_id": entity_id}, blocking=True)
        except HomeAssistantError as err:
            _LOGGER.error("Auto-off of tunnel %s failed: %s", self.tunnel_name, err)
            self.hass.bus.async_fire(EVENT_AUTO_OFF_FAILED, {**data, "error": str(err)})
            return
        self.hass.bus.async_fire(EVENT_AUTO_OFF, data)


class TimerManager:
    def __init__(self, hass: HomeAssistant, entry: XCloudyConfigEntry, coordinator: XCloudyCoordinator) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.timers.{entry.entry_id}")
        self._controls: dict[str, dict] = entry.options.get(CONF_CONTROL, {})
        self.timers: dict[str, AutoOffTimer] = {}
        self._unsub: CALLBACK_TYPE | None = None

    async def async_setup(self) -> None:
        stored = await self._store.async_load() or {}
        for tid, control in self._controls.items():
            self.timers[tid] = AutoOffTimer(self, tid, control, stored.get(tid, {}))
        for timer in self.timers.values():
            timer.resume()
        self._unsub = self.coordinator.async_add_listener(self._on_update)

    @callback
    def _on_update(self) -> None:
        for timer in self.timers.values():
            timer.on_coordinator_update()

    @callback
    def save(self) -> None:
        self._store.async_delay_save(lambda: {tid: t.as_dict() for tid, t in self.timers.items()}, 1)

    async def async_unload(self) -> None:
        if self._unsub:
            self._unsub()
        for timer in self.timers.values():
            timer._unschedule()
        await self._store.async_save({tid: t.as_dict() for tid, t in self.timers.items()})
