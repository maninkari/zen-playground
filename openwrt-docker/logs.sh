#!/bin/bash
# View OpenWrt container logs

cd "$(dirname "$0")"
docker-compose logs -f openwrt
