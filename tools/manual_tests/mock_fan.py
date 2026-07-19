#!/usr/bin/env python3
"""Mock fan device that connects to Home Assistant TCP server."""

import asyncio
import json
import logging
import socket
import time
from datetime import datetime
from typing import Optional, Dict, Any
import random

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants from the integration
DEFAULT_HEADER = b'\xaa\x7f\x1e\x15~b9\x8f\x0b\x00\x00\x00\x00\x00\x00\x00\x00\xb0\xf8\x93&\xe7Q\x00=A1\x04'
DEFAULT_FOOTER = b'\xff#END#'

# Fan modes
MODE_OFF = 0
MODE_ON = 1
MODE_NORMAL = 2
MODE_SILENT = 4
MODE_TURBO = 5

# Speed limits
MIN_SPEED = 30
MAX_SPEED = 85

# Message types
MSG_TYPE_MODE = "mode"
MSG_TYPE_CONTROL = "control"

class MockFan:
    """Mock fan device that simulates a real fan."""

    def __init__(self, fan_id: str, host: str = "192.168.31.244", port: int = 9000):
        """Initialize mock fan."""
        self.fan_id = fan_id
        self.host = host
        self.port = port
        self.reader: Optional[asyncio.StreamReader] = None
        self.writer: Optional[asyncio.StreamWriter] = None
        self.connected = False

        # Fan state
        self.speed = MIN_SPEED  # Actual current speed
        self.target_speed = MIN_SPEED  # Target speed set by user
        self.temp_speed = None  # Temporary speed (set immediately on user command)
        self.mode = MODE_OFF
        self.available = False

        # Response simulation
        self.response_delay = 2.0  # Seconds to simulate real fan response
        self.speed_tolerance = 3  # How close actual speed needs to be to target

        # Statistics
        self.connection_count = 0
        self.message_count = 0

    async def connect(self) -> bool:
        """Connect to Home Assistant TCP server."""
        try:
            logger.info(f"Connecting to Home Assistant at {self.host}:{self.port}...")
            self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
            self.connected = True
            self.connection_count += 1
            self.available = True

            # Get local IP address
            sock = self.writer.get_extra_info('socket')
            if sock:
                local_ip = sock.getsockname()[0]
                logger.info(f"Connected! Local IP: {local_ip}")
            else:
                logger.info("Connected!")

            # Send initial status
            await self.send_status_update()

            return True

        except (ConnectionRefusedError, OSError) as e:
            logger.error(f"Failed to connect to {self.host}:{self.port}: {e}")
            logger.error("Make sure Home Assistant TCP server is running on port 9000")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during connection: {e}")
            return False

    async def disconnect(self):
        """Disconnect from server."""
        if self.writer:
            self.writer.close()
            try:
                await self.writer.wait_closed()
            except Exception:
                pass
        self.connected = False
        self.available = False
        logger.info("Disconnected from server")

    def create_message(self, datatype: str, data: Dict[str, Any]) -> bytes:
        """Create a message in the expected format."""
        message = {
            "datatype": datatype,
            "data": data
        }
        message_json = json.dumps(message)
        return DEFAULT_HEADER + message_json.encode() + DEFAULT_FOOTER

    async def send_status_update(self, temp_speed: bool = False):
        """Send current status to Home Assistant."""
        if not self.connected:
            return

        # Use temporary speed if requested and available
        speed_to_send = self.temp_speed if (temp_speed and self.temp_speed is not None) else self.speed

        data = {
            "speed": speed_to_send,
            "mode": self.mode
        }

        message = self.create_message(MSG_TYPE_MODE, data)

        try:
            self.writer.write(message)
            await self.writer.drain()
            self.message_count += 1

            if temp_speed and self.temp_speed is not None:
                logger.debug(f"Sent temporary status update: speed={speed_to_send} (temp), mode={self.mode}")
            else:
                logger.debug(f"Sent status update: speed={speed_to_send}, mode={self.mode}")
        except Exception as e:
            logger.error(f"Failed to send status update: {e}")
            self.connected = False

    async def handle_control_message(self, message: Dict[str, Any]):
        """Handle control message from Home Assistant."""
        data = message.get("data", {})
        new_speed = data.get("speed")
        new_mode = data.get("mode")

        changes = []
        speed_changed = False
        mode_changed = False

        # Handle speed change with temporary speed
        if new_speed is not None:
            new_speed = max(MIN_SPEED, min(MAX_SPEED, new_speed))

            if new_speed != self.target_speed:
                # Set temporary speed immediately (what user sees)
                self.temp_speed = new_speed
                self.target_speed = new_speed
                speed_changed = True
                changes.append(f"speed: {self.speed} -> {new_speed} (temporary)")

                # Send immediate update with temporary speed
                await self.send_status_update(temp_speed=True)

                # Start background task to simulate actual fan response
                asyncio.create_task(self._simulate_fan_response(new_speed))

        # Handle mode change
        if new_mode is not None and new_mode != self.mode:
            old_mode = self.mode
            self.mode = new_mode
            mode_changed = True

            # Map mode number to name
            mode_names = {
                MODE_OFF: "OFF",
                MODE_ON: "ON",
                MODE_NORMAL: "NORMAL",
                MODE_SILENT: "SILENT",
                MODE_TURBO: "TURBO"
            }
            old_mode_name = mode_names.get(old_mode, str(old_mode))
            new_mode_name = mode_names.get(new_mode, str(new_mode))
            changes.append(f"mode: {old_mode_name} -> {new_mode_name}")

        if changes:
            logger.info(f"Fan control received: {', '.join(changes)}")

            # If only mode changed (no speed change), send update immediately
            if mode_changed and not speed_changed:
                await self.send_status_update()
        else:
            logger.debug("Control message received but no changes needed")

    async def _simulate_fan_response(self, target_speed: int):
        """Simulate real fan responding to speed change."""
        logger.info(f"Simulating fan response to target speed {target_speed}...")

        # Wait for fan response delay
        await asyncio.sleep(self.response_delay)

        # Simulate actual fan reaching target speed (with some variance)
        actual_speed = target_speed

        # Add some randomness to simulate real fan behavior
        if random.random() < 0.3:  # 30% chance of slight variance
            variance = random.randint(-self.speed_tolerance, self.speed_tolerance)
            actual_speed = max(MIN_SPEED, min(MAX_SPEED, target_speed + variance))

            if actual_speed != target_speed:
                logger.debug(f"Fan settled at {actual_speed} (target was {target_speed})")

        # Update actual speed and clear temporary speed
        old_speed = self.speed
        self.speed = actual_speed
        self.temp_speed = None

        # Send final update with actual speed
        await self.send_status_update()

        logger.info(f"Fan response complete: {old_speed} -> {actual_speed}")

    async def listen_for_messages(self):
        """Listen for messages from Home Assistant."""
        if not self.reader:
            return

        try:
            while self.connected:
                data = await self.reader.read(1024)
                if not data:
                    logger.warning("Connection closed by server")
                    self.connected = False
                    break

                # Parse the message
                message = self.parse_message(data)
                if message:
                    datatype = message.get("datatype")
                    if datatype == MSG_TYPE_CONTROL:
                        await self.handle_control_message(message)
                    else:
                        logger.debug(f"Received message of type: {datatype}")

        except (ConnectionResetError, asyncio.IncompleteReadError):
            logger.warning("Connection lost")
            self.connected = False
        except Exception as e:
            logger.error(f"Error reading messages: {e}")
            self.connected = False

    def parse_message(self, data: bytes) -> Optional[Dict[str, Any]]:
        """Parse message from bytes."""
        try:
            # Find JSON part in the message
            data_str = data.decode('utf-8', errors='ignore')

            # Look for JSON between { and }
            start = data_str.find('{')
            end = data_str.rfind('}')

            if start == -1 or end == -1:
                logger.warning(f"No JSON found in message: {data_str[:100]}...")
                return None

            json_str = data_str[start:end+1]
            message = json.loads(json_str)

            logger.debug(f"Parsed message: {message}")
            return message

        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning(f"Failed to parse message: {e}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error parsing message: {e}")
            return None

    async def simulate_random_updates(self, interval: int = 30):
        """Simulate random status updates (e.g., temperature changes)."""
        while self.connected:
            await asyncio.sleep(interval)

            # Only simulate updates if not in temporary speed mode
            if self.temp_speed is None and random.random() < 0.3:  # 30% chance
                # Simulate small speed fluctuation
                speed_change = random.randint(-5, 5)
                new_speed = max(MIN_SPEED, min(MAX_SPEED, self.speed + speed_change))

                if new_speed != self.speed:
                    self.speed = new_speed
                    self.target_speed = new_speed
                    logger.info(f"Simulated speed fluctuation: {self.speed}")
                    await self.send_status_update()

    async def run(self):
        """Main loop for the mock fan."""
        logger.info(f"Starting mock fan '{self.fan_id}'")

        while True:
            if not self.connected:
                success = await self.connect()
                if not success:
                    logger.warning("Retrying connection in 10 seconds...")
                    await asyncio.sleep(10)
                    continue

            try:
                # Run listener and simulator concurrently
                listener_task = asyncio.create_task(self.listen_for_messages())
                simulator_task = asyncio.create_task(self.simulate_random_updates())

                # Wait for either task to complete (they shouldn't unless disconnected)
                done, pending = await asyncio.wait(
                    [listener_task, simulator_task],
                    return_when=asyncio.FIRST_COMPLETED
                )

                # Cancel pending tasks
                for task in pending:
                    task.cancel()

                # If we get here, connection was lost
                logger.info("Connection lost, will attempt to reconnect...")
                await self.disconnect()
                await asyncio.sleep(5)

            except KeyboardInterrupt:
                logger.info("Shutting down...")
                break
            except Exception as e:
                logger.error(f"Unexpected error in main loop: {e}")
                await self.disconnect()
                await asyncio.sleep(5)

    def print_status(self):
        """Print current status."""
        mode_names = {
            MODE_OFF: "OFF",
            MODE_ON: "ON",
            MODE_NORMAL: "NORMAL",
            MODE_SILENT: "SILENT",
            MODE_TURBO: "TURBO"
        }
        mode_name = mode_names.get(self.mode, str(self.mode))

        # Build speed display string
        if self.temp_speed is not None:
            speed_display = f"{self.temp_speed} (temp) → {self.speed} (actual)"
        else:
            speed_display = f"{self.speed}"

        print("\n" + "="*60)
        print(f"Mock Fan Status: {self.fan_id}")
        print("="*60)
        print(f"Connected: {'Yes' if self.connected else 'No'}")
        print(f"Available: {'Yes' if self.available else 'No'}")
        print(f"Speed: {speed_display} ({MIN_SPEED}-{MAX_SPEED})")
        print(f"Target Speed: {self.target_speed}")
        print(f"Mode: {mode_name}")
        print(f"Response Delay: {self.response_delay}s")
        print(f"Connection count: {self.connection_count}")
        print(f"Message count: {self.message_count}")
        print("="*60)

