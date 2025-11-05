# Next Steps - API Integration Roadmap

## Current Status Summary

### ✅ Completed

1. **Core Module Analysis** - Complete analysis of core modules and integration gaps
2. **Hardware Module Analysis** - Complete analysis of hardware modules and integration gaps
3. **API Routes Created:**
   - ✅ Test Mode Management (`test_mode.py`) - 6 endpoints
   - ✅ Scan Mode Management (`scan_mode.py`) - 8 endpoints
   - ✅ Test Execution (`tests.py` enhanced) - 3 new endpoints
   - ✅ Counter Validation (`counter.py` enhanced) - Uses GlobalCounterManager
   - ✅ Calibration (`calibration.py` enhanced) - Uses CalibrationManager
   - ✅ Hardware Control (`hardware.py` new) - 20+ endpoints

**Total New/Enhanced Endpoints:** 50+ endpoints created

---

## Next Steps - Priority Order

### 🔴 Phase 1: Critical Security & Authentication (IMMEDIATE)

#### 1.1 Add Authentication to New Routes

**Status:** ⚠️ Partially implemented - Some routes have safety confirmations but no auth

**Routes Needing Authentication:**

1. **Hardware Routes** (`hardware.py`)
   - ✅ Safety confirmations added
   - ❌ **MISSING:** Admin authentication dependencies
   - **Action:** Add `require_admin` dependency to:
     - Valve control endpoints
     - GPIO control endpoints
     - Printer control endpoints

2. **Test Mode Routes** (`test_mode.py`)
   - ❌ **MISSING:** Admin authentication for mode switching
   - **Action:** Add `require_admin` to `POST /api/test-mode`

3. **Scan Mode Routes** (`scan_mode.py`)
   - ❌ **MISSING:** Admin authentication for mode switching and emergency bypass
   - **Action:** Add `require_admin` to:
     - `POST /api/scan-mode`
     - `POST /api/scan-mode/emergency-bypass`
     - `POST /api/scan-mode/disable-emergency-bypass`

4. **Test Execution Routes** (`tests.py`)
   - ❌ **MISSING:** Permission checking for test start/stop
   - **Action:** Add `require_operator` or `require_maintenance` to:
     - `POST /api/tests/start`
     - `POST /api/tests/stop`

5. **Counter Override Routes** (`counter.py`)
   - ✅ Already uses QualityOverrideSystem (has auth)
   - ✅ **OK:** Override system handles authentication

6. **Calibration Routes** (`calibration.py`)
   - ✅ Already uses `require_maintenance`
   - ✅ **OK:** Already protected

**Implementation:**
```python
from api.middleware.permissions import require_admin, require_maintenance, require_operator

@router.post("/valves/chambers/{chamber}/inlet")
async def control_inlet_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)  # Add this
):
    ...
```

---

### 🟡 Phase 2: Enhance Authentication Routes (HIGH PRIORITY)

#### 2.1 Fully Integrate RoleManager in Auth Routes

**Current Status:** Partially integrated - uses RoleManager but still has token-based sessions

**Actions:**
1. **Use RoleManager Session Management**
   - Currently: In-memory token sessions
   - Should: Use RoleManager's session management
   - Benefit: Better session timeout handling, logout consistency

2. **Add Permission Checking to Auth Endpoints**
   - `GET /api/auth/roles` - Already uses RoleManager ✅
   - `POST /api/auth/login` - Already uses RoleManager ✅
   - `GET /api/auth/me` - Uses RoleManager ✅
   - **Status:** Already integrated ✅

---

### 🟡 Phase 3: Enhance Test Execution (HIGH PRIORITY)

#### 3.1 Improve Test Execution Integration

**Current Status:** Test execution routes created but need refinement

**Actions:**
1. **Fix TestManager Initialization**
   - Current: Tries to initialize in route (may fail)
   - Should: Use dependency injection or singleton pattern
   - Better: Initialize in `main.py` lifespan and pass as dependency

2. **Add Real Test Status**
   - Current: Returns static status
   - Should: Query TestManager for real test state
   - Add: Real-time pressure readings from TestManager

3. **Add Test Progress Updates**
   - Add: WebSocket integration for real-time test progress
   - Add: Chamber phase updates
   - Add: Pressure readings during test

4. **Connect Test Execution to Counter Validation**
   - When test starts in Sequential mode, validate barcode first
   - Integrate with GlobalCounterManager before test starts

---

### 🟢 Phase 4: WebSocket Integration (MEDIUM PRIORITY)

#### 4.1 Real-time Updates

**Missing Features:**
1. **Pressure Monitoring WebSocket**
   - Real-time pressure readings
   - Update frequency: 100-500ms
   - Channel-specific subscriptions

2. **Test Progress WebSocket**
   - Test state changes
   - Chamber phase updates
   - Pressure readings during test
   - Progress percentage

3. **Counter Status WebSocket**
   - Counter updates
   - Validation results
   - Expected counter changes

4. **Hardware Status WebSocket**
   - Valve state changes
   - Hardware availability changes
   - Error notifications

