# Deep Analysis: Hardware Modules and API Routes Integration

## Executive Summary

This document provides a comprehensive analysis of the `hardware` module architecture and its integration with API routes and core modules. The analysis covers hardware module structure, dependencies, API integration patterns, and recommendations for improvement.

---

## 1. Hardware Module Architecture

### 1.1 Module Overview

The `hardware` directory contains 10 key modules that form the hardware abstraction layer:

| Module | Size | Purpose | Hardware Interface |
|--------|------|---------|-------------------|
| `gpio_manager.py` | 1070 lines | GPIO pin control (RPi CM5) | RPi.GPIO / lgpio |
| `pressure_sensor.py` | 990 lines | Pressure sensor via ADS1115 ADC | I2C (ADS1115) |
| `valve_controller.py` | 485 lines | Pneumatic valve control | GPIO pins |
| `physical_controls.py` | 519 lines | Physical buttons & LEDs | GPIO pins |
| `printer.py` | 455 lines | USB label printer (Zebra) | USB device file |
| `mock_gpio_manager.py` | 229 lines | Mock GPIO for testing | None (simulation) |
| `mock_pressure_sensor.py` | 267 lines | Mock pressure sensor | None (simulation) |
| `mock_test_simulator.py` | 165 lines | Test simulator | None (simulation) |
| `__init__.py` | 55 lines | Module exports | N/A |

**Total Hardware Code:** ~4,235 lines (excluding mocks)

### 1.2 Hardware Module Dependencies

```
┌─────────────────────────────────────────────────────────────┐
│                Hardware Module Dependencies                 │
└─────────────────────────────────────────────────────────────┘

gpio_manager.py
├── RPi.GPIO or lgpio (GPIO library)
└── config.constants.GPIO_PINS

pressure_sensor.py
├── Adafruit_ADS1x15 (ADC library)
└── config.constants.ADC_ADDRESS, ADC_BUS_NUM, ADC_CONVERSION

valve_controller.py
├── hardware.gpio_manager.GPIOManager
└── config.constants.GPIO_PINS

physical_controls.py
├── hardware.gpio_manager.GPIOManager
├── RPi.GPIO (for constants)
└── config.constants.GPIO_PINS

printer.py
└── /dev/usb/lp0 (USB device file)
```

### 1.3 Hardware Integration Chain

```
Core Modules → Hardware Modules → Physical Hardware
     │               │                    │
     │               │                    │
TestManager → ValveController → GPIO Pins → Valves
TestManager → PressureSensor → I2C/ADC → Pressure Sensors
TestManager → PrinterManager → USB → Printer
CalibrationManager → PressureSensor → I2C/ADC → Pressure Sensors
PhysicalControls → GPIOManager → GPIO Pins → Buttons/LEDs
```

---

## 2. API Routes Structure for Hardware

### 2.1 Current Hardware API Routes

| Route File | Endpoints | Hardware Integration | Status |
|------------|-----------|----------------------|--------|
| `io_control.py` | 1 endpoint | **❌ STUB ONLY** | Returns static data |

**Total Hardware API Endpoints:** 1 (stub only)

### 2.2 Current Integration Pattern

**Current Architecture (No Real Hardware Access):**
```
API Route → Static Response (no hardware access)
```

**Recommended Architecture (Hardware Abstraction):**
```
API Route → Hardware Manager → Physical Hardware
```

---

## 3. Detailed Analysis by Hardware Module

### 3.1 GPIO Manager (`gpio_manager.py`)

#### Module Capabilities
- ✅ Thread-safe GPIO pin control (RPi.GPIO or lgpio)
- ✅ Pin setup (input/output with pull-up/down)
- ✅ Read/write pin states
- ✅ Event callbacks for pin changes
- ✅ Background monitoring thread
- ✅ Update queue system for UI callbacks
- ✅ Lazy component initialization
- ✅ Graceful fallback if GPIO not available

