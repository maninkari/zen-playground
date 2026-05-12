#!/bin/bash
# Start OpenWrt Docker container

echo "╔══════════════════════════════════════════╗"
echo "║   OpenWrt TR-069 CPE (Docker)            ║"
echo "╚══════════════════════════════════════════╝"
echo ""

cd "$(dirname "$0")"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running"
    echo "Please start Docker Desktop"
    exit 1
fi

# Build and start
echo "Building OpenWrt container..."
docker-compose build

echo ""
echo "Starting OpenWrt container..."
docker-compose up -d

echo ""
echo "✓ Container started"
echo ""
echo "To view logs:    docker-compose logs -f"
echo "To access shell: docker-compose exec openwrt sh"
echo "To stop:         docker-compose down"
echo ""
echo "The container will connect to ACS at:"
echo "  http://host.docker.internal:7547/acs"
echo ""
echo "Watch the dashboard for device registration!"
echo "  http://localhost:7547/dashboard"
