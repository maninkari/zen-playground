#!/bin/bash
# Stop OpenWrt VM

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="${SCRIPT_DIR}/.vm.pid"

if [ ! -f "${PID_FILE}" ]; then
    echo "VM is not running (no PID file found)"
    exit 0
fi

PID=$(cat "${PID_FILE}")

if ! ps -p "${PID}" > /dev/null 2>&1; then
    echo "VM is not running (stale PID file)"
    rm "${PID_FILE}"
    exit 0
fi

echo "Stopping VM (PID: ${PID})..."
kill "${PID}"

# Wait for process to terminate
for i in {1..10}; do
    if ! ps -p "${PID}" > /dev/null 2>&1; then
        rm "${PID_FILE}"
        echo "VM stopped successfully"
        exit 0
    fi
    sleep 1
done

# Force kill if still running
if ps -p "${PID}" > /dev/null 2>&1; then
    echo "Force killing VM..."
    kill -9 "${PID}"
    rm "${PID_FILE}"
    echo "VM stopped (forced)"
else
    rm "${PID_FILE}"
    echo "VM stopped successfully"
fi
