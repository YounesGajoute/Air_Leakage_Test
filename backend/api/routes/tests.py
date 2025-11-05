"""
Test Control API routes
Integrates with core.test_manager.TestManager
"""
from typing import Optional, List, TYPE_CHECKING, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
import os
import logging
import asyncio
from datetime import datetime

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

# Set up logger
logger = logging.getLogger(__name__)

from database.database import UnifiedDatabase, get_unified_database
from api.middleware.permissions import require_operator
from api.routes.auth import get_current_user, get_optional_user
from api.routes.websocket import manager as ws_manager

# Try to import core modules (will use stubs if hardware not available)
if TYPE_CHECKING:
    from core.test_manager import TestManager as TestManagerType, ChamberPhase as ChamberPhaseType
else:
    TestManagerType = Any
    ChamberPhaseType = Any

try:
    from core.test_manager import TestManager, ChamberPhase
    from core.test_mode_manager import get_test_mode_manager
    from core.logger import TestLogger
    TEST_MANAGER_AVAILABLE = True
except ImportError as e:
    logging.warning(f"TestManager not available: {e}")
    TEST_MANAGER_AVAILABLE = False
    TestManager = None
    ChamberPhase = None

router = APIRouter(prefix="/api/tests", tags=["tests"])

# Global test manager instance (initialized on first use)
_test_manager_instance = None

# Global event loop reference for WebSocket broadcasting
# Set by main.py during app startup
_app_event_loop: Optional[asyncio.AbstractEventLoop] = None


def set_app_event_loop(loop: Optional[asyncio.AbstractEventLoop]):
    """Set the application event loop for WebSocket broadcasting"""
    global _app_event_loop
    _app_event_loop = loop


def get_app_event_loop() -> Optional[asyncio.AbstractEventLoop]:
    """Get the application event loop for WebSocket broadcasting"""
    return _app_event_loop


def _get_phase_value(chamber_state) -> str:
    """Helper to safely get phase value from chamber state"""
    if not ChamberPhase:
        return "IDLE"
    
    phase = getattr(chamber_state, 'phase', None)
    if phase and hasattr(phase, 'value'):
        return str(phase.value)
    elif phase is None:
        return str(ChamberPhase.IDLE.value)
    else:
        return "IDLE"


def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()


