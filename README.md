# TR-069 ACS Development Environment

A complete TR-069 (CWMP) development and testing environment with a Python ACS server, a web dashboard, and multiple CPE options ranging from a lightweight simulator to a full OpenWrt VM.

## Key Terms

**TR-069 (CWMP)** — A protocol that ISPs use to remotely manage customer routers and modems. It defines how a central server communicates with devices in the field.

**ACS (Auto Configuration Server)** — The server side. This is what you're building. It sends commands to routers: read settings, change WiFi passwords, push firmware updates, reboot devices, etc.

**CPE (Customer Premises Equipment)** — The device side. This is the router or modem sitting at the customer's home. It initiates the connection to the ACS, reports its status, and executes commands sent by the ACS.

**Inform** — The heartbeat message a CPE sends to the ACS on a schedule (e.g. every 30 seconds in the simulator, every 2 minutes in OpenWrt). It says "I'm alive, here's my info." This is also when the ACS delivers any queued commands.

**easycwmp** — An open-source TR-069 client that runs on OpenWrt routers. It handles the CPE side of the protocol and hooks into OpenWrt's `uci` configuration system to actually apply changes (WiFi settings, etc.).

**Session** — A single exchange between a CPE and the ACS, starting with an Inform and ending when both sides have nothing left to say. Commands are queued on the ACS and delivered during the next session.

**GetParameterValues / SetParameterValues** — The two main TR-069 operations. Get reads a value from the router (e.g. current firmware version). Set changes a value on the router (e.g. WiFi SSID or password).

## Project Structure

```text
zen-playground/
├── acs-server/              # TR-069 ACS server
│   ├── src/
│   │   ├── main.py          # FastAPI app + all endpoints
│   │   ├── soap_handler.py  # SOAP XML parsing/generation
│   │   ├── device_manager.py # Device registry + session management
│   │   ├── rpc_methods.py   # TR-069 RPC handlers
│   │   └── models.py        # Data models
│   └── static/
│       └── dashboard.html   # Web UI — http://localhost:7547/dashboard
│
├── simulate-client.py       # Lightweight CPE simulator (no VM needed)
│                            # Run multiple instances to test with a fleet
│
├── openwrt-docker/          # Python CPE simulator in Docker
│   ├── simulate-client.py   # Same simulator, containerised
│   └── docker-compose.yml   # Serial: DOCKER-CPE-001, interval: 30s
│                            # NOTE: NOT real OpenWrt — Python script only
│
├── openwrt-vm/              # Real OpenWrt in QEMU (recommended for real testing)
│   ├── setup.sh             # Download correct image (auto-detects ARM64 / x86)
│   ├── start.sh             # Start VM (hardware-accelerated on Apple Silicon)
│   ├── stop.sh              # Stop VM
│   ├── ssh.sh               # SSH into VM
│   └── configure-cwmp.sh    # Install & configure easycwmp (run once)
│
├── start-demo.sh            # Shortcut: starts simulate-client.py with a banner
├── test-acs.sh              # Automated ACS protocol tests
└── OVERVIEW.md              # Deep-dive architecture and protocol reference
```

## CPE Options — Which One to Use

| Option               | How real               | Use when                   |
| -------------------- | ---------------------- | -------------------------- |
| `simulate-client.py` | Fake — protocol only   | Quick dev/testing          |
| `openwrt-docker/`    | Fake — protocol only   | Same as above, always-on   |
| `openwrt-vm/`        | Real OpenWrt + easycwmp | Realistic testing          |
| Physical router      | Fully real             | Production validation      |

## Quick Start

### 1. Start the ACS Server

```bash
cd acs-server
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m src.main
```

Server runs on `http://localhost:7547`. **Restart required after code changes** (no auto-reload).

Open the dashboard: `http://localhost:7547/dashboard`

### 2. Connect a CPE

**Option A — Simulator (fastest):**

```bash
# From the project root — each run is a new simulated device
python simulate-client.py

# Run in multiple terminals to simulate a fleet
```

**Option B — OpenWrt VM (real behaviour):**

```bash
cd openwrt-vm
./setup.sh             # First time only — downloads correct image for your CPU
./start.sh             # Starts VM (ARM64 on Apple Silicon, x86 otherwise)
# Wait ~30 seconds for boot, then:
./configure-cwmp.sh    # First time only — installs easycwmp, points it at ACS
```

SSH access: `./ssh.sh` or `ssh -p 2222 root@localhost` (no password)

Web UI: `http://localhost:8080`

## ACS API

All commands are **queued** — delivered on the device's next Inform (every 30s for simulator, every 120s for OpenWrt VM). No active session required.

### List devices

```bash
curl http://localhost:7547/devices
```

### Read a parameter from the router

```bash
curl -X POST http://localhost:7547/provision/SERIAL_NUMBER/get-parameters \
  -H "Content-Type: application/json" \
  -d '["Device.DeviceInfo.SoftwareVersion"]'
```

### Set parameters on the router

```bash
curl -X POST http://localhost:7547/provision/SERIAL_NUMBER/set-parameters \
  -H "Content-Type: application/json" \
  -d '{"Device.WiFi.SSID.1.SSID": "MyNetwork", "Device.WiFi.AccessPoint.1.Security.KeyPassphrase": "mypassword"}'
```

### Reboot the router

```bash
curl -X POST http://localhost:7547/provision/SERIAL_NUMBER/reboot
```

## Dashboard

Open `http://localhost:7547/dashboard` for a visual interface with:

- Live device list with cached parameters
- **Configure WiFi** — set SSID and password
- **Set Parameter** — send any TR-069 parameter change
- **Read from Router** — request a live value
- **Reboot** — reboot the device
- Activity log showing all communication

## Architecture

### Session Management

- Sessions are created when a device sends an Inform
- Sessions expire after 5 minutes of inactivity
- Operations queued between sessions are held at the device level and delivered on the next Inform

### Supported RPC Methods

- `Inform` / `InformResponse`
- `GetParameterValues` / `GetParameterValuesResponse`
- `SetParameterValues` / `SetParameterValuesResponse`
- `Reboot` / `RebootResponse`
- `TransferComplete` / `TransferCompleteResponse`

## Troubleshooting

**Port 7547 already in use:**

```bash
lsof -i :7547   # find the PID
kill <PID>
```

**VM SSH not responding:**

- Wait 30–60 seconds after `./start.sh` for boot to complete
- On Apple Silicon, make sure you used `./setup.sh` to get the ARM64 image

**VM can't reach ACS:**

```bash
# From inside the VM (./ssh.sh):
ping 10.0.2.2               # host is reachable?
curl http://10.0.2.2:7547/  # ACS reachable?
logread | grep easycwmp     # easycwmp logs
```

**easycwmp not sending Informs:**

```bash
# Inside VM:
/etc/init.d/easycwmpd restart
uci show easycwmp
```

## Next Steps

- [ ] Add authentication to ACS endpoints
- [ ] Persistent device storage (SQLite/PostgreSQL) — currently in-memory only
- [ ] Connection Request — ACS-initiated sessions (currently CPE-initiated only)
- [ ] FactoryReset, ScheduleInform RPC methods
- [ ] Firmware upgrade flow (Download + TransferComplete)
- [ ] Device grouping and bulk operations

## Resources

- [TR-069 Specification](https://www.broadband-forum.org/technical/download/TR-069.pdf)
- [OpenWrt Documentation](https://openwrt.org/docs/start)
- [easycwmp GitHub](https://github.com/freecwmp/easycwmp)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
