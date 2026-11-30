"""Domain services: add / update / delete / move routes."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .api import CloudflareAuthError, CloudflareError, RouteError
from .const import (
    DOMAIN,
    SERVICE_ADD_ROUTE,
    SERVICE_CANCEL_TIMER,
    SERVICE_EXTEND_TIMER,
    SERVICE_DELETE_ROUTE,
    SERVICE_MOVE_ROUTE,
    SERVICE_UPDATE_ROUTE,
)
from .coordinator import XCloudyCoordinator

ORIGIN_FIELDS = {
    vol.Optional("no_tls_verify"): cv.boolean,
    vol.Optional("http_host_header"): vol.Any(None, cv.string),
    vol.Optional("origin_server_name"): vol.Any(None, cv.string),
}
DNS_FIELDS = {
    vol.Optional("manage_dns", default=True): cv.boolean,
    vol.Optional("overwrite_dns", default=False): cv.boolean,
}
TARGET_FIELDS = {
    vol.Required("tunnel"): cv.string,
    vol.Required("hostname"): cv.string,
    vol.Optional("path"): vol.Any(None, cv.string),
}

ADD_SCHEMA = vol.Schema({**TARGET_FIELDS, vol.Required("service"): cv.string, **ORIGIN_FIELDS, **DNS_FIELDS})
UPDATE_SCHEMA = vol.Schema(
    {
        **TARGET_FIELDS,
        vol.Optional("new_hostname"): vol.Any(None, cv.string),
        vol.Optional("new_path"): vol.Any(None, cv.string),
        vol.Optional("service"): vol.Any(None, cv.string),
        **ORIGIN_FIELDS,
        **DNS_FIELDS,
    }
)
DELETE_SCHEMA = vol.Schema({**TARGET_FIELDS, vol.Optional("keep_dns", default=False): cv.boolean})
MOVE_SCHEMA = vol.Schema({**TARGET_FIELDS, vol.Required("direction"): vol.In(["up", "down"])})
EXTEND_SCHEMA = vol.Schema(
    {vol.Required("tunnel"): cv.string, vol.Optional("minutes"): vol.All(vol.Coerce(int), vol.Range(min=1, max=1440))}
)
CANCEL_SCHEMA = vol.Schema({vol.Required("tunnel"): cv.string})


def _resolve(hass: HomeAssistant, tunnel: str) -> tuple[XCloudyCoordinator, str]:
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue
        coordinator: XCloudyCoordinator = entry.runtime_data
        if (tid := coordinator.find_tunnel(tunnel)) is not None:
            return coordinator, tid
    raise ServiceValidationError(
        translation_domain=DOMAIN, translation_key="tunnel_not_found", translation_placeholders={"tunnel": tunnel}
    )


def _wrap(
    action: Callable[[XCloudyCoordinator, str, dict[str, Any]], Awaitable[tuple[list[dict], list[str]]]],
) -> Callable[[ServiceCall], Awaitable[ServiceResponse]]:
    async def handler(call: ServiceCall) -> ServiceResponse:
        coordinator, tid = _resolve(call.hass, call.data["tunnel"])
        data = dict(call.data)
        for key in ("hostname", "new_hostname"):
            if data.get(key):
                data[key] = coordinator.complete_hostname(tid, data[key])
        try:
            ingress, log = await action(coordinator, tid, data)
        except RouteError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=err.key, translation_placeholders=err.placeholders
            ) from err
        except CloudflareAuthError as err:
            coordinator.config_entry.async_start_reauth(call.hass)
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="auth_failed", translation_placeholders={"message": str(err)}
            ) from err
        except CloudflareError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="api_error", translation_placeholders={"message": str(err)}
            ) from err
        coordinator.apply_ingress(tid, ingress)
        if call.return_response:
            return {"tunnel_id": tid, "log": log}
        return None

    return handler


async def _add(c: XCloudyCoordinator, tid: str, d: dict[str, Any]):
    return await c.routes.add(tid, d, manage_dns=d["manage_dns"], overwrite_dns=d["overwrite_dns"])


async def _update(c: XCloudyCoordinator, tid: str, d: dict[str, Any]):
    changes = {k: v for k, v in d.items() if k not in ("tunnel", "hostname", "path", "manage_dns", "overwrite_dns")}
    return await c.routes.update(
        tid, d["hostname"], d.get("path"), changes, manage_dns=d["manage_dns"], overwrite_dns=d["overwrite_dns"]
    )


async def _delete(c: XCloudyCoordinator, tid: str, d: dict[str, Any]):
    return await c.routes.delete(tid, d["hostname"], d.get("path"), keep_dns=d["keep_dns"])


async def _move(c: XCloudyCoordinator, tid: str, d: dict[str, Any]):
    return await c.routes.move(tid, d["hostname"], d.get("path"), d["direction"])


def _timer(hass: HomeAssistant, tunnel: str):
    coordinator, tid = _resolve(hass, tunnel)
    timer = coordinator.timers.timers.get(tid) if coordinator.timers else None
    if timer is None:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="no_control", translation_placeholders={"tunnel": tunnel}
        )
    return timer


async def _extend_timer(call: ServiceCall) -> ServiceResponse:
    timer = _timer(call.hass, call.data["tunnel"])
    if not timer.off_at and not timer.connected():
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="tunnel_off", translation_placeholders={"tunnel": call.data["tunnel"]}
        )
    off_at = timer.extend(call.data.get("minutes"))
    return {"off_at": off_at.isoformat()} if call.return_response else None


async def _cancel_timer(call: ServiceCall) -> ServiceResponse:
    _timer(call.hass, call.data["tunnel"]).cancel()
    return {} if call.return_response else None


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    hass.services.async_register(
        DOMAIN, SERVICE_EXTEND_TIMER, _extend_timer, schema=EXTEND_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_TIMER, _cancel_timer, schema=CANCEL_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    for name, action, schema in (
        (SERVICE_ADD_ROUTE, _add, ADD_SCHEMA),
        (SERVICE_UPDATE_ROUTE, _update, UPDATE_SCHEMA),
        (SERVICE_DELETE_ROUTE, _delete, DELETE_SCHEMA),
        (SERVICE_MOVE_ROUTE, _move, MOVE_SCHEMA),
    ):
        hass.services.async_register(
            DOMAIN, name, _wrap(action), schema=schema, supports_response=SupportsResponse.OPTIONAL
        )
