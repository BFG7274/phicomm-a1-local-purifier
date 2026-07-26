"""Device and TCP server helpers for Phicomm A1."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.core import Event, HomeAssistant
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .const import (
    MSG_TYPE_MODE,
    SIGNAL_A1_CONNECTED,
    SIGNAL_A1_DISCONNECTED,
    SIGNAL_A1_UPDATE,
)
from .protocol import create_control_message, parse_message

_LOGGER = logging.getLogger(__name__)


class A1TCPServer:
    """TCP server that receives connections from stock-firmware A1 devices."""

    def __init__(self, hass: HomeAssistant, port: int) -> None:
        """Initialize the TCP server."""
        self.hass = hass
        self.port = port
        self.server: asyncio.Server | None = None
        self.clients: dict[str, asyncio.StreamWriter] = {}
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        """Start listening for purifier connections."""
        self.server = await asyncio.start_server(self._handle_client, "0.0.0.0", self.port)
        self._task = asyncio.create_task(self.server.serve_forever())
        _LOGGER.info("Phicomm A1 TCP server started on port %s", self.port)

        async def stop_server(event: Event) -> None:
            await self.stop()

        self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, stop_server)

    async def stop(self) -> None:
        """Stop the TCP server."""
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

        for writer in list(self.clients.values()):
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
        self.clients.clear()

        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.server = None
            _LOGGER.info("Phicomm A1 TCP server stopped")

    async def _handle_client(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        """Handle a purifier TCP connection."""
        peer = writer.get_extra_info("peername")
        client_ip = peer[0] if peer else "unknown"
        old_writer = self.clients.get(client_ip)
        if old_writer and old_writer is not writer:
            old_writer.close()

        self.clients[client_ip] = writer
        async_dispatcher_send(self.hass, SIGNAL_A1_CONNECTED, client_ip)
        _LOGGER.info("Phicomm A1 connected from %s", client_ip)

        try:
            while data := await reader.read(1024):
                await self._process_data(client_ip, data)
        except (ConnectionResetError, asyncio.IncompleteReadError):
            _LOGGER.debug("Phicomm A1 connection closed by %s", client_ip)
        except Exception as err:
            _LOGGER.exception("Error handling Phicomm A1 %s: %s", client_ip, err)
        finally:
            if self.clients.get(client_ip) is writer:
                del self.clients[client_ip]
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            async_dispatcher_send(self.hass, SIGNAL_A1_DISCONNECTED, client_ip)
            _LOGGER.info("Phicomm A1 disconnected from %s", client_ip)

    async def _process_data(self, client_ip: str, data: bytes) -> None:
        """Process purifier status data."""
        message = parse_message(data)
        if not message:
            _LOGGER.debug("Ignoring unparseable A1 message from %s", client_ip)
            return

        datatype = message.get("datatype")
        if datatype != MSG_TYPE_MODE:
            _LOGGER.debug("Ignoring A1 message type %s from %s", datatype, client_ip)
            return

        async_dispatcher_send(self.hass, SIGNAL_A1_UPDATE, client_ip, message)

    async def send_to_device(self, ip_address: str, data: bytes) -> bool:
        """Send bytes to a connected purifier."""
        writer = self.clients.get(ip_address)
        if not writer:
            _LOGGER.warning("No active connection to Phicomm A1 at %s", ip_address)
            return False

        try:
            writer.write(data)
            await writer.drain()
            return True
        except Exception as err:
            _LOGGER.error("Failed to send data to Phicomm A1 %s: %s", ip_address, err)
            if self.clients.get(ip_address) is writer:
                del self.clients[ip_address]
            return False


class A1Device:
    """Representation of a Phicomm A1 purifier."""

    def __init__(self, hass: HomeAssistant, host: str, name: str, server: A1TCPServer) -> None:
        """Initialize the purifier device."""
        self.hass = hass
        self.host = host
        self.name = name
        self.server = server
        self._available = False

    @property
    def available(self) -> bool:
        """Return whether the purifier is available."""
        return self._available

    def is_connected(self) -> bool:
        """Return whether the purifier has an active TCP connection."""
        return self.host in self.server.clients

    def set_available(self, available: bool) -> None:
        """Update cached availability."""
        self._available = available

    async def disconnect(self) -> None:
        """Mark the purifier unavailable."""
        self._available = False

    async def send_control(self, speed: int | None = None, mode: int | None = None) -> bool:
        """Send a control command to the purifier."""
        return await self.server.send_to_device(self.host, create_control_message(speed, mode))
