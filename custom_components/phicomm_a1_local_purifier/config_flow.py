"""Config flow for the Phicomm A1 air purifier integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN


class LocalPA1ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Phicomm A1."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            data = dict(user_input)
            data[CONF_HOST] = host
            return self.async_create_entry(
                title=data.get(CONF_NAME, f"A1 Local Purifier {host}"),
                data=data,
            )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_NAME, default="A1 Local Purifier"): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=data_schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        return LocalPA1OptionsFlow(config_entry)


class LocalPA1OptionsFlow(config_entries.OptionsFlow):
    """Handle options for Phicomm A1."""

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Manage options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data_schema = vol.Schema(
            {
                vol.Optional(
                    CONF_NAME,
                    default=self.config_entry.options.get(
                        CONF_NAME,
                        self.config_entry.data.get(CONF_NAME, "A1 Local Purifier"),
                    ),
                ): str,
            }
        )
        return self.async_show_form(step_id="init", data_schema=data_schema)
