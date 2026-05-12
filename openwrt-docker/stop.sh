#!/bin/bash
# Stop OpenWrt Docker container

cd "$(dirname "$0")"
docker-compose down
echo "✓ Container stopped"
