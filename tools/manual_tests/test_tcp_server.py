#!/usr/bin/env python3
"""Test TCP server startup."""
import asyncio
import socket

async def test_port_available(port=9000):
    """Test if port is available."""
    try:
        # Try to bind to the port
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(('0.0.0.0', port))
        sock.close()
        print(f"Port {port} is available")
        return True
    except OSError as e:
        print(f"Port {port} is not available: {e}")
        return False

async def test_connect_to_port(port=9000):
    """Test if we can connect to the port."""
    try:
        reader, writer = await asyncio.open_connection('127.0.0.1', port)
        writer.close()
        await writer.wait_closed()
        print(f"Successfully connected to port {port}")
        return True
    except (ConnectionRefusedError, OSError) as e:
        print(f"Cannot connect to port {port}: {e}")
        return False

async def main():
    """Run tests."""
    print("Testing TCP server port 9000...")

    # Test if port is available
    available = await test_port_available(9000)

    # Test if something is listening on the port
    listening = await test_connect_to_port(9000)

    if not available:
        print("\nPort 9000 is not available. Possible reasons:")
        print("1. Another process is using port 9000")
        print("2. Home Assistant integration failed to start TCP server")
        print("3. Port is blocked by firewall")

    if listening:
        print("\nSomething is listening on port 9000. This could be:")
        print("1. The custom fan integration TCP server")
        print("2. Another application using port 9000")
    else:
        print("\nNothing is listening on port 9000. The TCP server may not have started.")

if __name__ == "__main__":
    asyncio.run(main())