#### Key Methods:
```python
class GPIOManager:
    def initialize() -> bool
    def setup_pin(pin: int, mode: int, initial: int = None, pull_up_down: int = None) -> bool
    def set_output(pin: int, state: int) -> bool
    def read_input(pin: int) -> bool
    def register_event_callback(pin: int, callback: Callable, edge: int) -> bool
    def cleanup() -> None
```

#### Current API Integration:
- **❌ NO API ROUTES** - GPIO manager not exposed via API
- Only used internally by `ValveController` and `PhysicalControls`

#### Recommended API Routes:
```python
GET  /api/hardware/gpio/status           # Get GPIO initialization status
GET  /api/hardware/gpio/pins             # Get registered pins
POST /api/hardware/gpio/pins/{pin}/setup # Setup pin configuration
POST /api/hardware/gpio/pins/{pin}/set   # Set output pin state
GET  /api/hardware/gpio/pins/{pin}/read  # Read input pin state
GET  /api/hardware/gpio/pins/{pin}/state # Get current pin state
```

#### Impact:
- **Medium Priority:** GPIO control useful for debugging and maintenance
- **Benefits:** Hardware diagnostics, manual control, testing
- **Risk:** Direct GPIO access could bypass safety checks

---

### 3.2 Pressure Sensor (`pressure_sensor.py`)

#### Module Capabilities
- ✅ Multi-channel ADC interface (4 channels)
- ✅ Kalman filtering for noise reduction
- ✅ Chamber-specific offset calibration
- ✅ Voltage to pressure conversion
- ✅ Real-time reading capability
- ✅ Automatic retry and error recovery
- ✅ Channel-specific filter parameters

#### Key Methods:
```python
class PressureSensor:
    def __init__(address: int = 0x48, bus_num: int = 1)
    def read_channel(chamber_index: int) -> Dict[str, float]
    def read_all_channels() -> List[Dict[str, float]]
    def set_chamber_offset(chamber_index: int, offset: float) -> bool
    def get_chamber_offset(chamber_index: int) -> float
    def calibrate_channel(chamber_index: int, known_pressure: float) -> bool
    def get_filter_parameters(channel: int) -> Dict[str, float]
```

#### Current API Integration:
- **Partial:** Used indirectly via `CalibrationManager` in calibration routes
- **❌ NO DIRECT API** - No endpoints for real-time pressure readings
- Used internally by `TestManager` for test execution

#### Recommended API Routes:
```python
GET  /api/hardware/pressure/status              # Get sensor initialization status
GET  /api/hardware/pressure/channels            # Get all channel readings
GET  /api/hardware/pressure/channels/{channel}   # Get specific channel reading
GET  /api/hardware/pressure/chambers/{chamber}   # Get chamber pressure (with offset)
POST /api/hardware/pressure/chambers/{chamber}/calibrate  # Calibrate channel
GET  /api/hardware/pressure/filters              # Get Kalman filter parameters
POST /api/hardware/pressure/filters              # Update filter parameters
```

#### Impact:
- **High Priority:** Real-time pressure monitoring is critical
- **Benefits:** Live pressure display, diagnostics, calibration
- **Risk:** High-frequency requests could impact performance

---

### 3.3 Valve Controller (`valve_controller.py`)

#### Module Capabilities
- ✅ Inlet/outlet/empty valve control for 3 chambers
- ✅ Safety checks (prevents inlet+outlet open simultaneously)
- ✅ Rate limiting (50ms minimum between operations)
- ✅ Automatic safety closure on error
- ✅ Valve state tracking
- ✅ Thread-safe operations

#### Key Methods:
```python
class ValveController:
    def __init__(gpio_manager: GPIOManager)
    def set_inlet_valve(chamber_index: int, state: bool) -> bool
    def set_outlet_valve(chamber_index: int, state: bool) -> bool
    def set_empty_valve(chamber_index: int, state: bool) -> bool
    def all_valves_closed() -> bool
    def get_valve_states() -> Dict[str, List[bool]]
    def set_chamber_valves(chamber_index: int, inlet_state: bool, outlet_state: bool) -> bool
    def empty_chamber(chamber_index: int) -> bool
```

