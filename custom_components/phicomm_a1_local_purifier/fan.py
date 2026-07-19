"""Fan-platform entity for the Phicomm A1 air purifier."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.util.percentage import (
    ordered_list_item_to_percentage,
    percentage_to_ordered_list_item,
)

from .const import (
    DOMAIN,
    MANUFACTURER,
    MAX_SPEED,
    MIN_SPEED,
    MODE_NORMAL,
    MODE_OFF,
    MODE_ON,
    MODE_SILENT,
    MODE_TURBO,
    MODEL,
    PRESET_MODE_NORMAL,
    PRESET_MODE_SILENT,
    PRESET_MODE_TURBO,
    PRESET_MODES,
    SIGNAL_A1_CONNECTED,
    SIGNAL_A1_DISCONNECTED,
    SIGNAL_A1_UPDATE,
)

_LOGGER = logging.getLogger(__name__)

SPEED_LIST = list(range(MIN_SPEED, MAX_SPEED + 1))


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Phicomm A1 entity from a config entry."""
    device = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([PhicommA1AirPurifier(device, entry)])


class PhicommA1AirPurifier(FanEntity):
    """Representation of a Phicomm A1 air purifier.

    Home Assistant does not expose a standalone air_purifier entity platform.
    Purifiers with fan-speed controls are represented through the fan platform.
    """

    _attr_has_entity_name = True
    _attr_name = None
    _attr_speed_count = len(SPEED_LIST)
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )
    _attr_preset_modes = PRESET_MODES

    def __init__(self, device, entry: ConfigEntry) -> None:
        """Initialize the purifier entity."""
        self._device = device
        self._attr_unique_id = entry.unique_id
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.unique_id)},
            "name": entry.data.get("name", f"A1 Local Purifier {entry.data['host']}"),
            "manufacturer": MANUFACTURER,
            "model": MODEL,
        }

        self._speed: int | None = None
        self._temp_speed: int | None = None
        self._mode: int | None = None
        self._available = False
        self._preset_mode: str | None = None
        self._temp_speed_timeout = None

    async def async_added_to_hass(self) -> None:
        """Register callbacks."""
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_A1_UPDATE, self._handle_update)
        )
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_A1_CONNECTED, self._handle_connected)
        )
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_A1_DISCONNECTED,
                self._handle_disconnected,
            )
        )
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._async_status_check,
                timedelta(seconds=30),
            )
        )
        await self._check_availability()

    @callback
    def _handle_update(self, ip_address: str, message: dict) -> None:
        """Handle status updates from the purifier."""
        if ip_address != self._device.host:
            return

        data = message.get("data", {})
        speed = data.get("speed")
        mode = data.get("mode")

        if speed is not None:
            self._clear_temp_speed()

        self._speed = speed
        self._mode = mode
        self._available = True
        self._device.set_available(True)
        self._preset_mode = self._preset_from_mode(mode)

        _LOGGER.debug(
            "Phicomm A1 %s status: speed=%s mode=%s preset=%s",
            ip_address,
            speed,
            mode,
            self._preset_mode,
        )
        self.async_write_ha_state()

    @callback
    def _handle_connected(self, ip_address: str) -> None:
        """Handle purifier connection."""
        if ip_address != self._device.host:
            return
        self._available = True
        self._device.set_available(True)
        self.async_write_ha_state()

    @callback
    def _handle_disconnected(self, ip_address: str) -> None:
        """Handle purifier disconnection."""
        if ip_address != self._device.host:
            return
        self._clear_temp_speed()
        self._available = False
        self._device.set_available(False)
        self.async_write_ha_state()

    async def _async_status_check(self, now=None) -> None:
        """Refresh availability from the TCP connection table."""
        await self._check_availability()

    async def _check_availability(self) -> None:
        """Check availability."""
        available = self._device.is_connected()
        if self._available != available:
            self._available = available
            self._device.set_available(available)
            self.async_write_ha_state()

    @callback
    def _set_temp_speed(self, speed: int) -> None:
        """Set temporary optimistic speed while waiting for device feedback."""
        self._temp_speed = speed
        if self._temp_speed_timeout:
            self._temp_speed_timeout.cancel()

        def clear_temp_speed() -> None:
            if self._temp_speed is not None:
                self._temp_speed = None
                self.async_write_ha_state()

        self._temp_speed_timeout = self.hass.loop.call_later(10, clear_temp_speed)

    @callback
    def _clear_temp_speed(self) -> None:
        """Clear temporary speed."""
        self._temp_speed = None
        if self._temp_speed_timeout:
            self._temp_speed_timeout.cancel()
            self._temp_speed_timeout = None

    @staticmethod
    def _preset_from_mode(mode: int | None) -> str | None:
        """Map raw A1 mode to a Home Assistant preset."""
        if mode == MODE_NORMAL:
            return PRESET_MODE_NORMAL
        if mode == MODE_SILENT:
            return PRESET_MODE_SILENT
        if mode == MODE_TURBO:
            return PRESET_MODE_TURBO
        return None

    @property
    def available(self) -> bool:
        """Return whether the purifier is available."""
        return self._available

    @property
    def is_on(self) -> bool:
        """Return true if the purifier is on."""
        if self._mode is None:
            return self._speed is not None and self._speed > 0
        return self._mode != MODE_OFF

    @property
    def percentage(self) -> int | None:
        """Return the current fan speed percentage."""
        speed = self._temp_speed if self._temp_speed is not None else self._speed
        if speed is None:
            return None
        return ordered_list_item_to_percentage(SPEED_LIST, speed)

    @property
    def preset_mode(self) -> str | None:
        """Return the current purifier preset."""
        return self._preset_mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return diagnostic state attributes."""
        attrs: dict[str, Any] = {}
        if self._speed is not None:
            attrs["a1_speed"] = self._speed
        if self._mode is not None:
            attrs["a1_mode"] = self._mode
        if self._temp_speed is not None:
            attrs["optimistic_speed"] = self._temp_speed
        return attrs

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the purifier."""
        if preset_mode:
            await self.async_set_preset_mode(preset_mode)
            return
        if percentage is not None:
            await self.async_set_percentage(percentage)
            return

        self._mode = MODE_ON
        self._preset_mode = None
        self.async_write_ha_state()
        await self._device.send_control(mode=MODE_ON)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the purifier."""
        self._mode = MODE_OFF
        self._preset_mode = None
        self._clear_temp_speed()
        self.async_write_ha_state()
        await self._device.send_control(mode=MODE_OFF)

    async def async_set_percentage(self, percentage: int) -> None:
        """Set the purifier fan speed."""
        if percentage <= 0:
            await self.async_turn_off()
            return

        speed = percentage_to_ordered_list_item(SPEED_LIST, percentage)
        self._set_temp_speed(speed)
        self._mode = MODE_NORMAL
        self._preset_mode = PRESET_MODE_NORMAL
        self.async_write_ha_state()
        await self._device.send_control(speed=speed, mode=MODE_NORMAL)

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the purifier preset mode."""
        if preset_mode == PRESET_MODE_NORMAL:
            speed = self._speed or MIN_SPEED
            self._set_temp_speed(speed)
            self._mode = MODE_NORMAL
            self._preset_mode = PRESET_MODE_NORMAL
            self.async_write_ha_state()
            await self._device.send_control(speed=speed, mode=MODE_NORMAL)
            return

        if preset_mode == PRESET_MODE_SILENT:
            self._set_temp_speed(MIN_SPEED)
            self._mode = MODE_SILENT
            self._preset_mode = PRESET_MODE_SILENT
            self.async_write_ha_state()
            await self._device.send_control(speed=MIN_SPEED, mode=MODE_SILENT)
            return

        if preset_mode == PRESET_MODE_TURBO:
            self._set_temp_speed(MAX_SPEED)
            self._mode = MODE_TURBO
            self._preset_mode = PRESET_MODE_TURBO
            self.async_write_ha_state()
            await self._device.send_control(speed=MAX_SPEED, mode=MODE_TURBO)
            return

        _LOGGER.warning("Unknown Phicomm A1 preset mode: %s", preset_mode)
