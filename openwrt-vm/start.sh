#!/bin/bash
# Start OpenWrt VM with QEMU

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_FILE="${SCRIPT_DIR}/images/openwrt.img"
PID_FILE="${SCRIPT_DIR}/.vm.pid"

if [ ! -f "${IMAGE_FILE}" ]; then
    echo "Error: OpenWrt image not found — run ./setup.sh first"
    exit 1
fi

if [ -f "${PID_FILE}" ]; then
    PID=$(cat "${PID_FILE}")
    if ps -p "${PID}" > /dev/null 2>&1; then
        echo "VM is already running (PID: ${PID})"
        echo "Use ./stop.sh to stop it first"
        exit 1
    else
        rm "${PID_FILE}"
    fi
fi

# Detect architecture and pick the right QEMU + flags
ARCH=$(uname -m)
if [ "${ARCH}" = "arm64" ] || [ "${ARCH}" = "aarch64" ]; then
    QEMU_BIN="qemu-system-aarch64"
    # Find BIOS file — location varies by OS and install method
    BIOS_FILE=""
    for candidate in \
        /opt/homebrew/share/qemu/edk2-aarch64-code.fd \
        /usr/share/qemu/edk2-aarch64-code.fd \
        /usr/share/AAVMF/AAVMF_CODE.fd; do
        if [ -f "$candidate" ]; then
            BIOS_FILE="$candidate"
            break
        fi
    done
    if [ -z "$BIOS_FILE" ]; then
        echo "ERROR: Could not find ARM64 BIOS file (edk2-aarch64-code.fd)"
        echo "Try: brew install qemu  (macOS) or  sudo apt install ovmf  (Linux)"
        exit 1
    fi
    QEMU_EXTRA="-machine virt -cpu cortex-a57 -bios ${BIOS_FILE}"
    echo "Starting OpenWrt VM (ARM64 — hardware accelerated)..."
else
    QEMU_BIN="qemu-system-x86_64"
    QEMU_EXTRA="-cpu qemu64"
    echo "Starting OpenWrt VM (x86-64)..."
fi

echo ""
echo "  SSH:     ssh -p 2222 root@localhost  (or ./ssh.sh)"
echo "  Web UI:  http://localhost:8080"
echo "  ACS:     make sure server is running on port 7547"
echo ""

${QEMU_BIN} \
    ${QEMU_EXTRA} \
    -smp 2 \
    -display none \
    -m 512M \
    -drive file="${IMAGE_FILE}",format=raw,if=virtio \
    -netdev user,id=wan,hostfwd=tcp::2222-:22,hostfwd=tcp::8080-:80 \
    -device virtio-net-pci,netdev=wan \
    -daemonize \
    -pidfile "${PID_FILE}" 2>&1

sleep 3

if [ -f "${PID_FILE}" ] && ps -p "$(cat ${PID_FILE})" > /dev/null 2>&1; then
    echo "VM started (PID: $(cat ${PID_FILE}))"
    echo "Booting — SSH will be ready in ~30 seconds"
    echo "Run ./ssh.sh once it's up, then ./configure-cwmp.sh"
else
    echo "ERROR: VM failed to start. Try running manually to see errors:"
    echo "  ${QEMU_BIN} ${QEMU_EXTRA} -m 512M -drive file=${IMAGE_FILE},format=raw,if=virtio -netdev user,id=wan,hostfwd=tcp::2222-:22 -device virtio-net-pci,netdev=wan -nographic"
    exit 1
fi
