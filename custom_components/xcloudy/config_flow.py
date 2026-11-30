"""Config flow: API token -> account. Supports re-authentication."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_API_TOKEN
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import HOST_RE, CloudflareApi, CloudflareAuthError, CloudflareError, RouteError
from .const import (
    CONF_ACCOUNT_ID,
    CONF_ACCOUNT_NAME,
    CONF_CONTROL,
    CONF_DOMAINS,
    DEFAULT_EXTEND,
    DEFAULT_KEY_FILE,
    DEFAULT_START,
    DEFAULT_STOP,
    DEFAULT_WARN,
    DOMAIN,
)
from .ssh import SshError, run_ssh

_LOGGER = logging.getLogger(__name__)

TOKEN_URL = "https://dash.cloudflare.com/profile/api-tokens"
TOKEN_SCHEMA = vol.Schema(
    {vol.Required(CONF_API_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
)


class XCloudyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return XCloudyOptionsFlow()

    def __init__(self) -> None:
        self._token: str = ""
        self._accounts: list[dict[str, str]] = []

    def _api(self, token: str | None = None) -> CloudflareApi:
        return CloudflareApi(async_get_clientsession(self.hass), token or self._token)

    async def _check_account(self, account_id: str, token: str | None = None) -> str | None:
        """Return an error key, or None if the token can list tunnels in the account."""
        try:
            await self._api(token).list_tunnels(account_id)
        except CloudflareAuthError:
            return "missing_permission"
        except CloudflareError as err:
            _LOGGER.debug("Account check failed: %s", err)
            return "invalid_account"
        return None

    async def _create(self, account_id: str, name: str) -> ConfigFlowResult:
        await self.async_set_unique_id(account_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=name,
            data={CONF_API_TOKEN: self._token, CONF_ACCOUNT_ID: account_id, CONF_ACCOUNT_NAME: name},
        )

    # -------------------------------------------------------------- user
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._token = user_input[CONF_API_TOKEN].strip()
            try:
                self._accounts = await self._api().list_accounts()
            except CloudflareAuthError:
                errors["base"] = "invalid_auth"
            except CloudflareError:
                errors["base"] = "cannot_connect"
            else:
                if not self._accounts:
                    return await self.async_step_account_manual()
                if len(self._accounts) == 1:
                    acc = self._accounts[0]
                    if (err := await self._check_account(acc["id"])) is None:
                        return await self._create(acc["id"], acc["name"])
                    errors["base"] = err
                else:
                    return await self.async_step_account()
        return self.async_show_form(
            step_id="user", data_schema=TOKEN_SCHEMA, errors=errors, description_placeholders={"url": TOKEN_URL}
        )

    async def async_step_account(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            acc_id = user_input[CONF_ACCOUNT_ID]
            if (err := await self._check_account(acc_id)) is None:
                name = next((a["name"] for a in self._accounts if a["id"] == acc_id), acc_id)
                return await self._create(acc_id, name)
            errors["base"] = err
        schema = vol.Schema(
            {
                vol.Required(CONF_ACCOUNT_ID): SelectSelector(
                    SelectSelectorConfig(
                        options=[SelectOptionDict(value=a["id"], label=a["name"]) for a in self._accounts]
                    )
                )
            }
        )
        return self.async_show_form(step_id="account", data_schema=schema, errors=errors)

    async def async_step_account_manual(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            acc_id = user_input[CONF_ACCOUNT_ID].strip().lower()
            if (err := await self._check_account(acc_id)) is None:
                return await self._create(acc_id, acc_id)
            errors["base"] = err
        return self.async_show_form(
            step_id="account_manual",
            data_schema=vol.Schema({vol.Required(CONF_ACCOUNT_ID): str}),
            errors=errors,
        )

    # -------------------------------------------------------------- reauth
    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_API_TOKEN].strip()
            if (err := await self._check_account(entry.data[CONF_ACCOUNT_ID], token)) is None:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_API_TOKEN: token})
            errors["base"] = "invalid_auth" if err == "missing_permission" else err
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=TOKEN_SCHEMA,
            errors=errors,
            description_placeholders={"account": entry.title, "url": TOKEN_URL},
        )


# ------------------------------------------------------------------ options: tunnel control via SSH

CONTROL_KEYS = ("host", "port", "username", "key_file", "start_command", "stop_command", "warn_minutes", "extend_minutes")
TEXT = TextSelector()


class XCloudyOptionsFlow(OptionsFlow):
    """Per tunnel: optional SSH control to start/stop cloudflared."""

    def __init__(self) -> None:
        self._tunnel_id: str | None = None
        self._tunnels: dict[str, str] = {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        coordinator = getattr(self.config_entry, "runtime_data", None)
        self._tunnels = {tid: d["tunnel"].get("name") or tid for tid, d in ((coordinator and coordinator.data) or {}).items()}
        if not self._tunnels:
            return self.async_abort(reason="no_tunnels")
        if user_input is not None:
            self._tunnel_id = user_input["tunnel"]
            return await self.async_step_tunnel_menu()
        if len(self._tunnels) == 1:
            self._tunnel_id = next(iter(self._tunnels))
            return await self.async_step_tunnel_menu()
        controls = self.config_entry.options.get(CONF_CONTROL, {})
        domains = self.config_entry.options.get(CONF_DOMAINS, {})
        options = [
            SelectOptionDict(
                value=tid,
                label=" · ".join(x for x in (name, domains.get(tid), "SSH ✓" if tid in controls else None) if x),
            )
            for tid, name in self._tunnels.items()
        ]
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required("tunnel"): SelectSelector(SelectSelectorConfig(options=options))}),
        )

    async def async_step_tunnel_menu(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        tid = self._tunnel_id
        return self.async_show_menu(
            step_id="tunnel_menu",
            menu_options=["domain", "control"],
            description_placeholders={
                "tunnel": self._tunnels.get(tid, tid),
                "domain": self.config_entry.options.get(CONF_DOMAINS, {}).get(tid) or "–",
                "control": "✓" if tid in self.config_entry.options.get(CONF_CONTROL, {}) else "–",
            },
        )

    async def async_step_domain(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        tid = self._tunnel_id
        domains: dict[str, str] = dict(self.config_entry.options.get(CONF_DOMAINS, {}))
        errors: dict[str, str] = {}
        value = domains.get(tid, "")
        if user_input is not None:
            value = (user_input.get("domain") or "").strip().lower().strip(".")
            if value.startswith("*."):
                value = value[2:]
            if not value:
                domains.pop(tid, None)
                return self.async_create_entry(data={**self.config_entry.options, CONF_DOMAINS: domains})
            if not HOST_RE.match(value):
                errors["domain"] = "invalid_domain"
            else:
                try:
                    await self.config_entry.runtime_data.api.zone_for(value)
                except RouteError:
                    errors["domain"] = "zone_not_found"
                except CloudflareError:
                    errors["base"] = "cannot_connect"
            if not errors:
                domains[tid] = value
                return self.async_create_entry(data={**self.config_entry.options, CONF_DOMAINS: domains})
        return self.async_show_form(
            step_id="domain",
            data_schema=vol.Schema({vol.Optional("domain", default=value): TEXT}),
            errors=errors,
            description_placeholders={"tunnel": self._tunnels.get(tid, tid)},
        )

    async def async_step_control(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        tid = self._tunnel_id
        controls: dict[str, dict] = dict(self.config_entry.options.get(CONF_CONTROL, {}))
        current: dict[str, Any] = {"enabled": tid in controls, **controls.get(tid, {})}
        errors: dict[str, str] = {}
        placeholders = {"tunnel": self._tunnels.get(tid, tid), "error": ""}

        if user_input is not None:
            if not user_input.get("enabled"):
                controls.pop(tid, None)
                return self.async_create_entry(data={**self.config_entry.options, CONF_CONTROL: controls})
            control = {k: user_input.get(k) for k in CONTROL_KEYS}
            control["port"] = int(control.get("port") or 22)
            control["warn_minutes"] = int(control.get("warn_minutes") if control.get("warn_minutes") is not None else DEFAULT_WARN)
            control["extend_minutes"] = int(control.get("extend_minutes") or DEFAULT_EXTEND)
            for key in ("host", "username", "key_file", "start_command", "stop_command"):
                control[key] = (control.get(key) or "").strip()
                if not control[key]:
                    errors[key] = "required"
            if not errors and user_input.get("test", True):
                try:
                    await run_ssh(self.hass, control, "true", timeout=20)
                except SshError as err:
                    errors["base"] = "ssh_failed"
                    placeholders["error"] = str(err)
            if not errors:
                controls[tid] = control
                return self.async_create_entry(data={**self.config_entry.options, CONF_CONTROL: controls})
            current = {"enabled": True, **control}

        schema = vol.Schema(
            {
                vol.Required("enabled", default=current.get("enabled", False)): BooleanSelector(),
                vol.Optional("host", default=current.get("host", "")): TEXT,
                vol.Optional("port", default=current.get("port", 22)): NumberSelector(
                    NumberSelectorConfig(min=1, max=65535, mode=NumberSelectorMode.BOX)
                ),
                vol.Optional("username", default=current.get("username", "root")): TEXT,
                vol.Optional("key_file", default=current.get("key_file", DEFAULT_KEY_FILE)): TEXT,
                vol.Optional("start_command", default=current.get("start_command", DEFAULT_START)): TEXT,
                vol.Optional("stop_command", default=current.get("stop_command", DEFAULT_STOP)): TEXT,
                vol.Optional("warn_minutes", default=current.get("warn_minutes", DEFAULT_WARN)): NumberSelector(
                    NumberSelectorConfig(min=0, max=240, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="min")
                ),
                vol.Optional("extend_minutes", default=current.get("extend_minutes", DEFAULT_EXTEND)): NumberSelector(
                    NumberSelectorConfig(min=1, max=1440, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="min")
                ),
                vol.Optional("test", default=True): BooleanSelector(),
            }
        )
        return self.async_show_form(
            step_id="control", data_schema=schema, errors=errors, description_placeholders=placeholders
        )
