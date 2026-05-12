# TR-069 ACS — Architecture Overview

For setup instructions and API reference see `README.md`. This document covers the protocol internals and data flow.

## How TR-069 Works

The CPE (router) always initiates. The ACS cannot call the router directly — it queues commands and delivers them when the router checks in.

```
Router (CPE)                          ACS Server
────────────                          ──────────
Boot / timer fires
  │
  └─→ HTTP POST /acs
      <Inform>                        ├─ Parse Inform
        <SerialNumber>ABC123</...>    ├─ Register device
        <ParameterList>...</...>      ├─ Store parameters
      </Inform>                       │
                                      └─→ <InformResponse>
  ←──────────────────────────────────
  │
  └─→ HTTP POST /acs (empty body)     ├─ Check operation queue
                                      │
                          (if queued) └─→ <GetParameterValues> or
                                          <SetParameterValues> or
                                          <Reboot>
  ←──────────────────────────────────
  │
  └─→ HTTP POST /acs                  ├─ Handle response
      <GetParameterValuesResponse>    ├─ Store updated values
      or <SetParameterValuesResponse> │
      or <RebootResponse>             └─→ (empty — session ends)
  ←──────────────────────────────────

  (waits for next inform interval, repeats)
```

## Session Lifecycle

1. CPE sends Inform → session created, pending device operations loaded into session
2. ACS responds with InformResponse
3. CPE sends empty POST → ACS delivers next queued operation, or ends session
4. CPE responds to operation → ACS delivers next, or ends session
5. Session ends when queue is empty (ACS sends empty response)
6. Sessions expire after 5 minutes of inactivity regardless

## Operation Queue

Commands (GetParameterValues, SetParameterValues, Reboot) are queued in two places:

```
User queues command
        │
        ├─ Active session exists? ──→ Queue on session → delivered this Inform cycle
        │
        └─ No session? ──────────→ Queue on device → delivered next Inform cycle
                                   (persists across restarts until device connects)
```

This means commands always work — you never get "no active session" errors.

## Code Structure

```
acs-server/src/
│
├── main.py              FastAPI app — all HTTP endpoints
│                        POST /acs          CPE connects here
│                        GET  /devices      list registered devices
│                        POST /provision/{id}/get-parameters
│                        POST /provision/{id}/set-parameters
│                        POST /provision/{id}/reboot
│
├── soap_handler.py      SOAP XML parsing and generation
│                        parse_request()       Inform → Python dict
│                        create_response()     Python dict → SOAP XML
│                        extract_device_id()   pull serial from raw XML
│
├── device_manager.py    State management
│                        DeviceManager         device registry + per-device op queue
│                        SessionManager        active sessions + session op queue
│
├── rpc_methods.py       TR-069 business logic
│                        handle_inform()                register/update device
│                        handle_get_parameter_values_response()
│                        create_get_parameter_values()
│                        create_set_parameter_values()
│                        create_reboot()
│
└── models.py            Pydantic models
                         Device    serial, manufacturer, status, parameters cache
                         Session   session_id, device_id, pending_operations queue
```

## What Happens on a SetParameterValues (WiFi change example)

```
Dashboard                 ACS Server                      Router (CPE)
─────────                 ──────────                      ────────────

POST /provision/X/set-parameters
  {"Device.WiFi.SSID.1.SSID": "MyNet"}
                          │
                          ├─ device_manager.queue_operation()
                          │  stored until next Inform
                          │
                          └─→ {"status": "queued"}

(30 seconds later — router sends Inform)
                                                          POST /acs
                                                          <Inform>...</Inform>
                          │
                          ├─ handle_inform()
                          ├─ pop_pending_operations() → loads WiFi change into session
                          └─→ <InformResponse>
                                                          ←────────
                                                          POST /acs (empty)
                          │
                          └─→ <SetParameterValues>
                                <Name>Device.WiFi.SSID.1.SSID</Name>
                                <Value>MyNet</Value>
                                                          ←────────
                                                          uci set wireless...
                                                          wifi reload
                                                          POST /acs
                                                          <SetParameterValuesResponse>
                                                            <Status>0</Status>
                          │
                          ├─ log status=0 (success)
                          └─→ (empty — session ends)
```

Note: with the Python simulator the `uci`/`wifi reload` step is replaced by updating an in-memory `device_state` dict. With the real OpenWrt VM + easycwmp, those commands actually run.

## CPE Options Compared

```
simulate-client.py          openwrt-docker/             openwrt-vm/
──────────────────          ───────────────             ───────────
Python script               Python script in Docker     Real OpenWrt in QEMU
Speaks TR-069 protocol      Speaks TR-069 protocol      easycwmp speaks TR-069
In-memory device_state      In-memory device_state      uci + kernel networking
No real networking          No real networking          Real virtual interfaces
Serial: random SIM####      Serial: DOCKER-CPE-001      Serial: from OpenWrt config
Interval: 30s               Interval: 30s               Interval: 120s (configurable)
```

## Security Notes (Development Only)

The current setup has no security — suitable for local development only:

- No authentication on ACS endpoints
- No TLS/HTTPS
- No input validation beyond SOAP parsing
- Sessions identified by cookie only

For production: add HTTP Basic Auth or OAuth2, TLS certificates, rate limiting, and proper SOAP input validation.

## Extending the ACS

**Add a new RPC method** (e.g. FactoryReset):

1. `rpc_methods.py` — add `create_factory_reset()` returning the params dict
2. `rpc_methods.py` — add `handle_factory_reset_response()` if the CPE responds with data
3. `main.py` — add an endpoint `POST /provision/{id}/factory-reset` that queues the op
4. `main.py` — add `elif method_name == "FactoryResetResponse":` in the SOAP handler
5. `simulate-client.py` — add `elif "<cwmp:FactoryReset" in response_text:` to parse it