#### Current API Integration:
- **❌ NO API ROUTES** - Valve control only through `TestManager`
- Used internally by `TestManager` during test execution

#### Recommended API Routes:
```python
GET  /api/hardware/valves/status                 # Get all valve states
GET  /api/hardware/valves/chambers/{chamber}     # Get chamber valve states
POST /api/hardware/valves/chambers/{chamber}/inlet    # Control inlet valve
POST /api/hardware/valves/chambers/{chamber}/outlet   # Control outlet valve
POST /api/hardware/valves/chambers/{chamber}/empty    # Control empty valve
POST /api/hardware/valves/chambers/{chamber}/close    # Close all valves
POST /api/hardware/valves/all/close             # Close all valves (emergency)
```

#### Impact:
- **Critical Priority:** Direct valve control is dangerous
- **Benefits:** Manual control, diagnostics, emergency operations
- **Risk:** ⚠️ **SAFETY RISK** - Direct valve control can cause equipment damage
- **Recommendation:** Require admin authentication and safety confirmations

---

### 3.4 Physical Controls (`physical_controls.py`)

#### Module Capabilities
- ✅ Physical button monitoring (start/stop)
- ✅ Status LED control (green/red/yellow)
- ✅ Button callback registration
- ✅ LED state synchronization
- ✅ Background monitoring thread
- ✅ Button enable/disable control

#### Key Methods:
```python
class PhysicalControls:
    def __init__(gpio_manager: GPIOManager)
    def setup() -> bool
    def register_start_callback(callback: Callable) -> bool
    def register_stop_callback(callback: Callable) -> bool
    def set_start_button_enabled(enabled: bool) -> bool
    def set_stop_button_enabled(enabled: bool) -> bool
    def set_status_led(mode: str) -> bool
    def sync_led_states() -> bool
```

#### Current API Integration:
- **❌ NO API ROUTES** - Physical controls not exposed via API
- Used only in desktop UI application (not in API)

#### Recommended API Routes:
```python
GET  /api/hardware/physical/status              # Get button/LED status
GET  /api/hardware/physical/buttons              # Get button states
POST /api/hardware/physical/buttons/start/enable # Enable/disable start button
POST /api/hardware/physical/buttons/stop/enable  # Enable/disable stop button
POST /api/hardware/physical/leds/status         # Set status LED mode
GET  /api/hardware/physical/leds                # Get LED states
```

#### Impact:
- **Low Priority:** Physical controls mainly for desktop UI
- **Benefits:** Remote button/LED control, status monitoring
- **Note:** May not be needed for web-based kiosk UI

---

### 3.5 Printer Manager (`printer.py`)

#### Module Capabilities
- ✅ USB printer detection (hot-plug support)
- ✅ ZPL command sending
- ✅ Test result label printing
- ✅ Calibration report printing
- ✅ Background printer monitoring
- ✅ Automatic device path detection

#### Key Methods:
```python
class PrinterManager:
    def __init__()
    def connect() -> bool
    def is_printer_available() -> bool
    def print_test_results(test_data: List[Dict]) -> bool
    def print_calibration_report(calibration_data: Dict) -> bool
```

#### Current API Integration:
- **❌ NO API ROUTES** - Printer only used internally by `TestManager`
- Printing happens automatically after test completion

#### Recommended API Routes:
```python
GET  /api/hardware/printer/status               # Get printer availability
GET  /api/hardware/printer/device               # Get printer device path
POST /api/hardware/printer/test                 # Print test page
POST /api/hardware/printer/test-results         # Print test results (manual trigger)
POST /api/hardware/printer/calibration-report   # Print calibration report
```

#### Impact:
- **Medium Priority:** Manual printing control useful
- **Benefits:** Re-print labels, calibration reports, diagnostics
- **Risk:** Low - printing is safe operation

---

## 4. Integration Gaps Analysis

### 4.1 Critical Gaps (Must Address)

