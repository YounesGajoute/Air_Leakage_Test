"""
Hardware Control API routes
Integrates with hardware modules: GPIOManager, PressureSensor, ValveController, PrinterManager
"""
from typing import Optional, List, Dict, Any, TYPE_CHECKING
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from datetime import datetime

import sys
import os
import logging

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

# Import permission middleware
try:
    from api.middleware.permissions import require_admin, require_maintenance, require_operator
    PERMISSIONS_AVAILABLE = True
except ImportError:
    PERMISSIONS_AVAILABLE = False
    # Fallback if middleware not available
    async def require_admin():
        return {}
    async def require_maintenance():
        return {}
    async def require_operator():
        return {}

# Try to import hardware modules
# Use TYPE_CHECKING to only import for type hints, not at runtime
if TYPE_CHECKING:
    from hardware.gpio_manager import GPIOManager
    from hardware.pressure_sensor import PressureSensor
    from hardware.valve_controller import ValveController
    from hardware.printer import PrinterManager
else:
    # Runtime fallbacks for when hardware is not available
    GPIOManager = Any
    PressureSensor = Any
    ValveController = Any
    PrinterManager = Any

try:
    from hardware.gpio_manager import GPIOManager as _GPIOManager
    from hardware.valve_controller import ValveController as _ValveController
    from hardware.printer import PrinterManager as _PrinterManager
    from config.constants import MOCK_HARDWARE
    
    # Use mock pressure sensor in dev mode, real sensor in production
    if MOCK_HARDWARE:
        from hardware.mock_pressure_sensor import MockPressureSensor as _PressureSensor
        logging.info("DEV MODE: Using MockPressureSensor for testing")
    else:
        from hardware.pressure_sensor import PressureSensor as _PressureSensor
    
    HARDWARE_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Hardware modules not available: {e}")
    HARDWARE_AVAILABLE = False
    # Set to None for runtime checks
    _GPIOManager = None
    _PressureSensor = None
    _ValveController = None
    _PrinterManager = None

router = APIRouter(prefix="/api/hardware", tags=["hardware"])

# Global hardware instances
_gpio_manager_instance = None
_pressure_sensor_instance = None
_valve_controller_instance = None
_printer_manager_instance = None


def get_gpio_manager() -> Optional[Any]:
    """Get GPIOManager instance"""
    global _gpio_manager_instance
    if not HARDWARE_AVAILABLE or _GPIOManager is None:
        return None
    
    if _gpio_manager_instance is None:
        try:
            _gpio_manager_instance = _GPIOManager()
            _gpio_manager_instance.initialize()
        except Exception as e:
            logging.warning(f"Could not initialize GPIOManager: {e}")
            return None
    return _gpio_manager_instance


def get_pressure_sensor() -> Optional[Any]:
    """Get PressureSensor instance"""
    global _pressure_sensor_instance
    if not HARDWARE_AVAILABLE or _PressureSensor is None:
        return None
    
    if _pressure_sensor_instance is None:
        try:
            _pressure_sensor_instance = _PressureSensor()
        except Exception as e:
            logging.warning(f"Could not initialize PressureSensor: {e}")
            return None
    return _pressure_sensor_instance


def get_valve_controller() -> Optional[Any]:
    """Get ValveController instance"""
    global _valve_controller_instance
    if not HARDWARE_AVAILABLE or _ValveController is None:
        return None
    
    if _valve_controller_instance is None:
        try:
            gpio_manager = get_gpio_manager()
            if gpio_manager:
                _valve_controller_instance = _ValveController(gpio_manager)
        except Exception as e:
            logging.warning(f"Could not initialize ValveController: {e}")
            return None
    return _valve_controller_instance


def get_printer_manager() -> Optional[Any]:
    """Get PrinterManager instance"""
    global _printer_manager_instance
    if not HARDWARE_AVAILABLE or _PrinterManager is None:
        return None
    
    if _printer_manager_instance is None:
        try:
            _printer_manager_instance = _PrinterManager()
        except Exception as e:
            logging.warning(f"Could not initialize PrinterManager: {e}")
            return None
    return _printer_manager_instance


# ==================== Pydantic Models ====================

class HardwareStatusResponse(BaseModel):
    status: str
    hardware: Dict[str, Any]


class PressureChannelReading(BaseModel):
    channel: int
    voltage: float
    pressure: float
    filtered_pressure: Optional[float] = None
    timestamp: str