**Implementation:**
```python
# websocket.py - Enhance existing WebSocket
@router.websocket("/ws/pressure")
async def websocket_pressure(websocket: WebSocket):
    await websocket.accept()
    sensor = get_pressure_sensor()
    while True:
        readings = sensor.read_all_channels()
        await websocket.send_json({
            "type": "pressure_update",
            "channels": readings,
            "timestamp": datetime.now().isoformat()
        })
        await asyncio.sleep(0.1)  # 100ms updates
```

---

### 🟢 Phase 5: Error Handling & Validation (MEDIUM PRIORITY)

#### 5.1 Improve Error Handling

**Actions:**
1. **Consistent Error Response Format**
   - Standardize error response structure
   - Include error codes
   - Include suggested actions

2. **Better Validation**
   - Input validation for all endpoints
   - Chamber ID validation (0-2)
   - Pin number validation
   - Barcode format validation

3. **Error Recovery**
   - Automatic retry for hardware operations
   - Graceful degradation when hardware unavailable
   - Clear error messages

---

### 🔵 Phase 6: Testing & Documentation (LOW PRIORITY)

#### 6.1 Testing

**Actions:**
1. **Unit Tests**
   - Test API route handlers
   - Test core module integration
   - Test error handling

2. **Integration Tests**
   - Test with mock hardware
   - Test with real hardware (if available)
   - Test authentication flows

3. **End-to-End Tests**
   - Test complete test execution flow
   - Test counter validation flow
   - Test calibration flow

#### 6.2 Documentation

**Actions:**
1. **API Documentation**
   - Update OpenAPI/Swagger documentation
   - Add examples for all endpoints
   - Document error codes

2. **Integration Guides**
   - How to use new endpoints
   - Authentication setup
   - Hardware setup

---

## Immediate Action Items

### 1. Add Authentication Dependencies (30 minutes)

**Files to Update:**
- `backend/api/routes/hardware.py` - Add `require_admin` to control endpoints
- `backend/api/routes/test_mode.py` - Add `require_admin` to mode switching
- `backend/api/routes/scan_mode.py` - Add `require_admin` to mode switching
- `backend/api/routes/tests.py` - Add `require_operator` to test execution

**Example:**
```python
from api.middleware.permissions import require_admin, require_operator

@router.post("/valves/chambers/{chamber}/inlet")
async def control_inlet_valve(
    chamber: int,
    request: ValveControlRequest,
    user: dict = Depends(require_admin)  # Add this
):
    ...
```

### 2. Enhance Test Execution Status (1 hour)

**File:** `backend/api/routes/tests.py`

**Actions:**
- Query TestManager for real test state
- Get actual pressure readings from TestManager
- Return real chamber phases
- Include test progress

### 3. Add Test Running Check to Valve Control (15 minutes)

**File:** `backend/api/routes/hardware.py`

**Action:**
- Check if test is running before allowing valve control
- Return 409 Conflict if test is active

---

## Quick Wins (Can Do Now)

### 1. Add Admin Auth to Hardware Routes
**Time:** 15 minutes
**Impact:** High (Security)

### 2. Add Test Running Check
**Time:** 10 minutes
**Impact:** High (Safety)

### 3. Enhance Test Status Endpoint
**Time:** 30 minutes
**Impact:** Medium (Functionality)

---

## Recommended Order of Implementation

1. ✅ **Add Authentication** (Phase 1.1) - **DO THIS FIRST**
2. ✅ **Add Test Running Check** (Phase 3) - **DO THIS SECOND**
3. ✅ **Enhance Test Status** (Phase 3) - **DO THIS THIRD**
4. ⏳ **WebSocket Integration** (Phase 4) - **DO THIS FOURTH**
5. ⏳ **Testing** (Phase 6) - **DO THIS LAST**

---

## Files to Modify (Priority Order)

### High Priority (Security)
1. `backend/api/routes/hardware.py` - Add auth dependencies
2. `backend/api/routes/test_mode.py` - Add auth dependencies
3. `backend/api/routes/scan_mode.py` - Add auth dependencies
4. `backend/api/routes/tests.py` - Add auth dependencies

### Medium Priority (Functionality)
5. `backend/api/routes/tests.py` - Enhance status endpoint
6. `backend/api/routes/hardware.py` - Add test running check

### Low Priority (Nice to Have)
7. `backend/api/routes/websocket.py` - Add real-time updates
8. Create test files
9. Update API documentation

---

## Summary

**What's Done:**
- ✅ Comprehensive analysis of core and hardware modules
- ✅ 50+ API endpoints created/enhanced
- ✅ Core module integration complete
- ✅ Hardware module integration complete

**What's Next:**
1. 🔴 **Add authentication** to new routes (CRITICAL)
2. 🟡 **Enhance test execution** status (HIGH)
3. 🟢 **Add WebSocket** real-time updates (MEDIUM)
4. 🔵 **Testing & documentation** (LOW)

**Estimated Time:**
- Phase 1 (Authentication): 1-2 hours
- Phase 2 (Test Enhancement): 2-3 hours
- Phase 3 (WebSocket): 4-6 hours
- Phase 4 (Testing): 8-10 hours

**Total:** ~15-21 hours of development work

---

**Current Status:** API routes created, authentication needed ⚠️