| Gap | Module | Impact | Priority |
|-----|--------|--------|----------|
| No real-time pressure API | `pressure_sensor.py` | Cannot monitor pressure via API | **HIGH** |
| No valve control API | `valve_controller.py` | Cannot control valves manually | **MEDIUM** (safety risk) |
| No GPIO diagnostics API | `gpio_manager.py` | Cannot debug hardware issues | **MEDIUM** |
| No printer control API | `printer.py` | Cannot reprint labels | **LOW** |
| No physical controls API | `physical_controls.py` | Not needed for web UI | **LOW** |

### 4.2 Current Hardware Usage Pattern

**Hardware → Core Modules:**
```
ValveController → TestManager (test execution)
PressureSensor → TestManager (pressure monitoring)
PressureSensor → CalibrationManager (calibration)
PrinterManager → TestManager (result printing)
GPIOManager → ValveController (valve control)
GPIOManager → PhysicalControls (buttons/LEDs)
```

**API → Hardware:**
```
❌ NO DIRECT ACCESS
API → TestManager → Hardware (indirect, only during tests)
API → CalibrationManager → PressureSensor (calibration only)
```

### 4.3 Architecture Issues

1. **No Hardware Diagnostics:** Cannot check hardware status via API
2. **No Manual Control:** Cannot manually control valves or read pressure
3. **No Real-time Monitoring:** Cannot get live pressure readings
4. **No Safety Overrides:** Cannot perform emergency valve closure
5. **Limited Calibration Access:** Only via CalibrationManager, not direct sensor access

---

## 5. Recommended Hardware API Routes

### 5.1 Phase 1: Critical Monitoring (High Priority)

#### 1. Pressure Monitoring Routes
```python
# GET /api/hardware/pressure/status
# GET /api/hardware/pressure/channels
# GET /api/hardware/pressure/chambers/{chamber}
```

**Rationale:** Real-time pressure monitoring is essential for:
- Live pressure display in UI
- Diagnostics and troubleshooting
- Calibration verification
- Test progress monitoring

#### 2. Hardware Status Routes
```python
# GET /api/hardware/status (comprehensive)
# GET /api/hardware/gpio/status
# GET /api/hardware/pressure/status
# GET /api/hardware/printer/status
```

**Rationale:** System health monitoring

### 5.2 Phase 2: Manual Control (Medium Priority, with Safety)

#### 3. Valve Control Routes (Admin Only)
```python
# GET /api/hardware/valves/status
# POST /api/hardware/valves/chambers/{chamber}/close (safe)
# POST /api/hardware/valves/all/close (emergency)
```

**Rationale:** 
- Emergency valve closure
- Manual testing and diagnostics
- **Requires admin authentication and safety confirmations**

#### 4. GPIO Diagnostics Routes (Admin Only)
```python
# GET /api/hardware/gpio/pins
# GET /api/hardware/gpio/pins/{pin}/read
# POST /api/hardware/gpio/pins/{pin}/set (with safety checks)
```

**Rationale:** Hardware debugging and maintenance

### 5.3 Phase 3: Advanced Features (Low Priority)

#### 5. Printer Control Routes
```python
# GET /api/hardware/printer/status
# POST /api/hardware/printer/test-results
# POST /api/hardware/printer/calibration-report
```

#### 6. Physical Controls Routes (Optional)
```python
# GET /api/hardware/physical/status
# POST /api/hardware/physical/leds/status
```

---

## 6. Safety Considerations

### 6.1 Critical Safety Features

1. **Valve Control Safety:**
   - ✅ Prevent inlet+outlet open simultaneously (already in ValveController)
   - ✅ Rate limiting (already in ValveController)
   - ⚠️ **REQUIRED:** Admin authentication for direct valve control
   - ⚠️ **REQUIRED:** Safety confirmation dialog for valve operations
   - ⚠️ **REQUIRED:** Automatic closure after timeout

2. **GPIO Control Safety:**
   - ⚠️ **REQUIRED:** Admin authentication for GPIO control
   - ⚠️ **REQUIRED:** Pin validation (prevent critical pins)
   - ⚠️ **REQUIRED:** Log all GPIO operations

3. **Pressure Sensor Safety:**
   - ✅ Read-only operations (safe)
   - ✅ Calibration requires admin (already in CalibrationManager)

