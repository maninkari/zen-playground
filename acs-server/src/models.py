"""Data models for ACS"""
from pydantic import BaseModel
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum


class DeviceStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    PENDING = "pending"


class Device(BaseModel):
    """Represents a CPE device"""
    serial_number: str
    manufacturer: str
    oui: str  # Organizationally Unique Identifier
    product_class: str
    hardware_version: Optional[str] = None
    software_version: Optional[str] = None

    # Status
    status: DeviceStatus = DeviceStatus.PENDING
    last_inform: Optional[datetime] = None
    ip_address: Optional[str] = None

    # Parameters cache
    parameters: Dict[str, str] = {}

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Session(BaseModel):
    """Represents an active CWMP session with a CPE"""
    session_id: str
    device_id: str  # Serial number
    started_at: datetime
    last_activity: datetime

    # Pending operations queue
    pending_operations: List[Dict] = []

    # Current state
    authenticated: bool = False
    inform_received: bool = False
    last_set_status: Optional[str] = None


class InformEvent(BaseModel):
    """TR-069 Inform event codes"""
    event_code: str
    command_key: str = ""


class ParameterValue(BaseModel):
    """Parameter name-value pair"""
    name: str
    value: str
    type: str = "xsd:string"
