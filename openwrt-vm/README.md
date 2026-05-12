# OpenWrt Virtual Machine

QEMU-based OpenWrt VM for realistic TR-069 testing. Unlike the Python simulator, this runs a real OpenWrt OS with `easycwmp` — commands sent from the ACS actually execute via `uci` and affect the router's configuration.

## Prerequisites

```bash
# macOS (installs both x86 and ARM64 QEMU)
brew install qemu

# Ubuntu/Debian
sudo apt install qemu-system-arm qemu-system-x86

# Fedora
sudo dnf install qemu-system-arm qemu-system-x86
```

`setup.sh` auto-detects your CPU and downloads the correct OpenWrt image (ARM64 on Apple Silicon, x86-64 otherwise).

## Quick Start

```bash
# 1. Download the correct OpenWrt image for your CPU (first time only)
./setup.sh

# 2. Start the VM
./start.sh

# 3. Wait ~30 seconds for boot, then SSH in to verify
./ssh.sh

# 4. Install and configure easycwmp (first time only)
./configure-cwmp.sh
```

## Network

| Access | Address |
| ------ | ------- |
| SSH | `ssh -p 2222 root@localhost` (no password) |
| Web UI | `http://localhost:8080` |
| Host IP from VM | `10.0.2.2` |

## Scripts

| Script | Description |
| ------ | ----------- |
| `setup.sh` | Download OpenWrt image for your CPU architecture |
| `start.sh` | Start VM in background (hardware-accelerated on Apple Silicon) |
| `stop.sh` | Stop running VM |
| `ssh.sh` | SSH into VM |
| `configure-cwmp.sh` | Install easycwmp and point it at the ACS (run once) |

## Manual easycwmp Configuration

If you prefer to configure manually inside the VM:

```bash
./ssh.sh

# Inside VM:
opkg update
opkg install easycwmp

uci set easycwmp.@acs[0].url='http://10.0.2.2:7547/acs'
uci set easycwmp.@acs[0].periodic_inform_enable='1'
uci set easycwmp.@acs[0].periodic_inform_interval='120'
uci set easycwmp.@local[0].interface='lan'
uci commit easycwmp

/etc/init.d/easycwmpd enable
/etc/init.d/easycwmpd restart

# Confirm it's running
logread -f | grep easycwmp
```

The VM sends Inform messages every 120 seconds by default. To reduce for testing:

```bash
uci set easycwmp.@acs[0].periodic_inform_interval='30'
uci commit easycwmp
/etc/init.d/easycwmpd restart
```

## Troubleshooting

**VM won't start:**

- Check QEMU is installed: `qemu-system-aarch64 --version` (Apple Silicon) or `qemu-system-x86_64 --version`
- Check image exists: `ls -lh images/openwrt.img`
- If image is wrong architecture, delete it and re-run `./setup.sh`

**SSH times out:**

- Wait 30–60 seconds after `./start.sh` — the VM needs time to boot
- On Apple Silicon, ensure you used `./setup.sh` to get the ARM64 image (x86 image runs in slow emulation)

**easycwmp not connecting to ACS:**

```bash
# Inside VM:
ping 10.0.2.2                  # can the VM reach the host?
curl http://10.0.2.2:7547/     # can it reach the ACS?
logread | grep easycwmp        # any error messages?
uci show easycwmp              # check config
/etc/init.d/easycwmpd restart  # restart service
```

## Running Interactive (with console output)

```bash
# Edit start.sh: remove the -daemonize and -pidfile lines, then:
./start.sh
# Use Ctrl-A then X to exit QEMU
```