4. **Printer Safety:**
   - ✅ Print operations are safe
   - ⚠️ **RECOMMENDED:** Rate limiting to prevent print spam

### 6.2 Safety Recommendations

```python
# Example: Safe valve control endpoint
@router.post("/valves/chambers/{chamber}/inlet")
async def control_inlet_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)
):
    """Control inlet valve - ADMIN ONLY with safety confirmation"""
    
    # Validate request
    if not request.confirm:
        raise HTTPException(400, "Safety confirmation required")
    
    # Check if test is running
    test_manager = get_test_manager()
    if test_manager and test_manager.is_test_running():
        raise HTTPException(409, "Cannot control valves during active test")
    
    # Execute with safety timeout
    valve_controller = get_valve_controller()
    success = valve_controller.set_inlet_valve(chamber, request.state)
    
    # Auto-close after timeout if opened
    if request.state and request.auto_close_seconds:
        schedule_auto_close(chamber, 'inlet', request.auto_close_seconds)
    
    return {"status": "success", "chamber": chamber, "valve": "inlet", "state": request.state}
```

---

## 7. Hardware Module Capabilities Matrix

| Feature | GPIOManager | PressureSensor | ValveController | PhysicalControls | PrinterManager |
|---------|-------------|---------------|-----------------|------------------|----------------|
| **Real-time Monitoring** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **State Query** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Manual Control** | ✅ | ❌ (read-only) | ✅ | ✅ | ✅ |
| **Safety Checks** | ⚠️ | ✅ | ✅ | ✅ | ✅ |
| **Thread Safety** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Error Recovery** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **API Exposed** | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## 8. Code Examples

### 8.1 Recommended: Pressure Monitoring API

```python
# hardware_api.py
from hardware.pressure_sensor import PressureSensor

_pressure_sensor_instance = None

def get_pressure_sensor() -> Optional[PressureSensor]:
    global _pressure_sensor_instance
    if _pressure_sensor_instance is None:
        _pressure_sensor_instance = PressureSensor()
    return _pressure_sensor_instance

@router.get("/pressure/channels")
async def get_pressure_channels():
    """Get real-time pressure readings from all channels"""
    sensor = get_pressure_sensor()
    if not sensor:
        raise HTTPException(503, "Pressure sensor not available")
    
    readings = sensor.read_all_channels()
    return {
        "status": "success",
        "timestamp": datetime.now().isoformat(),
        "channels": readings
    }
```

### 8.2 Recommended: Valve Status API

```python
@router.get("/valves/status")
async def get_valve_status():
    """Get current state of all valves"""
    valve_controller = get_valve_controller()
    if not valve_controller:
        raise HTTPException(503, "Valve controller not available")
    
    states = valve_controller.get_valve_states()
    return {
        "status": "success",
        "valves": {
            "inlet": states['inlet'],
            "outlet": states['outlet'],
            "empty": states['empty']
        }
    }
```

### 8.3 Recommended: Hardware Status API

```python
@router.get("/status")
async def get_hardware_status():
    """Get comprehensive hardware status"""
    status = {
        "gpio": {
            "available": GPIO_AVAILABLE,
            "initialized": gpio_manager.initialized if gpio_manager else False
        },
        "pressure_sensor": {
            "available": pressure_sensor.initialized if pressure_sensor else False,
            "channels": len(pressure_sensor.read_all_channels()) if pressure_sensor else 0
        },
        "valves": {
            "available": valve_controller is not None,
            "states": valve_controller.get_valve_states() if valve_controller else None
        },
        "printer": {
            "available": printer_manager.is_printer_available() if printer_manager else False,
            "device_path": printer_manager.device_path if printer_manager else None
        }
    }
    return {"status": "success", "hardware": status}
```

---

## 9. Integration with Core Modules

### 9.1 TestManager Hardware Usage

**TestManager uses:**
- `ValveController` - Control valves during test phases
- `PressureSensor` - Read pressure during test
- `PrinterManager` - Print results after test