class PressureChannelsResponse(BaseModel):
    status: str
    channels: List[PressureChannelReading]
    timestamp: str


class PressureChannelResponse(BaseModel):
    status: str
    channel: int
    voltage: float
    pressure: float
    filtered_pressure: Optional[float] = None
    timestamp: str


class ChamberPressureResponse(BaseModel):
    status: str
    chamber: int
    pressure: float
    offset: float
    raw_pressure: float
    timestamp: str


class ValveStateResponse(BaseModel):
    status: str
    valves: Dict[str, List[bool]]


class ValveControlRequest(BaseModel):
    state: bool
    confirm: bool = False  # Safety confirmation required
    auto_close_seconds: Optional[int] = None  # Auto-close after N seconds


class ValveControlResponse(BaseModel):
    status: str
    chamber: int
    valve_type: str
    state: bool
    message: str


class GPIOStatusResponse(BaseModel):
    status: str
    initialized: bool
    available: bool
    registered_pins: List[int]


class GPIOReadRequest(BaseModel):
    pin: int


class GPIOReadResponse(BaseModel):
    status: str
    pin: int
    value: bool
    state: str


class GPIOSetRequest(BaseModel):
    pin: int
    value: bool
    confirm: bool = False  # Safety confirmation for GPIO control


class GPIOSetResponse(BaseModel):
    status: str
    pin: int
    value: bool
    message: str


class PrinterStatusResponse(BaseModel):
    status: str
    available: bool
    device_path: Optional[str] = None
    connected: bool


# ==================== Hardware Status Endpoints ====================

@router.get("/status", response_model=HardwareStatusResponse)
async def get_hardware_status():
    """Get comprehensive hardware status"""
    try:
        gpio_manager = get_gpio_manager()
        pressure_sensor = get_pressure_sensor()
        valve_controller = get_valve_controller()
        printer_manager = get_printer_manager()
        
        # Check GPIO availability
        try:
            from hardware.gpio_manager import GPIO_AVAILABLE
        except:
            GPIO_AVAILABLE = False
        
        hardware_status = {
            "gpio": {
                "available": GPIO_AVAILABLE,
                "initialized": gpio_manager.initialized if gpio_manager else False,
                "registered_pins_count": len(gpio_manager.registered_pins) if gpio_manager else 0
            },
            "pressure_sensor": {
                "available": pressure_sensor.initialized if pressure_sensor else False,
                "channels": 4,  # ADS1115 has 4 channels
                "initialized": pressure_sensor.initialized if pressure_sensor else False
            },
            "valves": {
                "available": valve_controller is not None,
                "chambers": 3
            },
            "printer": {
                "available": printer_manager.is_printer_available() if printer_manager else False,
                "device_path": printer_manager.device_path if printer_manager else None
            }
        }
        
        return {
            "status": "success",
            "hardware": hardware_status
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get hardware status: {str(e)}"
        )


# ==================== Pressure Sensor Endpoints ====================

@router.get("/pressure/status", response_model=dict)
async def get_pressure_sensor_status():
    """Get pressure sensor initialization status"""
    try:
        sensor = get_pressure_sensor()
        
        if not sensor:
            return {
                "status": "error",
                "available": False,
                "message": "Pressure sensor not available"
            }
        
        return {
            "status": "success",
            "available": sensor.initialized,
            "initialized": sensor.initialized,
            "channels": 4,
            "address": hex(sensor.address),
            "bus_num": sensor.bus_num
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get pressure sensor status: {str(e)}"
        )


@router.get("/pressure/channels", response_model=PressureChannelsResponse)
async def get_pressure_channels():
    """Get real-time pressure readings from all channels"""
    try:
        sensor = get_pressure_sensor()
        
        if not sensor or not sensor.initialized:
            raise HTTPException(
                status_code=503,
                detail="Pressure sensor not available or not initialized"
            )
        
        readings = sensor.read_all_channels()
        timestamp = datetime.now().isoformat()
        
        channels = []
        for reading in readings:
            channels.append({
                "channel": reading.get('channel', 0),
                "voltage": reading.get('voltage', 0.0),
                "pressure": reading.get('pressure', 0.0),
                "filtered_pressure": reading.get('filtered_pressure'),
                "timestamp": timestamp
            })
        
        return {
            "status": "success",
            "channels": channels,
            "timestamp": timestamp
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read pressure channels: {str(e)}"
        )


