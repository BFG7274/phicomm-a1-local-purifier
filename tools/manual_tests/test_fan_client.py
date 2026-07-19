#!/usr/bin/env python3
"""Test client for LocalPA1 fan integration."""
import asyncio
import json
import time
import random

# Message components
HEADER = b'\xaa\x7f\x1e\x15~b9\x8f\x0b\x00\x00\x00\x00\x00\x00\x00\x00\xb0\xf8\x93&\xe7Q\x00=A1\x04'
FOOTER = b'\xff#END#'

def create_mode_message(speed: int, mode: int) -> bytes:
    """Create mode update message."""
    message = {
        "datatype": "mode",
        "data": {
            "speed": speed,
            "mode": mode
        }
    }
    message_json = json.dumps(message)
    return HEADER + message_json.encode() + FOOTER

def create_control_response(speed: int, mode: int) -> bytes:
    """Create control response message."""
    message = {
        "datatype": "mode",  # Respond with mode update
        "data": {
            "speed": speed,
            "mode": mode
        }
    }
    message_json = json.dumps(message)
    return HEADER + message_json.encode() + FOOTER

async def handle_client(reader, writer):
    """Handle client connection."""
    addr = writer.get_extra_info('peername')
    print(f"Connected to Home Assistant at {addr}")

    # Initial state
    current_speed = 50
    current_mode = 2  # Normal mode

    try:
        while True:
            # Send periodic updates
            update_msg = create_mode_message(current_speed, current_mode)
            writer.write(update_msg)
            await writer.drain()
            print(f"Sent update: speed={current_speed}, mode={current_mode}")

            # Wait for commands from Home Assistant
            try:
                data = await asyncio.wait_for(reader.read(1024), timeout=5.0)
                if data:
                    # Parse control command
                    data_str = data.decode('utf-8', errors='ignore')
                    start = data_str.find('{')
                    end = data_str.rfind('}')

                    if start != -1 and end != -1:
                        json_str = data_str[start:end+1]
                        command = json.loads(json_str)

                        if command.get("datatype") == "control":
                            control_data = command.get("data", {})

                            if "speed" in control_data:
                                current_speed = control_data["speed"]
                                print(f"Speed changed to: {current_speed}")

                            if "mode" in control_data:
                                current_mode = control_data["mode"]
                                print(f"Mode changed to: {current_mode}")

                                # Handle special modes
                                if current_mode == 4:  # Silent mode
                                    current_speed = 30
                                    print(f"Silent mode: speed fixed to 30")
                                elif current_mode == 5:  # Turbo mode
                                    current_speed = 85
                                    print(f"Turbo mode: speed fixed to 85")

                            # Send response
                            response = create_control_response(current_speed, current_mode)
                            writer.write(response)
                            await writer.drain()
                            print(f"Sent response: speed={current_speed}, mode={current_mode}")

            except asyncio.TimeoutError:
                continue

            # Wait before next update
            await asyncio.sleep(10)

    except (ConnectionResetError, asyncio.IncompleteReadError):
        print("Connection closed by Home Assistant")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        writer.close()
        await writer.wait_closed()
        print("Connection closed")

async def main():
    """Main function."""
    server = await asyncio.start_server(
        handle_client,
        '127.0.0.1',
        9000
    )

    addr = server.sockets[0].getsockname()
    print(f'Test fan client listening on {addr}')

    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nTest client stopped")