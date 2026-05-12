#!/usr/bin/env python3
"""Simulated TR-069 CPE Client for Testing"""
import requests
import time
import random
import os
from datetime import datetime

# Configuration — all overridable via environment variables
ACS_URL = os.getenv("ACS_URL", "http://localhost:7547/acs")
SERIAL_NUMBER = os.getenv("SERIAL_NUMBER", f"SIM{random.randint(1000, 9999)}")
MANUFACTURER = os.getenv("MANUFACTURER", "SimulatedCPE")
OUI = os.getenv("OUI", "AABBCC")
PRODUCT_CLASS = os.getenv("PRODUCT_CLASS", "TestRouter")
INFORM_INTERVAL = int(os.getenv("INFORM_INTERVAL", "30"))

# In-memory store of parameters — updated by SetParameterValues
device_state = {
    "Device.DeviceInfo.SoftwareVersion": "1.0.0-simulated",
    "Device.DeviceInfo.HardwareVersion": "HW-SIM-v1",
    "Device.WiFi.SSID.1.SSID": "SimulatedWiFi",
    "Device.WiFi.AccessPoint.1.Security.KeyPassphrase": "changeme123",
    "Device.WiFi.AccessPoint.1.Security.ModeEnabled": "WPA2-Personal",
}

def create_inform_request():
    """Create a SOAP Inform message"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" xmlns:cwmp="urn:dslforum-org:cwmp-1-0">
<soap:Body>
<cwmp:Inform>
<DeviceId>
<Manufacturer>{MANUFACTURER}</Manufacturer>
<OUI>{OUI}</OUI>
<ProductClass>{PRODUCT_CLASS}</ProductClass>
<SerialNumber>{SERIAL_NUMBER}</SerialNumber>
</DeviceId>
<Event>
<EventStruct>
<EventCode>2 PERIODIC</EventCode>
<CommandKey></CommandKey>
</EventStruct>
</Event>
<MaxEnvelopes>1</MaxEnvelopes>
<CurrentTime>{datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')}</CurrentTime>
<RetryCount>0</RetryCount>
<ParameterList>
<ParameterValueStruct>
<Name>Device.DeviceInfo.SoftwareVersion</Name>
<Value>1.0.0-simulated</Value>
</ParameterValueStruct>
<ParameterValueStruct>
<Name>Device.DeviceInfo.HardwareVersion</Name>
<Value>HW-SIM-v1</Value>
</ParameterValueStruct>
</ParameterList>
</cwmp:Inform>
</soap:Body>
</soap:Envelope>"""

def create_reboot_response():
    """Create RebootResponse"""
    return """<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" xmlns:cwmp="urn:dslforum-org:cwmp-1-0">
<soap:Body>
<cwmp:RebootResponse>
</cwmp:RebootResponse>
</soap:Body>
</soap:Envelope>"""

def create_get_parameter_values_response(params):
    """Create GetParameterValuesResponse using current device_state"""
    param_values = ""
    for param in params:
        value = device_state.get(param, f"unknown-{param.split('.')[-1]}")
        param_values += f"""
<ParameterValueStruct>
<Name>{param}</Name>
<Value>{value}</Value>
</ParameterValueStruct>"""

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" xmlns:cwmp="urn:dslforum-org:cwmp-1-0">
<soap:Body>
<cwmp:GetParameterValuesResponse>
<ParameterList>
{param_values}
</ParameterList>
</cwmp:GetParameterValuesResponse>
</soap:Body>
</soap:Envelope>"""

def parse_soap_method(response_text):
    """Extract method name from SOAP response"""
    if not response_text.strip():
        return None

    if "<cwmp:InformResponse" in response_text:
        return "InformResponse"
    elif "<cwmp:Reboot" in response_text:
        return "Reboot"
    elif "<cwmp:GetParameterValues" in response_text:
        import re
        params = re.findall(r'<string>(.*?)</string>', response_text)
        return ("GetParameterValues", params)
    elif "<cwmp:SetParameterValues" in response_text:
        import re
        names  = re.findall(r'<Name>(.*?)</Name>', response_text)
        values = re.findall(r'<Value>(.*?)</Value>', response_text)
        return ("SetParameterValues", dict(zip(names, values)))
    return None

def run_session():
    """Run a single TR-069 session"""
    session = requests.Session()

    print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Starting session for {SERIAL_NUMBER}")

    # Send Inform
    print(f"  → Sending Inform...")
    response = session.post(
        ACS_URL,
        data=create_inform_request(),
        headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": ""}
    )

    if response.status_code != 200:
        print(f"  ✗ Error: {response.status_code}")
        return

    print(f"  ✓ Received InformResponse")

    # Process ACS commands
    while True:
        method = parse_soap_method(response.text)

        if method is None:
            print(f"  ✓ Session ended (empty response)")
            break

        if method == "InformResponse":
            # ACS acknowledged Inform, wait for next message
            print(f"  → Sending empty (waiting for commands)...")
            response = session.post(
                ACS_URL,
                data="",
                headers={"Content-Type": "text/xml; charset=utf-8"}
            )
            continue

        elif method == "Reboot":
            print(f"  ← Received Reboot command")
            print(f"  → Sending RebootResponse...")
            response = session.post(
                ACS_URL,
                data=create_reboot_response(),
                headers={"Content-Type": "text/xml; charset=utf-8"}
            )
            print(f"  ✓ Reboot acknowledged (would reboot now)")

        elif isinstance(method, tuple) and method[0] == "GetParameterValues":
            params = method[1]
            print(f"  ← Received GetParameterValues ({len(params)} params)")
            print(f"  → Sending GetParameterValuesResponse...")
            response = session.post(
                ACS_URL,
                data=create_get_parameter_values_response(params),
                headers={"Content-Type": "text/xml; charset=utf-8"}
            )
            print(f"  ✓ Parameters sent")

        elif isinstance(method, tuple) and method[0] == "SetParameterValues":
            settings = method[1]
            print(f"  ← Received SetParameterValues ({len(settings)} params)")
            for name, value in settings.items():
                device_state[name] = value
                print(f"     SET {name} = {value}")
            print(f"  → Sending SetParameterValuesResponse (status=0)...")
            response = session.post(
                ACS_URL,
                data="""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" xmlns:cwmp="urn:dslforum-org:cwmp-1-0">
<soap:Body><cwmp:SetParameterValuesResponse><Status>0</Status></cwmp:SetParameterValuesResponse></soap:Body>
</soap:Envelope>""",
                headers={"Content-Type": "text/xml; charset=utf-8"}
            )
            print(f"  ✓ Settings applied")

        else:
            print(f"  ? Unknown method: {method}")
            break

def main():
    """Main loop - periodic inform"""
    print(f"╔══════════════════════════════════════════╗")
    print(f"║   TR-069 Simulated Client                ║")
    print(f"╚══════════════════════════════════════════╝")
    print(f"")
    print(f"Device ID: {SERIAL_NUMBER}")
    print(f"ACS URL:   {ACS_URL}")
    print(f"Interval:  {INFORM_INTERVAL} seconds")
    print(f"")
    print(f"Press Ctrl+C to stop")
    print(f"═" * 46)

    try:
        while True:
            try:
                run_session()
            except Exception as e:
                print(f"  ✗ Session error: {e}")

            print(f"  ⏱  Waiting {INFORM_INTERVAL} seconds...")
            time.sleep(INFORM_INTERVAL)

    except KeyboardInterrupt:
        print(f"\n\n✓ Stopped")

if __name__ == "__main__":
    main()