@router.get("/pressure/channels/{channel}", response_model=PressureChannelResponse)
async def get_pressure_channel(channel: int):
    """Get pressure reading from specific channel"""
    try:
        if not 0 <= channel <= 3:
            raise HTTPException(
                status_code=400,
                detail="Invalid channel. Must be 0-3"
            )
        
        sensor = get_pressure_sensor()
        
        if not sensor or not sensor.initialized:
            raise HTTPException(
                status_code=503,
                detail="Pressure sensor not available or not initialized"
            )
        
        reading = sensor.read_channel(channel)
        
        if not reading:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to read channel {channel}"
            )
        
        return {
            "status": "success",
            "channel": channel,
            "voltage": reading.get('voltage', 0.0),
            "pressure": reading.get('pressure', 0.0),
            "filtered_pressure": reading.get('filtered_pressure'),
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read pressure channel: {str(e)}"
        )


@router.get("/pressure/chambers/{chamber}", response_model=ChamberPressureResponse)
async def get_chamber_pressure(chamber: int):
    """Get pressure reading for specific chamber (with offset applied)"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        sensor = get_pressure_sensor()
        
        if not sensor or not sensor.initialized:
            raise HTTPException(
                status_code=503,
                detail="Pressure sensor not available or not initialized"
            )
        
        reading = sensor.read_channel(chamber)
        offset = sensor.get_chamber_offset(chamber)
        
        if not reading:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to read chamber {chamber} pressure"
            )
        
        raw_pressure = reading.get('pressure', 0.0)
        pressure_with_offset = raw_pressure + offset
        
        return {
            "status": "success",
            "chamber": chamber,
            "pressure": pressure_with_offset,
            "offset": offset,
            "raw_pressure": raw_pressure,
            "timestamp": datetime.now().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read chamber pressure: {str(e)}"
        )


# ==================== Valve Control Endpoints ====================

@router.get("/valves/status", response_model=ValveStateResponse)
async def get_valve_status():
    """Get current state of all valves"""
    try:
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        states = valve_controller.get_valve_states()
        
        return {
            "status": "success",
            "valves": {
                "inlet": states.get('inlet', [False, False, False]),
                "outlet": states.get('outlet', [False, False, False]),
                "empty": states.get('empty', [False, False, False])
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get valve status: {str(e)}"
        )


@router.get("/valves/chambers/{chamber}", response_model=dict)
async def get_chamber_valve_status(chamber: int):
    """Get valve states for specific chamber"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        states = valve_controller.get_valve_states()
        
        return {
            "status": "success",
            "chamber": chamber,
            "valves": {
                "inlet": states['inlet'][chamber] if chamber < len(states['inlet']) else False,
                "outlet": states['outlet'][chamber] if chamber < len(states['outlet']) else False,
                "empty": states['empty'][chamber] if chamber < len(states['empty']) else False
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get chamber valve status: {str(e)}"
        )


@router.post("/valves/chambers/{chamber}/inlet", response_model=ValveControlResponse)
async def control_inlet_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)
):
    """Control inlet valve for a chamber - ADMIN ONLY with safety confirmation"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        if not request.confirm:
            raise HTTPException(
                status_code=400,
                detail="Safety confirmation required. Set 'confirm' to true."
            )
        
        # Check if test is running (prevent valve control during active test)
        try:
            from api.routes.tests import get_test_manager
            test_manager = get_test_manager()
            if test_manager and test_manager.is_test_running():  # type: ignore[attr-defined]
                raise HTTPException(
                    status_code=409,
                    detail="Cannot control valves during active test. Please stop the test first."
                )
        except HTTPException:
            raise
        except:
            pass  # If test manager not available, allow operation
        
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        success = valve_controller.set_inlet_valve(chamber, request.state)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to control inlet valve for chamber {chamber}"
            )
        
        return {
            "status": "success",
            "chamber": chamber,
            "valve_type": "inlet",
            "state": request.state,
            "message": f"Inlet valve for chamber {chamber} {'opened' if request.state else 'closed'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to control inlet valve: {str(e)}"
        )


@router.post("/valves/chambers/{chamber}/outlet", response_model=ValveControlResponse)
async def control_outlet_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)
):
    """Control outlet valve for a chamber - ADMIN ONLY with safety confirmation"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        if not request.confirm:
            raise HTTPException(
                status_code=400,
                detail="Safety confirmation required. Set 'confirm' to true."
            )
        
        # Check if test is running (prevent valve control during active test)
        try:
            from api.routes.tests import get_test_manager
            test_manager = get_test_manager()
            if test_manager and test_manager.is_test_running():  # type: ignore[attr-defined]
                raise HTTPException(
                    status_code=409,
                    detail="Cannot control valves during active test. Please stop the test first."
                )
        except HTTPException:
            raise
        except:
            pass
        
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        success = valve_controller.set_outlet_valve(chamber, request.state)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to control outlet valve for chamber {chamber}"
            )
        
        return {
            "status": "success",
            "chamber": chamber,
            "valve_type": "outlet",
            "state": request.state,
            "message": f"Outlet valve for chamber {chamber} {'opened' if request.state else 'closed'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to control outlet valve: {str(e)}"
        )


