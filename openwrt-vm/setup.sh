#!/bin/bash
# Setup script for OpenWrt VM with QEMU

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE_DIR="${SCRIPT_DIR}/images"
OPENWRT_VERSION="23.05.3"
IMAGE_FILE="${IMAGE_DIR}/openwrt.img"

echo "=== OpenWrt VM Setup ==="
echo "Version: ${OPENWRT_VERSION}"

# Detect architecture
ARCH=$(uname -m)
if [ "${ARCH}" = "arm64" ] || [ "${ARCH}" = "aarch64" ]; then
    echo "Architecture: ARM64 (Apple Silicon)"
    QEMU_BIN="qemu-system-aarch64"
    IMAGE_URL="https://downloads.openwrt.org/releases/${OPENWRT_VERSION}/targets/armsr/armv8/openwrt-${OPENWRT_VERSION}-armsr-armv8-generic-squashfs-combined-efi.img.gz"
else
    echo "Architecture: x86-64"
    QEMU_BIN="qemu-system-x86_64"
    IMAGE_URL="https://downloads.openwrt.org/releases/${OPENWRT_VERSION}/targets/x86/64/openwrt-${OPENWRT_VERSION}-x86-64-generic-ext4-combined.img.gz"
fi
echo ""

# Check for QEMU
if ! command -v "${QEMU_BIN}" &> /dev/null; then
    echo "Error: ${QEMU_BIN} not found"
    echo "Install QEMU: brew install qemu"
    exit 1
fi

mkdir -p "${IMAGE_DIR}"

if [ ! -f "${IMAGE_FILE}" ]; then
    echo "Downloading OpenWrt image..."
    TEMP_FILE="${IMAGE_DIR}/openwrt.img.gz"
    curl -L -o "${TEMP_FILE}" "${IMAGE_URL}"
    echo "Extracting image..."
    gunzip -c "${TEMP_FILE}" > "${IMAGE_FILE}"
    rm "${TEMP_FILE}"
    echo "Resizing image to 1GB..."
    qemu-img resize "${IMAGE_FILE}" 1G
    echo "Image ready at: ${IMAGE_FILE}"
else
    echo "Image already exists at: ${IMAGE_FILE}"
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Start the VM: ./start.sh"
echo "  2. SSH in: ./ssh.sh (no password)"
echo "  3. Configure easycwmp: ./configure-cwmp.sh"
echo ""
