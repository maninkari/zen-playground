"""Device and Session Management"""
from typing import Dict, Optional
from datetime import datetime, timedelta
import uuid
from .models import Device, Session, DeviceStatus

SESSION_TIMEOUT_MINUTES = 5


class DeviceManager:
    """Manages registered devices"""

    def __init__(self):
        self.devices: Dict[str, Device] = {}
        self.pending_operations: Dict[str, list] = {}  # device_id -> queued ops

    def queue_operation(self, device_id: str, operation: Dict):
        """Queue an operation to be delivered on the device's next session"""
        self.pending_operations.setdefault(device_id, []).append(operation)

    def pop_pending_operations(self, device_id: str) -> list:
        """Return and clear all queued operations for a device"""
        return self.pending_operations.pop(device_id, [])

    def register_device(self, device: Device) -> Device:
        """Register or update a device"""
        self.devices[device.serial_number] = device
        return device

    def get_device(self, serial_number: str) -> Optional[Device]:
        """Get device by serial number"""
        return self.devices.get(serial_number)

    def update_last_inform(self, serial_number: str, ip_address: str):
        """Update device last contact time"""
        if device := self.devices.get(serial_number):
            device.last_inform = datetime.now()
            device.ip_address = ip_address
            device.status = DeviceStatus.ONLINE

    def update_parameters(self, serial_number: str, params: Dict[str, str]):
        """Update device parameter cache"""
        if device := self.devices.get(serial_number):
            device.parameters.update(params)

    def list_devices(self) -> list[Device]:
        """List all devices"""
        return list(self.devices.values())


class SessionManager:
    """Manages active CWMP sessions"""

    def __init__(self):
        self.sessions: Dict[str, Session] = {}

    def active_sessions(self) -> dict:
        """Return sessions after pruning expired ones"""
        self.cleanup_expired_sessions()
        return self.sessions

    def cleanup_expired_sessions(self):
        """Remove sessions that have been inactive beyond the timeout"""
        cutoff = datetime.now() - timedelta(minutes=SESSION_TIMEOUT_MINUTES)
        expired = [sid for sid, s in self.sessions.items() if s.last_activity < cutoff]
        for sid in expired:
            self.sessions.pop(sid)

    def create_session(self, device_id: str) -> Session:
        """Create a new session for a device"""
        self.cleanup_expired_sessions()
        session_id = str(uuid.uuid4())
        session = Session(
            session_id=session_id,
            device_id=device_id,
            started_at=datetime.now(),
            last_activity=datetime.now()
        )
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID"""
        return self.sessions.get(session_id)

    def get_session_by_device(self, device_id: str) -> Optional[Session]:
        """Get active session for a device"""
        self.cleanup_expired_sessions()
        for session in self.sessions.values():
            if session.device_id == device_id:
                return session
        return None

    def update_activity(self, session_id: str):
        """Update session last activity time"""
        if session := self.sessions.get(session_id):
            session.last_activity = datetime.now()

    def end_session(self, session_id: str):
        """End and remove a session"""
        self.sessions.pop(session_id, None)

    def queue_operation(self, session_id: str, operation: Dict):
        """Add an operation to session queue"""
        if session := self.sessions.get(session_id):
            session.pending_operations.append(operation)

    def get_next_operation(self, session_id: str) -> Optional[Dict]:
        """Get and remove next pending operation"""
        if session := self.sessions.get(session_id):
            if session.pending_operations:
                return session.pending_operations.pop(0)
        return None
