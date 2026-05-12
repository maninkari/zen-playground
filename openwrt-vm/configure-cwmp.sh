#!/bin/bash
# Configure easycwmp on OpenWrt VM to connect to ACS

set -e

echo "=== Configuring easycwmp on OpenWrt VM ==="
echo ""
echo "This script will:"
echo "  1. Install easycwmp package"
echo "  2. Configure it to connect to your local ACS server"
echo "  3. Enable periodic inform"
echo "  4. Start the service"
echo ""

# Detect host IP (the VM can reach the host at this IP)
# When using QEMU user networking, the host is typically at 10.0.2.2
HOST_IP="10.0.2.2"
ACS_PORT="7547"
ACS_URL="http://${HOST_IP}:${ACS_PORT}/acs"

echo "ACS URL will be: ${ACS_URL}"
echo ""
read -p "Press Enter to continue or Ctrl-C to cancel..."

# SSH into VM and configure
ssh -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    -o LogLevel=ERROR \
    -p 2222 \
    root@localhost << EOF

echo "Updating package lists..."
opkg update

echo "Installing easycwmp..."
opkg install easycwmp

echo "Configuring easycwmp..."

# Configure ACS settings
uci set easycwmp.@acs[0].url='${ACS_URL}'
uci set easycwmp.@acs[0].userid='acs'
uci set easycwmp.@acs[0].passwd='acs123'
uci set easycwmp.@acs[0].periodic_inform_enable='1'
uci set easycwmp.@acs[0].periodic_inform_interval='120'

# Configure local settings
uci set easycwmp.@local[0].interface='lan'

# Commit changes
uci commit easycwmp

echo "Configuration saved. Current easycwmp config:"
uci show easycwmp

echo ""
echo "Starting easycwmp service..."
/etc/init.d/easycwmpd enable
/etc/init.d/easycwmpd restart

echo ""
echo "Checking service status..."
sleep 2
/etc/init.d/easycwmpd status || true

echo ""
echo "Configuration complete!"
echo ""
echo "easycwmp should now connect to ACS at: ${ACS_URL}"
echo "Periodic inform interval: 120 seconds"
echo ""
echo "To view logs:"
echo "  logread | grep easycwmp"
echo ""

EOF

echo ""
echo "=== Configuration Complete ==="
echo ""
echo "Next steps:"
echo "  1. Make sure your ACS server is running on the host"
echo "  2. Check ACS logs to see the Inform message"
echo "  3. Use SSH to view CPE logs: ./ssh.sh then run 'logread -f | grep easycwmp'"
echo ""