def get_test_manager() -> Optional[TestManagerType]:
    """Get TestManager instance (returns None if hardware not available)"""
    global _test_manager_instance
    if not TEST_MANAGER_AVAILABLE:
        return None
    
    if TestManager is None:
        return None
    
    if _test_manager_instance is None:
        # Try to initialize TestManager with hardware
        # If hardware not available, this will return None
        try:
            # Import hardware components
            from hardware.valve_controller import ValveController
            from hardware.gpio_manager import GPIOManager
            from hardware.printer import PrinterManager
            from database.database import UnifiedReferenceDB as ReferenceDatabase
            from config.constants import MOCK_HARDWARE
            
            # Use mock pressure sensor in dev mode, real sensor in production
            # If real sensor fails, fall back to mock
            pressure_sensor = None
            use_mock = MOCK_HARDWARE
            
            if MOCK_HARDWARE:
                from hardware.mock_pressure_sensor import MockPressureSensor
                pressure_sensor = MockPressureSensor()  # type: ignore[assignment]
                use_mock = True
            else:
                try:
                    from hardware.pressure_sensor import PressureSensor
                    pressure_sensor = PressureSensor()
                    # Try to initialize to check if hardware is available
                    if hasattr(pressure_sensor, 'ensure_initialized'):
                        if not pressure_sensor.ensure_initialized():
                            raise Exception("Pressure sensor initialization failed")
                    use_mock = False
                except Exception as e:
                    # Fall back to mock if real sensor fails
                    logging.warning(f"Real pressure sensor not available ({e}), falling back to mock sensor")
                    from hardware.mock_pressure_sensor import MockPressureSensor
                    pressure_sensor = MockPressureSensor()  # type: ignore[assignment]
                    use_mock = True
            
            gpio_manager = GPIOManager()
            gpio_manager.initialize()  # Initialize GPIO before use
            valve_controller = ValveController(gpio_manager)
            printer_manager = PrinterManager()
            reference_db = ReferenceDatabase()
            test_logger = TestLogger()
            
            # If using mock sensor, set up references for auto-detection
            if use_mock and hasattr(pressure_sensor, 'set_valve_controller'):
                pressure_sensor.set_valve_controller(valve_controller)  # type: ignore[attr-defined]
            
            # Type guard: TestManager is not None at this point
            if TestManager is not None:
                _test_manager_instance = TestManager(
                    valve_controller=valve_controller,
                    pressure_sensor=pressure_sensor,  # type: ignore[arg-type]
                    printer_manager=printer_manager,
                    reference_db=reference_db,
                    test_logger=test_logger
                )
                
                # Set test manager reference in mock sensor for auto-detection
                if use_mock and hasattr(pressure_sensor, 'set_test_manager'):
                    pressure_sensor.set_test_manager(_test_manager_instance)  # type: ignore[attr-defined]
                
                # Set up WebSocket broadcasting callback for test status updates
                def broadcast_status_callback(test_state: str, message: str):
                    """Callback to broadcast test status changes via WebSocket"""
                    try:
                        # First, try to get the running event loop (works in async context)
                        loop = None
                        try:
                            loop = asyncio.get_running_loop()
                        except RuntimeError:
                            # No running loop in current thread, try to use stored app loop
                            loop = get_app_event_loop()
                            if loop is None:
                                # Last resort: try to get the event loop
                                try:
                                    loop = asyncio.get_event_loop()
                                except RuntimeError:
                                    # No event loop available at all
                                    logging.warning("No event loop available for WebSocket broadcast")
                                    return
                        
                        # If we have a loop, schedule the broadcast
                        if loop is not None:
                            # Use run_coroutine_threadsafe if loop is running (called from different thread)
                            # or create_task if we're in the same thread
                            try:
                                if loop.is_running():
                                    # Prepare broadcast message
                                    broadcast_message = {
                                        "type": "test_status",
                                        "test_state": test_state,
                                        "state": test_state,  # Also include as 'state' for compatibility
                                        "message": message,
                                        "timestamp": datetime.now().isoformat()
                                    }
                                    
                                    # Log before broadcasting
                                    logging.info(f"📢 [TEST STATUS CALLBACK] Broadcasting status change - State: {test_state}, Message: {message}")
                                    
                                    # Loop is running, use run_coroutine_threadsafe for thread safety
                                    asyncio.run_coroutine_threadsafe(
                                        ws_manager.broadcast(broadcast_message, channels=["test_status", "status"]),
                                        loop
                                    )
                                else:
                                    # Loop exists but not running - this shouldn't happen in normal operation
                                    # but we can try to run it directly (though this is not ideal)
                                    logging.debug("Event loop not running, skipping broadcast")
                                    return
                            except Exception as e:
                                logging.error(f"Error scheduling WebSocket broadcast: {e}")
                    except Exception as e:
                        logging.error(f"Error broadcasting test status: {e}")
                
                # Set the callback on TestManager
                if hasattr(_test_manager_instance, 'set_callbacks'):
                    _test_manager_instance.set_callbacks(status_callback=broadcast_status_callback)
            else:
                return None
        except Exception as e:
            logging.warning(f"Could not initialize TestManager: {e}")
            return None
    
    return _test_manager_instance


# ==================== Pydantic Models ====================

class ChamberState(BaseModel):
    chamber: int
    enabled: bool
    pressure_target: float
    pressure_threshold: float
    pressure_tolerance: float
    current_pressure: float
    phase: str
    result: Optional[bool] = None


class TestStatusResponse(BaseModel):
    status: str
    test_running: bool
    test_state: str
    test_mode: Optional[str] = None
    current_reference: Optional[str] = None
    current_pressure: Optional[List[float]] = None
    time_remaining: int = 0
    elapsed_time: int = 0
    chambers: Optional[List[ChamberState]] = None
    statusMessage: Optional[str] = None
    hardware_available: Optional[bool] = None


