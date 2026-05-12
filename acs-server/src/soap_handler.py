"""SOAP/TR-069 Protocol Handler"""
from lxml import etree
from typing import Dict, Optional, Tuple
from datetime import datetime


# TR-069 CWMP Namespaces
NAMESPACES = {
    'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
    'cwmp': 'urn:dslforum-org:cwmp-1-0',
    'xsd': 'http://www.w3.org/2001/XMLSchema',
    'xsi': 'http://www.w3.org/2001/XMLSchema-instance',
}


class SOAPHandler:
    """Handles SOAP envelope parsing and generation for TR-069"""

    def __init__(self):
        self.namespaces = NAMESPACES

    def parse_request(self, soap_body: bytes) -> Tuple[str, Dict]:
        """
        Parse incoming SOAP request from CPE

        Returns:
            Tuple of (method_name, parameters_dict)
        """
        try:
            root = etree.fromstring(soap_body)

            # Extract SOAP Body
            body = root.find('.//soap:Body', self.namespaces)
            if body is None:
                raise ValueError("No SOAP Body found")

            # Get the CWMP method (first child of Body)
            cwmp_method = body[0]
            method_name = etree.QName(cwmp_method).localname

            # Extract parameters
            params = self._extract_parameters(cwmp_method)

            return method_name, params

        except Exception as e:
            raise ValueError(f"Failed to parse SOAP request: {str(e)}")

    def _extract_parameters(self, element) -> Dict:
        """Extract parameters from CWMP method element"""
        params = {}
        for child in element:
            tag_name = etree.QName(child).localname

            # Skip text-only nodes and comments
            if not isinstance(child.tag, str):
                continue

            # Handle arrays (like ParameterList with Item children)
            if len(child) > 0 and any(etree.QName(c).localname.endswith('Struct') or
                                      str(c.tag).endswith('Item') for c in child):
                params[tag_name] = []
                for item in child:
                    if isinstance(item.tag, str):
                        item_data = self._extract_parameters(item)
                        params[tag_name].append(item_data)
            # Handle nested elements (like DeviceId, Event)
            elif len(child) > 0:
                params[tag_name] = self._extract_parameters(child)
            else:
                # Leaf element with text value (strip whitespace)
                text = (child.text or "").strip()
                params[tag_name] = text

        return params

    def create_response(self, method_name: str, params: Dict) -> bytes:
        """
        Create SOAP response envelope

        Args:
            method_name: Name of the CWMP method response (e.g., 'InformResponse')
            params: Dictionary of response parameters
        """
        # Create SOAP Envelope
        envelope = etree.Element(
            f"{{{self.namespaces['soap']}}}Envelope",
            nsmap={
                'soap': self.namespaces['soap'],
                'cwmp': self.namespaces['cwmp'],
                'xsd': self.namespaces['xsd'],
                'xsi': self.namespaces['xsi'],
            }
        )

        # Create SOAP Body
        body = etree.SubElement(envelope, f"{{{self.namespaces['soap']}}}Body")

        # Create CWMP Response element
        response = etree.SubElement(
            body,
            f"{{{self.namespaces['cwmp']}}}{method_name}"
        )

        # Add parameters
        self._add_parameters(response, params)

        return etree.tostring(
            envelope,
            xml_declaration=True,
            encoding='UTF-8',
            pretty_print=True
        )

    def _add_parameters(self, parent, params: Dict):
        """Add parameters to response element"""
        for key, value in params.items():
            if isinstance(value, list):
                # Handle array parameters
                array_elem = etree.SubElement(parent, key)
                for item in value:
                    item_elem = etree.SubElement(array_elem, f"{key}Item")
                    if isinstance(item, dict):
                        self._add_parameters(item_elem, item)
                    else:
                        item_elem.text = str(item)
            elif isinstance(value, dict):
                dict_elem = etree.SubElement(parent, key)
                self._add_parameters(dict_elem, value)
            else:
                elem = etree.SubElement(parent, key)
                elem.text = str(value) if value is not None else ""

    def create_rpc_request(self, method_name: str, params: Dict) -> bytes:
        """
        Create RPC request to send to CPE (for ACS-initiated operations)

        Args:
            method_name: CWMP method name (e.g., 'GetParameterValues')
            params: Method parameters
        """
        return self.create_response(method_name, params)

    def extract_device_id(self, soap_body: str) -> Optional[str]:
        """Extract serial number from an Inform SOAP body, returns None if not found"""
        try:
            root = etree.fromstring(soap_body.encode('utf-8'))
            serial = root.find('.//{urn:dslforum-org:cwmp-1-0}SerialNumber')
            if serial is not None and serial.text:
                return serial.text.strip()
        except Exception:
            pass
        return None

    def create_empty_response(self) -> bytes:
        """Create empty SOAP response (used to end session)"""
        envelope = etree.Element(
            f"{{{self.namespaces['soap']}}}Envelope",
            nsmap={'soap': self.namespaces['soap']}
        )
        body = etree.SubElement(envelope, f"{{{self.namespaces['soap']}}}Body")

        return etree.tostring(
            envelope,
            xml_declaration=True,
            encoding='UTF-8',
            pretty_print=True
        )
