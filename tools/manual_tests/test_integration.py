#!/usr/bin/env python3
"""Test script for LocalPA1 fan integration."""
import asyncio
import json
import socket
import time

def create_test_message(speed: int, mode: int, msg_type: str = "mode") -> bytes:
    """Create test message."""
    header = b'\xaa\x7f\x1e\x15~b9\x8f\x0b\x00\x00\x00\x00\x00\x00\x00\x00\xb0\xf8\x93&\xe7Q\x00=A1\x04'
    footer = b'\xff#END#'

    message = {
        "datatype": msg_type,
        "data": {
            "speed": speed,
            "mode": mode
        }
    }
    message_json = json.dumps(message)
    return header + message_json.encode() + footer

async def test_fan_client():
    """Test fan client that connects to Home Assistant."""
    print("Starting test fan client...")

    reader, writer = await asyncio.open_connection('192.168.31.16', 9000)
    print("Connected to Home Assistant")

    try:
        # Send initial status
        msg = create_test_message(50, 2)  # speed=50, mode=normal
        writer.write(msg)
        await writer.drain()
        print("Sent initial status: speed=50, mode=normal")

        # Listen for commands
        while True:
            try:
                data = await asyncio.wait_for(reader.read(1024), timeout=2.0)
                if data:
                    # Parse command
                    data_str = data.decode('utf-8', errors='ignore')
                    start = data_str.find('{')
                    end = data_str.rfind('}')

                    if start != -1 and end != -1:
                        json_str = data_str[start:end+1]
                        command = json.loads(json_str)

                        print(f"Received command: {command}")

                        # Send response
                        response = create_test_message(55, 2)  # Example response
                        writer.write(response)
                        await writer.drain()
                        print("Sent response")

            except asyncio.TimeoutError:
                # Send periodic update
                msg = create_test_message(55, 2)
                writer.write(msg)
                await writer.drain()
                print("Sent periodic update")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        writer.close()
        await writer.wait_closed()
        print("Connection closed")

def test_message_parsing():
    """Test message parsing."""
    print("\nTesting message parsing...")

    # Test mode message
    mode_msg = create_test_message(58, 2, "mode")
    print(f"Mode message: {mode_msg[:50]}...")

    # Test control message
    control_msg = create_test_message(60, 1, "control")
    print(f"Control message: {control_msg[:50]}...")

    # Test parsing
    data_str = mode_msg.decode('utf-8', errors='ignore')
    start = data_str.find('{')
    end = data_str.rfind('}')

    if start != -1 and end != -1:
        json_str = data_str[start:end+1]
        message = json.loads(json_str)
        print(f"Parsed message: {message}")

def main():
    """Main test function."""
    print("LocalPA1 Fan Integration Test")
    print("=" * 50)

    # Test message parsing
    test_message_parsing()

    print("\nTo test the full integration:")
    print("1. Install the integration in Home Assistant")
    print("2. Add a fan with IP address 127.0.0.1")
    print("3. Run: python3 tools/manual_tests/mock_fan.py --host <home-assistant-ip> --port 9000 --interactive")
    print("4. Control the fan from Home Assistant UI")

if __name__ == "__main__":
    main()
