#!/bin/bash
# Quick start script for mock fan

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting mock fan for Home Assistant..."
echo "Home Assistant IP: 192.168.31.244"
echo "Port: 9000"
echo "Response Delay: 2.0 seconds"
echo ""

# Check if Python3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed"
    exit 1
fi

# Run the mock fan with interactive mode
python3 "$SCRIPT_DIR/mock_fan.py" --id "living_room_fan" --host "192.168.31.244" --port 9000 --delay 2.0 --interactive
