#!/bin/bash
# Test script for ACS server verification

set -e

echo "=== TR-069 ACS Test Suite ==="
echo ""

ACS_URL="http://localhost:7547"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

print_test() {
    echo -e "${YELLOW}Testing:${NC} $1"
}

print_pass() {
    echo -e "${GREEN}✓ PASS${NC} $1"
}

print_fail() {
    echo -e "${RED}✗ FAIL${NC} $1"
}

# Test 1: Check if ACS is running
print_test "ACS server health check"
if curl -s "${ACS_URL}/" > /dev/null 2>&1; then
    print_pass "ACS server is running"
else
    print_fail "ACS server is not running"
    echo "Start the ACS with: cd acs-server && python -m src.main"
    exit 1
fi

# Test 2: Check health endpoint response
print_test "ACS health endpoint"
RESPONSE=$(curl -s "${ACS_URL}/")
if echo "$RESPONSE" | grep -q "running"; then
    print_pass "Health endpoint returns valid JSON"
    echo "  Response: $RESPONSE"
else
    print_fail "Health endpoint did not return expected response"
    exit 1
fi

# Test 3: Check devices endpoint
print_test "Devices endpoint"
DEVICES=$(curl -s "${ACS_URL}/devices")
if echo "$DEVICES" | grep -q "devices"; then
    print_pass "Devices endpoint is accessible"
    echo "  Response: $DEVICES"
else
    print_fail "Devices endpoint failed"
    exit 1
fi

# Test 4: Test SOAP request parsing (simulate an Inform)
print_test "SOAP Inform message"
SOAP_INFORM='<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/" xmlns:cwmp="urn:dslforum-org:cwmp-1-0">
<soap:Body>
<cwmp:Inform>
<DeviceId>
<Manufacturer>TestManufacturer</Manufacturer>
<OUI>123456</OUI>
<ProductClass>TestRouter</ProductClass>
<SerialNumber>TEST001</SerialNumber>
</DeviceId>
<Event>
<EventStruct>
<EventCode>0 BOOTSTRAP</EventCode>
<CommandKey></CommandKey>
</EventStruct>
</Event>
<MaxEnvelopes>1</MaxEnvelopes>
<CurrentTime>2024-01-01T00:00:00Z</CurrentTime>
<RetryCount>0</RetryCount>
<ParameterList></ParameterList>
</cwmp:Inform>
</soap:Body>
</soap:Envelope>'

RESPONSE=$(curl -s -X POST \
    -H "Content-Type: text/xml; charset=utf-8" \
    -H "SOAPAction: " \
    -d "$SOAP_INFORM" \
    "${ACS_URL}/acs")

if echo "$RESPONSE" | grep -q "InformResponse"; then
    print_pass "ACS correctly parsed Inform and returned InformResponse"
else
    print_fail "ACS did not return expected InformResponse"
    echo "  Response: $RESPONSE"
    exit 1
fi

# Test 5: Verify device was registered
print_test "Device registration"
sleep 1
DEVICES=$(curl -s "${ACS_URL}/devices")
if echo "$DEVICES" | grep -q "TEST001"; then
    print_pass "Device TEST001 was registered"
    echo "  Devices: $DEVICES"
else
    print_fail "Device was not registered"
    exit 1
fi

echo ""
echo "=== All Tests Passed ==="
echo ""
echo "ACS is ready to receive connections!"
echo ""
echo "Next steps:"
echo "  Simulator (quick):   python simulate-client.py"
echo "  Docker simulator:    cd openwrt-docker && docker compose up -d"
echo "  Real OpenWrt VM:     cd openwrt-vm && ./setup.sh && ./start.sh && ./configure-cwmp.sh"
echo ""
