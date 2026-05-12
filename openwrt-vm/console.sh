#!/bin/bash
# Connect to VM serial console (for troubleshooting)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${SCRIPT_DIR}/.vm.pid"

if [ ! -f "${PID_FILE}" ]; then
    echo "Error: VM is not running"
    echo "Start it with: ./start.sh"
    exit 1
fi

echo "Note: The VM is running in -nographic mode with -daemonize"
echo "Serial console access is not available in this mode."
echo "Use ./ssh.sh to access the VM instead."
echo ""
echo "To run with console access (not daemonized):"
echo "  1. Stop the VM: ./stop.sh"
echo "  2. Edit start.sh to remove -daemonize and -pidfile"
echo "  3. Start again: ./start.sh"
