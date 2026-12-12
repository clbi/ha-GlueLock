"""Config flow for Glue Lock.

The user signs in with their Glue username and password once. The flow uses
them to create an API key and stores only that key, never the password.
"""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import GlueAuthError, GlueConnectionError, GlueError, async_create_api_key
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {vol.Required(CONF_USERNAME): str, vol.Required(CONF_PASSWORD): str}
)
REAUTH_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): str})


class GlueConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Glue Lock."""

    VERSION = 1

    async def _create_key(
        self, username: str, password: str, errors: dict[str, str]
    ) -> str | None:
        try:
            return await async_create_api_key(
                async_get_clientsession(self.hass), username, password
            )
        except GlueAuthError:
            errors["base"] = "invalid_auth"
        except GlueConnectionError:
            errors["base"] = "cannot_connect"
        except GlueError:
            _LOGGER.exception("Unexpected error creating Glue API key")
            errors["base"] = "unknown"
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            await self.async_set_unique_id(username.lower())
            self._abort_if_unique_id_configured()
            api_key = await self._create_key(
                username, user_input[CONF_PASSWORD], errors
            )
            if api_key:
                return self.async_create_entry(
                    title=username,
                    data={CONF_USERNAME: username, CONF_API_KEY: api_key},
                )
        return self.async_show_form(
            step_id="user", data_schema=USER_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = await self._create_key(
                entry.data[CONF_USERNAME], user_input[CONF_PASSWORD], errors
            )
            if api_key:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_KEY: api_key}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=REAUTH_SCHEMA,
            description_placeholders={"username": entry.data[CONF_USERNAME]},
            errors=errors,
        )
