#!/bin/bash
# Access OpenWrt container shell

cd "$(dirname "$0")"
docker-compose exec openwrt sh
