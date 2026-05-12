#!/bin/bash
# Quick demo script - starts simulated client

echo "╔══════════════════════════════════════════╗"
echo "║  TR-069 ACS Demo Environment             ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "Starting simulated TR-069 client..."
echo ""
echo "Dashboard: http://localhost:7547/dashboard"
echo "ACS API:   http://localhost:7547/"
echo ""
echo "Press Ctrl+C to stop"
echo ""

cd "$(dirname "$0")"
python3 simulate-client.py