class StartTestRequest(BaseModel):
    reference_id: Optional[str] = None
    test_mode: Optional[str] = "sequential"  # manual, reference, sequential
    chambers: Optional[List[dict]] = None  # Override chamber configs
    operator_id: Optional[str] = None


class StartTestResponse(BaseModel):
    status: str
    test_started: bool
    message: str
    test_id: Optional[str] = None


class StopTestResponse(BaseModel):
    status: str
    test_stopped: bool
    message: str


class TestHistoryEntry(BaseModel):
    id: str
    timestamp: str
    reference: Optional[str] = None
    test_mode: str
    test_duration: int
    overall_result: bool
    operator_id: Optional[str] = None


class TestHistoryResponse(BaseModel):
    status: str
    tests: List[TestHistoryEntry]
    count: int


# ==================== Test Endpoints ====================

@router.get("/status", response_model=TestStatusResponse)
async def get_test_status(
    db: UnifiedDatabase = Depends(get_database),
    user: Optional[dict] = Depends(get_optional_user)
):
    """Get current test status using TestManager (authentication optional)"""
    try:
        test_manager = get_test_manager()
        
        # Try to use TestManager if available
        if test_manager is not None:
            # Get test mode from TestModeManager
            mode_manager = get_test_mode_manager()
            test_mode = mode_manager.get_mode().value if mode_manager else "sequential"
            
            # Get test running status
            test_running = test_manager.is_test_running() if hasattr(test_manager, 'is_test_running') else False  # type: ignore[attr-defined]
            
            # Get test state
            test_state = getattr(test_manager, 'test_state', 'IDLE')
            
            # Get current reference
            current_reference = getattr(test_manager, 'current_reference', None)
            
            # Get chamber states from TestManager
            chambers_data = []
            if hasattr(test_manager, 'chamber_states'):
                for idx, chamber_state in enumerate(test_manager.chamber_states):
                    if chamber_state:
                        chambers_data.append({
                            "chamber": idx,
                            "enabled": getattr(chamber_state, 'enabled', False),
                            "pressure_target": getattr(chamber_state, 'target_pressure', 0.0),
                            "pressure_threshold": getattr(chamber_state, 'pressure_threshold', 0.0),
                            "pressure_tolerance": getattr(chamber_state, 'pressure_tolerance', 0.0),
                            "current_pressure": getattr(chamber_state, 'current_pressure', 0.0),
                            "phase": _get_phase_value(chamber_state),
                            "result": getattr(chamber_state, 'result', None)
                        })
            
            # Get elapsed time
            elapsed_time = int(getattr(test_manager, 'elapsed_time', 0.0))
            
            # Calculate time remaining (if test duration available)
            time_remaining = 0
            if hasattr(test_manager, 'test_duration') and test_manager.test_duration:
                time_remaining = max(0, int(test_manager.test_duration - elapsed_time))
            
            # Get status message (derived from test_state, not stored separately)
            # Construct status message from test_state
            if test_state and test_state != 'IDLE':
                status_message = f"Test {test_state.lower()}"
            else:
                status_message = 'System Ready'
            
            # Extract current pressures
            current_pressure = [ch.get("current_pressure", 0.0) for ch in chambers_data] if chambers_data else [0.0, 0.0, 0.0]
            
            return {
                "status": "success",
                "test_running": test_running,
                "test_state": test_state,
                "test_mode": test_mode,
                "current_reference": current_reference,
                "current_pressure": current_pressure,
                "time_remaining": time_remaining,
                "elapsed_time": elapsed_time,
                "chambers": chambers_data,
                "statusMessage": status_message,
                "hardware_available": True
            }
        
        # Fallback: Use database if TestManager not available
        test_mode = "sequential"
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT setting_value FROM system_settings WHERE setting_key = ?', ('test_mode',))
            row = cursor.fetchone()
            if row:
                test_mode = row[0]
        
        # Get chamber configurations
        chambers_data = []
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled
                FROM chamber_configurations
                ORDER BY chamber_number
            ''')
            rows = cursor.fetchall()
            
            for row in rows:
                chamber_num, target, threshold, tolerance, enabled = row
                chambers_data.append({
                    "chamber": chamber_num - 1,  # Convert to 0-based
                    "enabled": bool(enabled),
                    "pressure_target": float(target),
                    "pressure_threshold": float(threshold),
                    "pressure_tolerance": float(tolerance),
                    "current_pressure": 0.0,
                    "phase": "IDLE",
                    "result": None
                })
        
        # Default chambers if none configured
        if not chambers_data:
            for i in range(3):
                chambers_data.append({
                    "chamber": i,
                    "enabled": i < 2,
                    "pressure_target": 150.0,
                    "pressure_threshold": 5.0,
                    "pressure_tolerance": 2.0,
                    "current_pressure": 0.0,
                    "phase": "IDLE",
                    "result": None
                })
        
        current_pressure = [ch["current_pressure"] for ch in chambers_data]
        
        return {
            "status": "success",
            "test_running": False,
            "test_state": "IDLE",
            "test_mode": test_mode,
            "current_reference": None,
            "current_pressure": current_pressure,
            "time_remaining": 0,
            "elapsed_time": 0,
            "chambers": chambers_data,
            "statusMessage": "System Ready",
            "hardware_available": False
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get test status: {str(e)}")


@router.post("/start", response_model=StartTestResponse)
async def start_test(
    request: StartTestRequest,
    user: dict = Depends(require_operator),
    db: UnifiedDatabase = Depends(get_database)
):
    """Start a test execution (Operator or higher required)"""
    print("=== API START_TEST ROUTE CALLED ===")
    logger.info("=== API START_TEST ROUTE CALLED ===")
    try:
        test_manager = get_test_manager()
        print(f"Test manager: {test_manager is not None}")
        
        if test_manager is None:
            print("ERROR: Test manager is None!")
            logger.error("Test manager is None")
            return StartTestResponse(
                status="error",
                test_started=False,
                message="Test execution not available - hardware not initialized"
            )
        
        # Check if test is already running
        print("Checking if test is running...")
        logger.info(f"Checking if test is running...")
        is_running = hasattr(test_manager, 'is_test_running') and test_manager.is_test_running()  # type: ignore[attr-defined]
        print(f"is_test_running() returned: {is_running}")
        if is_running:
            print("ERROR: Test is already running!")
            logger.warning("Test is already running - cannot start new test")
            return StartTestResponse(
                status="error",
                test_started=False,
                message="A test is already running. Please stop it first."
            )
        print("No test currently running, proceeding...")
        logger.info("No test currently running, proceeding...")
        
        # Get test mode from TestModeManager
        print("Getting test mode manager...")
        mode_manager = get_test_mode_manager()
        current_mode = mode_manager.get_mode().value if mode_manager else "sequential"
        print(f"Current test mode: {current_mode}, reference_id: {request.reference_id}")
        logger.info(f"Current test mode: {current_mode}, reference_id: {request.reference_id}")
        
        # Set test mode in TestManager
        print("Setting test mode...")
        if hasattr(test_manager, 'set_test_mode'):
            print(f"Calling test_manager.set_test_mode({current_mode}, reference={request.reference_id})...")
            test_manager.set_test_mode(current_mode, reference=request.reference_id)
            print("set_test_mode() completed")
        else:
            print("No set_test_mode method, setting test_mode directly")
            test_manager.test_mode = current_mode
        
        # If reference mode, load reference
        print(f"Checking reference mode: request.reference_id={request.reference_id}, current_mode={current_mode}")
        if request.reference_id and current_mode in ["reference", "sequential"]:
            print(f"Loading reference '{request.reference_id}'...")
            logger.info(f"Loading reference '{request.reference_id}'...")
            has_ref_db = hasattr(test_manager, 'reference_db')
            print(f"hasattr(test_manager, 'reference_db'): {has_ref_db}")
            if has_ref_db:
                print(f"test_manager.reference_db: {test_manager.reference_db}")
                ref_db_exists = test_manager.reference_db is not None
                print(f"test_manager.reference_db is not None: {ref_db_exists}")
            if hasattr(test_manager, 'reference_db') and test_manager.reference_db:
                print(f"Calling load_reference('{request.reference_id}')...")
                try:
                    reference = test_manager.reference_db.load_reference(request.reference_id)  # type: ignore[attr-defined]
                    print(f"load_reference() returned: {reference is not None}")
                except Exception as e:
                    print(f"EXCEPTION in load_reference(): {e}")
                    logger.error(f"Exception loading reference: {e}", exc_info=True)
                    raise
                if not reference:
                    # Error message will already be logged by load_reference with available references
                    logger.error(f"Reference '{request.reference_id}' not found")
                    return StartTestResponse(
                        status="error",
                        test_started=False,
                        message=f"Reference '{request.reference_id}' not found. Check logs for available references."
                    )
                test_manager.current_reference = request.reference_id
                print(f"Reference '{request.reference_id}' loaded successfully")
                logger.info(f"Reference '{request.reference_id}' loaded successfully")
            else:
                print("WARNING: reference_db not available, skipping reference loading")
        else:
            print(f"Skipping reference loading: reference_id={request.reference_id}, current_mode={current_mode}")
        
        # Start test using TestManager
        print("=== ABOUT TO CALL test_manager.start_test() ===")
        logger.info("Calling test_manager.start_test()...")
        try:
            success = test_manager.start_test()
            logger.info(f"test_manager.start_test() returned: {success}")
            
            if success:
                logger.info("Test started successfully!")
                return StartTestResponse(
                    status="success",
                    test_started=True,
                    message=f"Test started in {current_mode} mode",
                    test_id=request.reference_id or "manual"
                )
            else:
                logger.warning("test_manager.start_test() returned False - test failed to start")
                return StartTestResponse(
                    status="error",
                    test_started=False,
                    message="Failed to start test - check system status"
                )
        except Exception as e:
            logger.error(f"Exception in test_manager.start_test(): {e}", exc_info=True)
            return StartTestResponse(
                status="error",
                test_started=False,
                message=f"Failed to start test: {str(e)}"
            )
            
    except Exception as e:
        return StartTestResponse(
            status="error",
            test_started=False,
            message=f"Error starting test: {str(e)}"
        )


@router.post("/stop", response_model=StopTestResponse)
async def stop_test(
    user: dict = Depends(require_operator)
):
    """Stop running test (Operator or higher required)"""
    try:
        test_manager = get_test_manager()
        
        if test_manager is None:
            return StopTestResponse(
                status="error",
                test_stopped=False,
                message="Test execution not available"
            )
        
        if hasattr(test_manager, 'is_test_running') and not test_manager.is_test_running():  # type: ignore[attr-defined]
            return StopTestResponse(
                status="error",
                test_stopped=False,
                message="No test is currently running"
            )
        
        # Stop test
        test_manager.stop_test()
        
        return StopTestResponse(
            status="success",
            test_stopped=True,
            message="Test stopped successfully"
        )
    except Exception as e:
        return StopTestResponse(
            status="error",
            test_stopped=False,
            message=f"Error stopping test: {str(e)}"
        )


@router.get("/history", response_model=TestHistoryResponse)
async def get_test_history(
    limit: int = 100,
    offset: int = 0,
    db: UnifiedDatabase = Depends(get_database)
):
    """Get test history"""
    try:
        from core.logger import TestLogger
        
        test_logger = TestLogger()
        all_results = test_logger.get_recent_tests(limit + offset)
        
        # Apply offset
        results = all_results[offset:offset + limit]
        
        history = []
        for result in results:
            history.append({
                "id": str(result.get('id', '')),
                "timestamp": result.get('timestamp', ''),
                "reference": result.get('reference', 'N/A'),
                "test_mode": result.get('test_mode', 'manual'),
                "test_duration": result.get('test_duration', 0),
                "overall_result": result.get('overall_result', False),
                "operator_id": result.get('operator_id', 'N/A')
            })
        
        return TestHistoryResponse(
            status="success",
            tests=history,
            count=len(history)
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test history: {str(e)}"
        )

