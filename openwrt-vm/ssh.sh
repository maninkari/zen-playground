#!/bin/bash
# SSH into OpenWrt VM

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${SCRIPT_DIR}/.vm.pid"

# Check if VM is running
if [ ! -f "${PID_FILE}" ]; then
    echo "Error: VM is not running"
    echo "Start it with: ./start.sh"
    exit 1
fi

PID=$(cat "${PID_FILE}")
if ! ps -p "${PID}" > /dev/null 2>&1; then
    echo "Error: VM is not running (stale PID file)"
    rm "${PID_FILE}"
    echo "Start it with: ./start.sh"
    exit 1
fi

echo "Connecting to OpenWrt VM..."
echo "Default password: (none - just press enter)"
echo ""

# SSH with options to avoid host key checking for local VM
ssh -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    -o LogLevel=ERROR \
    -p 2222 \
    root@localhost