async def interactive_mode(fan: MockFan):
    """Interactive mode for manual control."""
    print("\nInteractive Mode - Commands:")
    print("  status    - Show current status")
    print("  speed X   - Set speed (30-85)")
    print("  on        - Turn fan on")
    print("  off       - Turn fan off")
    print("  normal    - Set to normal mode")
    print("  silent    - Set to silent mode")
    print("  turbo     - Set to turbo mode")
    print("  exit      - Exit interactive mode")
    print("  help      - Show this help")

    while fan.connected:
        try:
            command = input("\nfan> ").strip().lower()

            if command == "exit":
                break
            elif command == "status":
                fan.print_status()
            elif command == "help":
                print("\nCommands:")
                print("  status    - Show current status")
                print("  speed X   - Set speed (30-85)")
                print("  on        - Turn fan on")
                print("  off       - Turn fan off")
                print("  normal    - Set to normal mode")
                print("  silent    - Set to silent mode")
                print("  turbo     - Set to turbo mode")
                print("  exit      - Exit interactive mode")
                print("  help      - Show this help")
            elif command.startswith("speed "):
                try:
                    speed = int(command.split()[1])
                    if MIN_SPEED <= speed <= MAX_SPEED:
                        # Simulate receiving a control message
                        mock_message = {
                            "datatype": MSG_TYPE_CONTROL,
                            "data": {"speed": speed}
                        }
                        await fan.handle_control_message(mock_message)
                        print(f"Speed set to {speed} (temporary)")
                        print(f"Actual speed will update in {fan.response_delay} seconds")
                    else:
                        print(f"Speed must be between {MIN_SPEED} and {MAX_SPEED}")
                except (ValueError, IndexError):
                    print("Usage: speed X (where X is 30-85)")
            elif command == "on":
                mock_message = {
                    "datatype": MSG_TYPE_CONTROL,
                    "data": {"mode": MODE_ON}
                }
                await fan.handle_control_message(mock_message)
                print("Fan turned ON")
            elif command == "off":
                mock_message = {
                    "datatype": MSG_TYPE_CONTROL,
                    "data": {"mode": MODE_OFF}
                }
                await fan.handle_control_message(mock_message)
                print("Fan turned OFF")
            elif command == "normal":
                mock_message = {
                    "datatype": MSG_TYPE_CONTROL,
                    "data": {"mode": MODE_NORMAL}
                }
                await fan.handle_control_message(mock_message)
                print("Mode set to NORMAL")
            elif command == "silent":
                mock_message = {
                    "datatype": MSG_TYPE_CONTROL,
                    "data": {"mode": MODE_SILENT, "speed": MIN_SPEED}
                }
                await fan.handle_control_message(mock_message)
                print("Mode set to SILENT (speed set to minimum)")
                print(f"Actual speed will update in {fan.response_delay} seconds")
            elif command == "turbo":
                mock_message = {
                    "datatype": MSG_TYPE_CONTROL,
                    "data": {"mode": MODE_TURBO, "speed": MAX_SPEED}
                }
                await fan.handle_control_message(mock_message)
                print("Mode set to TURBO (speed set to maximum)")
                print(f"Actual speed will update in {fan.response_delay} seconds")
            elif command:
                print(f"Unknown command: {command}")
                print("Type 'help' for available commands")

        except KeyboardInterrupt:
            print("\nExiting interactive mode...")
            break
        except EOFError:
            print("\nExiting interactive mode...")
            break

async def main():
    """Main function."""
    import argparse

    parser = argparse.ArgumentParser(description="Mock fan device for Home Assistant")
    parser.add_argument("--id", default="mock_fan_1", help="Fan ID/name")
    parser.add_argument("--host", default="192.168.31.244", help="Home Assistant IP address")
    parser.add_argument("--port", type=int, default=9000, help="TCP server port")
    parser.add_argument("--delay", type=float, default=2.0, help="Fan response delay in seconds")
    parser.add_argument("--interactive", action="store_true", help="Enable interactive mode")

    args = parser.parse_args()

    fan = MockFan(args.id, args.host, args.port)
    fan.response_delay = args.delay

    # Start the fan in background
    fan_task = asyncio.create_task(fan.run())

    try:
        if args.interactive:
            # Wait a bit for connection
            await asyncio.sleep(2)
            await interactive_mode(fan)
        else:
            # Run forever
            await fan_task

    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        # Cleanup
        fan_task.cancel()
        await fan.disconnect()

if __name__ == "__main__":
    asyncio.run(main())