"""Config flow: API token -> account. Supports re-authentication."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_TOKEN
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import CloudflareApi, CloudflareAuthError, CloudflareError
from .const import CONF_ACCOUNT_ID, CONF_ACCOUNT_NAME, DOMAIN

_LOGGER = logging.getLogger(__name__)

TOKEN_URL = "https://dash.cloudflare.com/profile/api-tokens"
TOKEN_SCHEMA = vol.Schema(
    {vol.Required(CONF_API_TOKEN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
)


class XCloudyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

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