@router.post("/valves/chambers/{chamber}/empty", response_model=ValveControlResponse)
async def control_empty_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)
):
    """Control empty valve for a chamber - ADMIN ONLY with safety confirmation"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        if not request.confirm:
            raise HTTPException(
                status_code=400,
                detail="Safety confirmation required. Set 'confirm' to true."
            )
        
        # Check if test is running (prevent valve control during active test)
        try:
            from api.routes.tests import get_test_manager
            test_manager = get_test_manager()
            if test_manager and test_manager.is_test_running():  # type: ignore[attr-defined]
                raise HTTPException(
                    status_code=409,
                    detail="Cannot control valves during active test. Please stop the test first."
                )
        except HTTPException:
            raise
        except:
            pass
        
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        success = valve_controller.set_empty_valve(chamber, request.state)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to control empty valve for chamber {chamber}"
            )
        
        return {
            "status": "success",
            "chamber": chamber,
            "valve_type": "empty",
            "state": request.state,
            "message": f"Empty valve for chamber {chamber} {'opened' if request.state else 'closed'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to control empty valve: {str(e)}"
        )


@router.post("/valves/chambers/{chamber}/close", response_model=dict)
async def close_chamber_valves(
    chamber: int,
    user: dict = Depends(require_maintenance)
):
    """Close all valves for a chamber - Safe operation (MAINTENANCE or higher)"""
    try:
        if not 0 <= chamber <= 2:
            raise HTTPException(
                status_code=400,
                detail="Invalid chamber. Must be 0-2"
            )
        
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        # Close all valves for this chamber
        inlet_success = valve_controller.set_inlet_valve(chamber, False)
        outlet_success = valve_controller.set_outlet_valve(chamber, False)
        empty_success = valve_controller.set_empty_valve(chamber, False)
        
        if not (inlet_success and outlet_success and empty_success):
            raise HTTPException(
                status_code=500,
                detail=f"Failed to close all valves for chamber {chamber}"
            )
        
        return {
            "status": "success",
            "chamber": chamber,
            "message": f"All valves closed for chamber {chamber}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to close chamber valves: {str(e)}"
        )


@router.post("/valves/all/close", response_model=dict)
async def close_all_valves(
    user: dict = Depends(require_admin)
):
    """Close all valves in all chambers - Emergency operation (ADMIN ONLY)"""
    try:
        valve_controller = get_valve_controller()
        
        if not valve_controller:
            raise HTTPException(
                status_code=503,
                detail="Valve controller not available"
            )
        
        success = valve_controller.all_valves_closed()
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to close all valves"
            )
        
        return {
            "status": "success",
            "message": "All valves closed in all chambers"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to close all valves: {str(e)}"
        )


# ==================== GPIO Control Endpoints ====================

@router.get("/gpio/status", response_model=GPIOStatusResponse)
async def get_gpio_status():
    """Get GPIO manager status"""
    try:
        gpio_manager = get_gpio_manager()
        
        try:
            from hardware.gpio_manager import GPIO_AVAILABLE
        except:
            GPIO_AVAILABLE = False
        
        if not gpio_manager:
            return {
                "status": "error",
                "initialized": False,
                "available": False,
                "registered_pins": []
            }
        
        return {
            "status": "success",
            "initialized": gpio_manager.initialized,
            "available": GPIO_AVAILABLE,
            "registered_pins": list(gpio_manager.registered_pins)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get GPIO status: {str(e)}"
        )


@router.get("/gpio/pins", response_model=dict)
async def get_gpio_pins():
    """Get list of registered GPIO pins"""
    try:
        gpio_manager = get_gpio_manager()
        
        if not gpio_manager:
            raise HTTPException(
                status_code=503,
                detail="GPIO manager not available"
            )
        
        return {
            "status": "success",
            "registered_pins": list(gpio_manager.registered_pins),
            "count": len(gpio_manager.registered_pins)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get GPIO pins: {str(e)}"
        )


@router.post("/gpio/pins/{pin}/read", response_model=GPIOReadResponse)
async def read_gpio_pin(
    pin: int,
    user: dict = Depends(require_admin)
):
    """Read GPIO pin state - ADMIN ONLY"""
    try:
        gpio_manager = get_gpio_manager()
        
        if not gpio_manager or not gpio_manager.initialized:
            raise HTTPException(
                status_code=503,
                detail="GPIO manager not available or not initialized"
            )
        
        value = gpio_manager.read_input(pin)
        
        return {
            "status": "success",
            "pin": pin,
            "value": bool(value),
            "state": "HIGH" if value else "LOW"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read GPIO pin: {str(e)}"
        )


@router.post("/gpio/pins/{pin}/set", response_model=GPIOSetResponse)
async def set_gpio_pin(
    pin: int,
    request: GPIOSetRequest,
    user: dict = Depends(require_admin)
):
    """Set GPIO pin state - ADMIN ONLY with safety confirmation"""
    try:
        if not request.confirm:
            raise HTTPException(
                status_code=400,
                detail="Safety confirmation required. Set 'confirm' to true."
            )
        
        gpio_manager = get_gpio_manager()
        
        if not gpio_manager or not gpio_manager.initialized:
            raise HTTPException(
                status_code=503,
                detail="GPIO manager not available or not initialized"
            )
        
        # Validate pin is not in critical list (safety check)
        critical_pins = [16, 25, 17]  # Start/Stop buttons, emergency
        if pin in critical_pins:
            raise HTTPException(
                status_code=403,
                detail=f"Pin {pin} is a critical safety pin and cannot be controlled via API"
            )
        
        success = gpio_manager.set_output(pin, request.value)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to set GPIO pin {pin}"
            )
        
        return {
            "status": "success",
            "pin": pin,
            "value": request.value,
            "message": f"GPIO pin {pin} set to {'HIGH' if request.value else 'LOW'}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set GPIO pin: {str(e)}"
        )


# ==================== Printer Control Endpoints ====================

@router.get("/printer/status", response_model=PrinterStatusResponse)
async def get_printer_status():
    """Get printer availability status"""
    try:
        printer_manager = get_printer_manager()
        
        if not printer_manager:
            return {
                "status": "error",
                "available": False,
                "device_path": None,
                "connected": False
            }
        
        available = printer_manager.is_printer_available()
        
        return {
            "status": "success",
            "available": available,
            "device_path": printer_manager.device_path if available else None,
            "connected": available
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get printer status: {str(e)}"
        )


@router.get("/printer/device", response_model=dict)
async def get_printer_device():
    """Get printer device path"""
    try:
        printer_manager = get_printer_manager()
        
        if not printer_manager:
            raise HTTPException(
                status_code=503,
                detail="Printer manager not available"
            )
        
        return {
            "status": "success",
            "device_path": printer_manager.device_path,
            "available": printer_manager.is_printer_available()
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get printer device: {str(e)}"
        )


@router.post("/printer/test", response_model=dict)
async def print_test_page(
    user: dict = Depends(require_maintenance)
):
    """Print test page - MAINTENANCE or higher"""
    try:
        printer_manager = get_printer_manager()
        
        if not printer_manager:
            raise HTTPException(
                status_code=503,
                detail="Printer manager not available"
            )
        
        if not printer_manager.is_printer_available():
            raise HTTPException(
                status_code=503,
                detail="Printer not available"
            )
        
        # Simple test page ZPL
        test_zpl = """^XA
^FO50,50^A0N,50,50^FDTest Page^FS
^FO50,150^A0N,30,30^FDPrinter Test^FS
^FO50,200^A0N,20,20^FD{timestamp}^FS
^XZ""".format(timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        
        success = printer_manager._send_zpl(test_zpl)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to print test page"
            )
        
        return {
            "status": "success",
            "message": "Test page sent to printer"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to print test page: {str(e)}"
        )

