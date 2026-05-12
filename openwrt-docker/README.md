# CPE Simulator (Docker)

A containerised TR-069 CPE simulator. This is **not** real OpenWrt — it is a Python script that speaks the TR-069 protocol. It registers with the ACS, responds to commands, and maintains an in-memory device state, but does not perform actual network configuration.

For real OpenWrt behaviour, use `openwrt-vm/` instead.

## Quick Start

```bash
# Start the container
docker compose up -d

# View logs (shows TR-069 session activity)
docker compose logs -f

# Stop
docker compose down
```

## Configuration

Set via environment variables in `docker-compose.yml` or via a `.env` file:

| Variable         | Default              | Description                  |
| ---------------- | -------------------- | ---------------------------- |
| `SERIAL_NUMBER`  | `DOCKER-CPE-001`     | Device serial shown in ACS   |
| `MANUFACTURER`   | `DockerCPE`          | Manufacturer name            |
| `INFORM_INTERVAL`| `30`                 | Seconds between Inform calls |
| `ACS_URL`        | `http://host.docker.internal:7547/acs` | ACS endpoint |

## Running Multiple Simulators

```bash
# Each gets a unique serial number
SERIAL_NUMBER=CPE-002 docker compose up -d
SERIAL_NUMBER=CPE-003 docker compose up -d
```

Or duplicate the service in `docker-compose.yml` with different `SERIAL_NUMBER` values.

## What It Simulates

- Sends periodic Inform messages to the ACS
- Responds to `GetParameterValues` — returns values from in-memory state
- Responds to `SetParameterValues` — updates in-memory state (not real config)
- Responds to `Reboot` — acknowledges without rebooting
- Maintains WiFi SSID, password, firmware version in memory

## Files

- `Dockerfile` — builds a Python Alpine image; copies `simulate-client.py` from project root
- `docker-compose.yml` — service definition with environment variables
- `start.sh` / `stop.sh` / `logs.sh` / `shell.sh` — convenience wrappers