**API Integration:**
- Test execution routes use TestManager
- Hardware access is indirect through TestManager
- No direct hardware control via API

### 9.2 CalibrationManager Hardware Usage

**CalibrationManager uses:**
- `PressureSensor` - Apply calibration offsets

**API Integration:**
- ✅ Calibration routes use CalibrationManager
- ✅ Offsets applied to hardware via CalibrationManager

### 9.3 Missing Direct Hardware Access

**No API routes for:**
- Direct pressure readings (not during test)
- Direct valve control (manual/emergency)
- GPIO diagnostics
- Printer control
- Hardware status monitoring

---

## 10. Recommended Implementation Strategy

### 10.1 Phase 1: Monitoring (Immediate)

**Priority:** High - Essential for UI functionality

1. **Pressure Monitoring API**
   - Real-time pressure readings
   - Channel-specific readings
   - Chamber-specific readings (with offset)

2. **Hardware Status API**
   - Overall hardware health
   - Component availability
   - Initialization status

### 10.2 Phase 2: Manual Control (Short-term)

**Priority:** Medium - Useful for diagnostics and maintenance

1. **Valve Control API** (Admin Only)
   - Safe valve operations
   - Emergency closure
   - Status monitoring

2. **GPIO Diagnostics API** (Admin Only)
   - Pin state reading
   - Limited pin control (with safety)

### 10.3 Phase 3: Advanced Features (Long-term)

**Priority:** Low - Nice to have

1. **Printer Control API**
   - Manual printing
   - Status monitoring

2. **Physical Controls API** (Optional)
   - LED control
   - Button status

---

## 11. Security Considerations

### 11.1 Access Control

**Read-Only Operations (Safe):**
- Pressure readings
- Valve status
- Hardware status
- Printer status

**Control Operations (Require Admin):**
- Valve control
- GPIO control
- Printer control
- Calibration

### 11.2 Safety Features

1. **Valve Control:**
   - Admin authentication required
   - Safety confirmation required
   - Test running check (prevent during active test)
   - Auto-close timeout

2. **GPIO Control:**
   - Admin authentication required
   - Pin validation (blacklist critical pins)
   - Operation logging

3. **Pressure Calibration:**
   - Already requires admin (via CalibrationManager)

---

## 12. Performance Considerations

### 12.1 Real-time Monitoring

**Pressure Readings:**
- High-frequency requests (every 100-500ms)
- Consider WebSocket for real-time updates
- Cache readings with short TTL
- Rate limiting for HTTP endpoints

**Valve Status:**
- Lower frequency (every 1-2 seconds)
- Cache state with short TTL

### 12.2 Rate Limiting

- **Pressure readings:** 10 requests/second max
- **Valve control:** 1 request/second max
- **GPIO control:** 5 requests/second max
- **Hardware status:** 1 request/second max

---

## 13. Error Handling

### 13.1 Hardware Unavailable

**Graceful Degradation:**
- Return 503 (Service Unavailable) if hardware not initialized
- Include error details in response
- Provide fallback/mock data if appropriate

### 13.2 Hardware Errors

**Error Response Format:**
```json
{
  "status": "error",
  "error_type": "hardware_error",
  "error_message": "ADC initialization failed",
  "component": "pressure_sensor",
  "recoverable": true,
  "suggested_action": "Check I2C connection"
}
```

---

## 14. Testing Recommendations

### 14.1 Mock Hardware Support

**Current State:**
- ✅ Mock implementations available
- ✅ Used in test mode

**Recommendation:**
- Use mocks for API route testing
- Test with real hardware in integration tests
- Test error handling with hardware unavailable

### 14.2 Test Coverage Needed

- ✅ Hardware initialization (success/failure)
- ✅ Hardware status queries
- ✅ Read operations (pressure, valve status)
- ✅ Control operations (valve, GPIO) with safety checks
- ✅ Error handling and recovery
- ✅ Thread safety (concurrent requests)

---

## 15. Conclusion

### Summary of Findings

