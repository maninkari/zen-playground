"""TR-069 RPC Method Handlers"""
from typing import Dict, List, Optional
from .models import Device, InformEvent, ParameterValue
from .device_manager import DeviceManager, SessionManager
import logging

logger = logging.getLogger(__name__)


class RPCMethods:
    """Handles TR-069 RPC methods from CPE"""

    def __init__(self, device_manager: DeviceManager, session_manager: SessionManager):
        self.device_manager = device_manager
        self.session_manager = session_manager

    def handle_inform(self, params: Dict, session_id: str) -> Dict:
        """
        Handle Inform message from CPE
        This is the first message in a CWMP session

        Returns InformResponse parameters
        """
        logger.info(f"Received Inform: {params}")

        # Extract device info
        device_id = params.get('DeviceId', {})
        if not isinstance(device_id, dict):
            # Handle malformed DeviceId
            device_id = {}
        serial_number = device_id.get('SerialNumber', 'unknown')
        manufacturer = device_id.get('Manufacturer', 'unknown')
        oui = device_id.get('OUI', 'unknown')
        product_class = device_id.get('ProductClass', 'unknown')

        # Get or create device
        device = self.device_manager.get_device(serial_number)
        if not device:
            device = Device(
                serial_number=serial_number,
                manufacturer=manufacturer,
                oui=oui,
                product_class=product_class
            )
            self.device_manager.register_device(device)
            logger.info(f"Registered new device: {serial_number}")

        # Update device info
        # Get IP from somewhere (would come from HTTP headers in real impl)
        self.device_manager.update_last_inform(serial_number, "0.0.0.0")

        # Update session and load any queued device operations
        session = self.session_manager.get_session(session_id)
        if session:
            session.inform_received = True
            session.device_id = serial_number
            pending = self.device_manager.pop_pending_operations(serial_number)
            session.pending_operations.extend(pending)

        # Parse parameter list if present
        if 'ParameterList' in params:
            param_dict = {}
            for param in params['ParameterList']:
                param_dict[param.get('Name', '')] = param.get('Value', '')
            self.device_manager.update_parameters(serial_number, param_dict)

        # InformResponse just contains MaxEnvelopes
        return {
            'MaxEnvelopes': '1'
        }

    def handle_transfer_complete(self, params: Dict, session_id: str) -> Dict:
        """Handle TransferComplete notification"""
        logger.info(f"Transfer complete: {params}")
        # TransferCompleteResponse is empty
        return {}

    def handle_get_parameter_values_response(self, params: Dict, session_id: str) -> Dict:
        """Handle response to our GetParameterValues request"""
        logger.info(f"Got parameter values: {params}")

        session = self.session_manager.get_session(session_id)
        if session and 'ParameterList' in params:
            param_dict = {}
            for param in params['ParameterList']:
                param_dict[param.get('Name', '')] = param.get('Value', '')
            self.device_manager.update_parameters(session.device_id, param_dict)

        return {}

    def create_get_parameter_values(self, parameter_names: List[str]) -> Dict:
        """
        Create GetParameterValues RPC request (ACS -> CPE)

        Args:
            parameter_names: List of parameter paths to retrieve
        """
        return {
            'ParameterNames': [{'string': name} for name in parameter_names]
        }

    def create_set_parameter_values(self, parameters: List[ParameterValue]) -> Dict:
        """
        Create SetParameterValues RPC request (ACS -> CPE)

        Args:
            parameters: List of parameter name-value pairs
        """
        param_list = []
        for param in parameters:
            param_list.append({
                'Name': param.name,
                'Value': {
                    'type': param.type,
                    'value': param.value
                }
            })

        return {
            'ParameterList': param_list,
            'ParameterKey': ''
        }

    def create_reboot(self, command_key: str = "") -> Dict:
        """
        Create Reboot RPC request (ACS -> CPE)

        Args:
            command_key: Optional command key for tracking
        """
        return {
            'CommandKey': command_key
        }

