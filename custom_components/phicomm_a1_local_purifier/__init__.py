"""Phicomm A1 air purifier integration for Home Assistant."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import CONF_PORT, DEFAULT_PORT, DOMAIN, PLATFORMS
from .device import A1Device, A1TCPServer

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = vol.Schema(
    {
        DOMAIN: vol.Schema(
            {
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): cv.port,
            }
        )
    },
    extra=vol.ALLOW_EXTRA,
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration from configuration.yaml."""
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN]["config"] = config.get(DOMAIN, {})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up a Phicomm A1 config entry."""
    hass.data.setdefault(DOMAIN, {})

    server = hass.data[DOMAIN].get("server")
    if server is None:
        domain_config = hass.data[DOMAIN].get("config", {})
        port = domain_config.get(CONF_PORT, DEFAULT_PORT)
        server = A1TCPServer(hass, port)
        hass.data[DOMAIN]["server"] = server
        try:
            await server.start()
        except OSError:
            _LOGGER.exception("Failed to start Phicomm A1 TCP server on port %s", port)
            return False

    host = entry.data[CONF_HOST]
    device = A1Device(
        hass,
        host,
        entry.data.get(CONF_NAME, f"A1 Local Purifier {host}"),
        server,
    )
    hass.data[DOMAIN][entry.entry_id] = device

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        device = hass.data[DOMAIN].pop(entry.entry_id, None)
        if device:
            await device.disconnect()
    return unloaded