1. **Hardware modules are well-designed** but largely inaccessible via API
2. **No direct hardware API routes** - only indirect through core modules
3. **Real-time monitoring missing** - critical for UI functionality
4. **Manual control missing** - useful for diagnostics and maintenance
5. **Safety features needed** - direct hardware control requires safety measures

### Priority Actions

1. **Immediate:** Create pressure monitoring API routes
2. **Short-term:** Add hardware status and valve control APIs (with safety)
3. **Medium-term:** Add GPIO diagnostics and printer control APIs
4. **Long-term:** Add physical controls API (if needed)

### Expected Benefits

- ✅ Real-time hardware monitoring
- ✅ Better diagnostics and troubleshooting
- ✅ Manual control for maintenance
- ✅ Emergency operations (valve closure)
- ✅ Improved system observability

---

## Appendix A: Hardware Pin Mapping

### GPIO Pins Used

| Component | Pin | Direction | Purpose |
|-----------|-----|-----------|---------|
| Inlet Valve 0 | 24 | Output | Chamber 0 inlet |
| Inlet Valve 1 | 6 | Output | Chamber 1 inlet |
| Inlet Valve 2 | 13 | Output | Chamber 2 inlet |
| Outlet Valve 0 | 27 | Output | Chamber 0 outlet |
| Outlet Valve 1 | 22 | Output | Chamber 1 outlet |
| Outlet Valve 2 | 17 | Output | Chamber 2 outlet |
| Empty Valve 0 | 27 | Output | Chamber 0 empty |
| Empty Valve 1 | 17 | Output | Chamber 1 empty |
| Empty Valve 2 | 22 | Output | Chamber 2 empty |
| Start Button | 16 | Input | Physical start button |
| Stop Button | 25 | Input | Physical stop button |
| Status LED Green | 4 | Output | System ready indicator |
| Status LED Red | 23 | Output | Error indicator |
| Status LED Yellow | 18 | Output | Status indicator |

### I2C/ADC Configuration

| Parameter | Value |
|-----------|-------|
| ADC Address | 0x48 (default) |
| I2C Bus | 1 (default) |
| ADC Type | ADS1115 |
| Channels | 4 (0-3) |
| Gain | 1 (+/- 4.096V) |

---

## Appendix B: Hardware API Endpoint Summary

### Recommended Endpoints (30+)

**Pressure Monitoring (5 endpoints)**
- `GET /api/hardware/pressure/status`
- `GET /api/hardware/pressure/channels`
- `GET /api/hardware/pressure/channels/{channel}`
- `GET /api/hardware/pressure/chambers/{chamber}`
- `POST /api/hardware/pressure/chambers/{chamber}/calibrate`

**Valve Control (6 endpoints)**
- `GET /api/hardware/valves/status`
- `GET /api/hardware/valves/chambers/{chamber}`
- `POST /api/hardware/valves/chambers/{chamber}/inlet`
- `POST /api/hardware/valves/chambers/{chamber}/outlet`
- `POST /api/hardware/valves/chambers/{chamber}/empty`
- `POST /api/hardware/valves/all/close`

**GPIO Control (6 endpoints)**
- `GET /api/hardware/gpio/status`
- `GET /api/hardware/gpio/pins`
- `GET /api/hardware/gpio/pins/{pin}/read`
- `POST /api/hardware/gpio/pins/{pin}/setup`
- `POST /api/hardware/gpio/pins/{pin}/set`

**Printer Control (4 endpoints)**
- `GET /api/hardware/printer/status`
- `GET /api/hardware/printer/device`
- `POST /api/hardware/printer/test`
- `POST /api/hardware/printer/test-results`

**Physical Controls (4 endpoints)**
- `GET /api/hardware/physical/status`
- `GET /api/hardware/physical/buttons`
- `POST /api/hardware/physical/leds/status`
- `GET /api/hardware/physical/leds`

**Hardware Status (1 endpoint)**
- `GET /api/hardware/status` (comprehensive)

---

**Document Generated:** 2025-01-XX  
**Analysis Scope:** Hardware modules and API routes integration  
**Total Lines Analyzed:** ~4,235 (hardware) + ~44 (current API routes)

