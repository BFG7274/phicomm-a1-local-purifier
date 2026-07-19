#!/usr/bin/env python3
"""Simple test to connect to Home Assistant TCP server."""

import asyncio
import json
import logging
import sys

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants from the integration
DEFAULT_HEADER = b'\xaa\x7f\x1e\x15~b9\x8f\x0b\x00\x00\x00\x00\x00\x00\x00\x00\xb0\xf8\x93&\xe7Q\x00=A1\x04'
DEFAULT_FOOTER = b'\xff#END#'

async def test_connection(host="192.168.31.244", port=9000):
    """Test connection to Home Assistant TCP server."""
    print(f"Testing connection to {host}:{port}...")

    try:
        # Try to connect
        reader, writer = await asyncio.open_connection(host, port)
        print(f"✓ Successfully connected to {host}:{port}")

        # Get local IP
        sock = writer.get_extra_info('socket')
        if sock:
            local_ip = sock.getsockname()[0]
            print(f"  Local IP: {local_ip}")

        # Send a test message
        test_message = {
            "datatype": "mode",
            "data": {
                "speed": 50,
                "mode": 2  # NORMAL mode
            }
        }
        message_json = json.dumps(test_message)
        message = DEFAULT_HEADER + message_json.encode() + DEFAULT_FOOTER

        writer.write(message)
        await writer.drain()
        print("✓ Sent test message")

        # Try to read response (if any)
        try:
            data = await asyncio.wait_for(reader.read(1024), timeout=2.0)
            if data:
                print(f"✓ Received response: {data[:100]}...")
            else:
                print("✓ No response received (this is normal)")
        except asyncio.TimeoutError:
            print("✓ No response within 2 seconds (this is normal)")

        # Close connection
        writer.close()
        await writer.wait_closed()
        print("✓ Connection closed cleanly")

        return True

    except ConnectionRefusedError:
        print(f"✗ Connection refused. Make sure:")
        print(f"  1. Home Assistant is running")
        print(f"  2. The custom fan integration is loaded")
        print(f"  3. TCP server is listening on port {port}")
        print(f"  4. Firewall allows connections on port {port}")
        return False
    except OSError as e:
        print(f"✗ Network error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False

async def check_port(host="192.168.31.244", port=9000):
    """Check if port is open using asyncio."""
    print(f"\nChecking if port {port} is open...")
    try:
        reader, writer = await asyncio.open_connection(host, port)
        writer.close()
        await writer.wait_closed()
        print(f"✓ Port {port} is open and accepting connections")
        return True
    except (ConnectionRefusedError, OSError):
        print(f"✗ Port {port} is not open or not accepting connections")
        return False
    except Exception as e:
        print(f"✗ Error checking port: {e}")
        return False

async def main():
    """Run connection tests."""
    print("="*60)
    print("Home Assistant Fan Integration Connection Test")
    print("="*60)

    host = "192.168.31.244"
    port = 9000

    # Check if port is open
    port_open = await check_port(host, port)
    if not port_open:
        print("\nTroubleshooting steps:")
        print("1. Make sure Home Assistant is running")
        print("2. Check if the custom fan integration is loaded:")
        print("   - Look for 'TCP server started' in Home Assistant logs")
        print("3. Check if port 9000 is being used by another application:")
        print("   sudo lsof -i :9000")
        print("   sudo netstat -tlnp | grep :9000")
        print("4. Try restarting Home Assistant")
        return

    # Test connection and communication
    print("\n" + "="*60)
    print("Testing full connection and communication...")
    success = await test_connection(host, port)

    if success:
        print("\n" + "="*60)
        print("✓ All tests passed!")
        print("\nNext steps:")
        print("1. Run the mock fan to simulate a real fan:")
        print("   python3 mock_fan.py")
        print("2. Or run with interactive mode:")
        print("   python3 mock_fan.py --interactive")
    else:
        print("\n" + "="*60)
        print("✗ Tests failed")
        print("\nCheck the Home Assistant logs for errors:")
        print("tail -f /path/to/homeassistant/home-assistant.log | grep -i 'phicomm_a1_local_purifier\\|TCP server'")

if __name__ == "__main__":
    asyncio.run(main())
