"""TR-069 ACS Server - Main Application"""
from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.responses import PlainTextResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import logging
import uuid
import os

from .soap_handler import SOAPHandler
from .device_manager import DeviceManager, SessionManager
from .rpc_methods import RPCMethods

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="TR-069 ACS Server", version="1.0.0")

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Initialize managers
device_manager = DeviceManager()
session_manager = SessionManager()
soap_handler = SOAPHandler()
rpc_methods = RPCMethods(device_manager, session_manager)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "service": "TR-069 ACS",
        "devices": len(device_manager.devices),
        "active_sessions": len(session_manager.active_sessions())
    }


@app.get("/dashboard")
async def dashboard():
    """Serve the web dashboard"""
    dashboard_path = os.path.join(os.path.dirname(__file__), "..", "static", "dashboard.html")
    if os.path.exists(dashboard_path):
        return FileResponse(dashboard_path)
    raise HTTPException(status_code=404, detail="Dashboard not found")


@app.get("/devices")
async def list_devices():
    """List all registered devices"""
    return {"devices": device_manager.list_devices()}


@app.post("/acs")
async def acs_endpoint(request: Request):
    """
    Main TR-069 CWMP endpoint
    This is where CPE devices connect
    """
    # Get raw SOAP body
    body = await request.body()
    client_ip = request.client.host

    logger.info(f"Received request from {client_ip}")
    logger.debug(f"Request body: {body.decode('utf-8')}")

    try:
        # Get or create session using cookies
        session_id = request.cookies.get('session_id')
        session = session_manager.get_session(session_id) if session_id else None
        if not session:
            # Parse device ID from the incoming Inform before creating a session
            # so we can reuse an existing session for this device
            body_text = body.decode('utf-8')
            device_id = soap_handler.extract_device_id(body_text)
            if device_id:
                session = session_manager.get_session_by_device(device_id)
            if not session:
                session = session_manager.create_session(device_id or "unknown")
                logger.info(f"Created new session: {session.session_id}")
            session_id = session.session_id

        session_manager.update_activity(session_id)

        # Parse SOAP request — empty body means CPE is polling for commands
        method_name, params = None, {}
        if body.strip():
            method_name, params = soap_handler.parse_request(body)
            logger.info(f"Method: {method_name}, Params: {params}")

        # Handle the RPC method
        response_params = None
        response_method = None

        if method_name == "Inform":
            response_params = rpc_methods.handle_inform(params, session_id)
            response_method = "InformResponse"

        elif method_name == "TransferComplete":
            response_params = rpc_methods.handle_transfer_complete(params, session_id)
            response_method = "TransferCompleteResponse"

        elif method_name == "GetParameterValuesResponse":
            rpc_methods.handle_get_parameter_values_response(params, session_id)
            next_op = session_manager.get_next_operation(session_id)
            if next_op:
                response_method = next_op['method']
                response_params = next_op['params']

        elif method_name == "SetParameterValuesResponse":
            status = params.get('Status', '0')
            logger.info(f"Device confirmed SetParameterValues: status={status}")
            session = session_manager.get_session(session_id)
            if session:
                session.last_set_status = status
            next_op = session_manager.get_next_operation(session_id)
            if next_op:
                response_method = next_op['method']
                response_params = next_op['params']

        elif method_name == "RebootResponse":
            logger.info(f"Device confirmed reboot")
            next_op = session_manager.get_next_operation(session_id)
            if next_op:
                response_method = next_op['method']
                response_params = next_op['params']

        else:
            logger.warning(f"Unhandled method: {method_name}")

        # Generate response
        if response_method and response_params is not None:
            response_body = soap_handler.create_response(response_method, response_params)
        else:
            # Check if there are pending operations
            next_op = session_manager.get_next_operation(session_id)
            if next_op:
                response_body = soap_handler.create_rpc_request(
                    next_op['method'],
                    next_op['params']
                )
            else:
                # No more operations, send empty response to end session
                response_body = soap_handler.create_empty_response()
                session_manager.end_session(session_id)
                logger.info(f"Session ended: {session_id}")

        logger.debug(f"Response body: {response_body.decode('utf-8')}")

        # Create response with session cookie
        response = Response(
            content=response_body,
            media_type="text/xml; charset=utf-8",
            headers={
                "SOAPAction": "",
            }
        )
        response.set_cookie(key="session_id", value=session_id)

        return response

    except ValueError as e:
        logger.error(f"SOAP parsing error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/provision/{device_id}/get-parameters")
async def get_device_parameters(device_id: str, parameter_names: list[str]):
    """Queue a GetParameterValues operation — delivered on the device's next session"""
    if not device_manager.get_device(device_id):
        raise HTTPException(status_code=404, detail=f"Unknown device {device_id}")

    operation = {
        'method': 'GetParameterValues',
        'params': rpc_methods.create_get_parameter_values(parameter_names)
    }
    # Queue on active session if one exists, otherwise persist on device for next Inform
    session = session_manager.get_session_by_device(device_id)
    if session:
        session_manager.queue_operation(session.session_id, operation)
    else:
        device_manager.queue_operation(device_id, operation)

    return {"status": "queued", "operation": "GetParameterValues"}


@app.post("/provision/{device_id}/reboot")
async def reboot_device(device_id: str):
    """Queue a Reboot operation — delivered on the device's next session"""
    if not device_manager.get_device(device_id):
        raise HTTPException(status_code=404, detail=f"Unknown device {device_id}")

    operation = {
        'method': 'Reboot',
        'params': rpc_methods.create_reboot()
    }
    session = session_manager.get_session_by_device(device_id)
    if session:
        session_manager.queue_operation(session.session_id, operation)
    else:
        device_manager.queue_operation(device_id, operation)

    return {"status": "queued", "operation": "Reboot"}


@app.post("/provision/{device_id}/set-parameters")
async def set_device_parameters(device_id: str, parameters: dict):
    """Set parameters on the device — delivered on its next session"""
    if not device_manager.get_device(device_id):
        raise HTTPException(status_code=404, detail=f"Unknown device {device_id}")

    from .models import ParameterValue
    param_list = [ParameterValue(name=k, value=str(v)) for k, v in parameters.items()]
    operation = {
        'method': 'SetParameterValues',
        'params': rpc_methods.create_set_parameter_values(param_list)
    }
    session = session_manager.get_session_by_device(device_id)
    if session:
        session_manager.queue_operation(session.session_id, operation)
    else:
        device_manager.queue_operation(device_id, operation)

    return {"status": "queued", "operation": "SetParameterValues", "parameters": parameters}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7547)
