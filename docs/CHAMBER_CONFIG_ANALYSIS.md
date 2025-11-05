# Deep Analysis: ChamberConfig for Chamber Settings

## Executive Summary

The `ChamberConfig` interface has **critical mismatches** between frontend and backend implementations that prevent proper data persistence and create inconsistencies in the application.

---

## 1. Frontend Type Definition

**Location**: `frontend/src/types/reference.types.ts`

```typescript
export interface ChamberConfig {
  chamber: number          // 0-2 (0-based index)
  target_pressure: number  // bar (0-4.5)
  inspection_time: number  // minutes (0-120)
  enabled: boolean
}
```

### Frontend Characteristics:
- **Units**: `target_pressure` in **bar** (0-4.5)
- **Time**: Inspection time in **minutes** (0-120)
- **Indexing**: 0-based (chamber: 0, 1, 2)
- **Fields**: 4 fields total

---

## 2. Backend Database Schema

**Location**: `backend/database/database.py` (lines 280-296)

```sql
CREATE TABLE reference_chamber_settings (
    id INTEGER PRIMARY KEY,
    reference_id INTEGER NOT NULL,
    chamber_number INTEGER NOT NULL,        -- 1-3 (1-based)
    pressure_target REAL NOT NULL,           -- mbar (not bar!)
    pressure_threshold REAL NOT NULL,        -- mbar
    pressure_tolerance REAL NOT NULL,        -- mbar
    is_enabled INTEGER NOT NULL
)
```

### Backend Characteristics:
- **Units**: `pressure_target`, `pressure_threshold`, `pressure_tolerance` in **mbar**
- **Time**: ❌ **NOT STORED** in database (stored in `test_references.test_duration` as seconds)
- **Indexing**: 1-based (chamber_number: 1, 2, 3)
- **Fields**: 4 fields (missing `inspection_time`)
- **Additional Fields**: `pressure_threshold` and `pressure_tolerance` (not in frontend)

---

## 3. Backend API Implementation

**Location**: `backend/database/database.py` - `UnifiedReferenceDB.save_reference()`

```python
def save_reference(self, barcode: str, chamber_settings: List[Dict[str, Any]], 
                  test_duration: int = 90) -> bool:
    # Expects chamber_settings with:
    # - pressure_target (mbar)
    # - pressure_threshold (mbar)
    # - pressure_tolerance (mbar)
    # - enabled (boolean)
    # 
    # Does NOT handle:
    # - position ❌
    # - inspection_time ❌ (uses test_duration instead)
```

### API Expectations:
- Expects `pressure_target`, `pressure_threshold`, `pressure_tolerance` in **mbar**
- Expects `enabled` as boolean
- **Does NOT expect** `position` or `inspection_time`
- Uses `test_duration` (seconds) for time, not per-chamber `inspection_time`

---

## 4. Critical Issues Identified

### 🔴 Issue #1: Missing Fields in Database
**Problem**: Frontend collects `inspection_time`, but backend doesn't store it.

**Impact**:
- Per-chamber inspection time cannot be stored (only global `test_duration`)
- Data entered in UI disappears after save

**Evidence**:
```typescript
// Frontend collects this:
{ chamber: 0, target_pressure: 2.5, inspection_time: 30, enabled: true }

// But backend only stores:
{ chamber_number: 1, pressure_target: 2500, pressure_threshold: ?, pressure_tolerance: ?, is_enabled: 1 }
// inspection_time is lost!
```

---

### 🔴 Issue #2: Unit Mismatch
**Problem**: Frontend uses **bar**, backend expects/uses **mbar**.

**Impact**:
- Conversion required (bar × 100 = mbar)
- Risk of incorrect conversions
- Confusion in codebase

**Evidence**:
```typescript
// Frontend: target_pressure in bar (0-4.5)
chamber.target_pressure * 100  // Convert to mbar in MainView.tsx:360
```

```python
# Backend: pressure_target in mbar
pressure_target REAL NOT NULL DEFAULT 150.0  # mbar, not bar
```

---

### 🔴 Issue #3: Missing Required Fields
**Problem**: Backend requires `pressure_threshold` and `pressure_tolerance`, but frontend doesn't collect them.

**Impact**:
- Cannot save references properly without these fields
- Default values must be calculated/assumed
- Inconsistent behavior

**Evidence**:
```typescript
// Frontend doesn't collect threshold/tolerance
const referenceData: ReferenceCreateRequest = {
  id: referenceId.trim(),
  chambers: chambers,  // Only has: chamber, position, target_pressure, inspection_time, enabled
}
```

```python
# Backend expects these fields:
INSERT INTO reference_chamber_settings
  (pressure_target, pressure_threshold, pressure_tolerance, is_enabled)
VALUES (?, ?, ?, ?)  # All required!
```

---

### 🔴 Issue #4: Time Field Mismatch
**Problem**: Frontend uses per-chamber `inspection_time` (minutes), backend uses global `test_duration` (seconds).

**Impact**:
- Cannot have different inspection times per chamber
- Time conversion needed (minutes × 60 = seconds)
- Loss of per-chamber time granularity

**Evidence**:
```typescript
// Frontend: per-chamber inspection_time in minutes
inspection_time: number  // minutes (0-120)
```

```python
# Backend: global test_duration in seconds
test_duration INTEGER NOT NULL DEFAULT 90  # seconds, not per-chamber
```

---

### 🔴 Issue #5: Indexing Mismatch
**Problem**: Frontend uses 0-based indexing (0, 1, 2), backend uses 1-based (1, 2, 3).

**Impact**:
- Conversion required when saving/loading
- Potential off-by-one errors
- Inconsistency in codebase

**Evidence**:
```typescript
// Frontend: 0-based
chamber: 0  // First chamber
```

```python
# Backend: 1-based
chamber_number INTEGER NOT NULL  # 1-3
```

---

### 🔴 Issue #6: No API Routes
**Problem**: No backend API routes exist for reference CRUD operations.

**Impact**:
- Cannot save/update/delete references from frontend
- Frontend has placeholder code with TODOs
- Complete feature is non-functional

**Evidence**:
```typescript
// Frontend has TODO comments:
// TODO: Implement save API call when backend route is available
setError('Save functionality requires backend API route...')
```

---

## 5. Data Flow Analysis

### Current Flow (Broken):

```
Frontend UI → ReferenceManagementView
  ↓
ChamberConfig { chamber: 0, position: 150, target_pressure: 2.5, inspection_time: 30, enabled: true }
  ↓
ReferenceCreateRequest
  ↓
❌ NO API ROUTE EXISTS ❌
  ↓
Backend save_reference() expects:
  { pressure_target: 2500, pressure_threshold: ?, pressure_tolerance: ?, enabled: true }
  ↓
Database stores:
  { chamber_number: 1, pressure_target: 2500, pressure_threshold: ?, pressure_tolerance: ?, is_enabled: 1 }
  ❌ position and inspection_time LOST ❌
```

### Expected Flow (For Reference Usage):

```
Database → load_reference()
  ↓
Returns: { pressure_target: 2500, pressure_threshold: 5, pressure_tolerance: 2, enabled: true }
  ↓
❌ Missing: position and inspection_time ❌
  ↓
Frontend MainView.tsx getChamberConfig()
  ↓
Converts: target_pressure * 100 (bar to mbar)
  ↓
Uses: chamber.inspection_time (but it doesn't exist in loaded data!)
  ↓
Falls back to defaults or test_duration
```

---

## 6. Usage Analysis

### Where ChamberConfig is Used:

1. **ReferenceManagementView** (Create/Edit Dialog)
   - ✅ Collects all 5 fields
   - ❌ Cannot save to backend (no API)
   - ❌ Missing threshold/tolerance fields

2. **MainView.getChamberConfig()** (Test Execution)
   - ✅ Uses `target_pressure` (converts bar → mbar)
   - ✅ Uses `inspection_time` (but it's not in loaded data!)
   - ✅ Uses `enabled`
   - ❌ Uses `position` (but it's not in loaded data!)
   - ❌ Hardcodes threshold/tolerance defaults

3. **ReferencePanel** (Display)
   - ✅ Displays `position` (but it's not in loaded data!)
   - ✅ Displays `target_pressure`
   - ✅ Displays `inspection_time` (but it's not in loaded data!)
   - Shows 0.0 or undefined for missing fields

4. **ReferenceSelectionDialog** (Selection)
   - ✅ Displays all fields for selection
   - ❌ Uses legacy format fallbacks when new format unavailable

---

## 7. Recommendations

### Immediate Fixes Required:

#### 1. **Add Missing Fields to Database Schema**
```sql
ALTER TABLE reference_chamber_settings ADD COLUMN inspection_time REAL;
```

#### 2. **Standardize Units**
- **Option A**: Use bar everywhere (convert to mbar only for hardware)
- **Option B**: Use mbar everywhere (convert to bar only for display)
- **Recommendation**: Option A (bar in UI, mbar for hardware)

#### 3. **Add Missing Fields to Frontend**
```typescript
export interface ChamberConfig {
  chamber: number
  target_pressure: number  // bar
  pressure_threshold: number  // bar (NEW)
  pressure_tolerance: number  // bar (NEW)
  inspection_time: number  // minutes
  enabled: boolean
}
```

#### 4. **Create API Routes**
- `POST /api/refs` - Create reference
- `GET /api/refs/:id` - Get reference (already exists but needs format fix)
- `PUT /api/refs/:id` - Update reference
- `DELETE /api/refs/:id` - Delete reference

#### 5. **Fix Data Mapping**
```python
# Backend save_reference should handle:
chamber_settings = {
    'pressure_target': target_pressure * 100,  # bar to mbar
    'pressure_threshold': pressure_threshold * 100,  # bar to mbar
    'pressure_tolerance': pressure_tolerance * 100,  # bar to mbar
    'inspection_time': inspection_time,  # minutes
    'enabled': enabled,
    'chamber_number': chamber + 1  # 0-based to 1-based
}
```

#### 6. **Fix Data Loading**
```python
# Backend load_reference should return:
{
    'pressure_target': pressure_target / 100,  # mbar to bar
    'pressure_threshold': pressure_threshold / 100,  # mbar to bar
    'pressure_tolerance': pressure_tolerance / 100,  # mbar to bar
    'inspection_time': inspection_time,  # minutes
    'enabled': enabled,
    'chamber': chamber_number - 1  # 1-based to 0-based
}
```

---

## 8. Current State Summary

| Aspect | Frontend | Backend | Status |
|--------|----------|---------|--------|
| **target_pressure** | ✅ bar | ✅ mbar | 🟡 **UNIT MISMATCH** |
| **pressure_threshold** | ❌ Not collected | ✅ Required | 🔴 **MISSING** |
| **pressure_tolerance** | ❌ Not collected | ✅ Required | 🔴 **MISSING** |
| **inspection_time** | ✅ minutes | ❌ Not stored | 🔴 **MISMATCH** |
| **enabled** | ✅ boolean | ✅ boolean | ✅ **OK** |
| **chamber index** | ✅ 0-based | ✅ 1-based | 🟡 **CONVERSION NEEDED** |
| **API Routes** | ❌ Placeholder | ❌ Missing | 🔴 **NOT IMPLEMENTED** |

---

## 9. Risk Assessment

### High Risk:
- **Data Loss**: Position and inspection_time are lost when saving
- **Incorrect Values**: Unit conversions may be incorrect
- **Non-Functional**: Save/Update/Delete operations don't work

### Medium Risk:
- **Default Values**: Threshold/tolerance use hardcoded defaults
- **Inconsistency**: Different parts of code expect different formats

### Low Risk:
- **Index Conversion**: 0-based vs 1-based is handled but error-prone

---

## Conclusion

The `ChamberConfig` implementation has **fundamental architectural issues** that prevent proper data persistence. The frontend and backend are **completely out of sync** regarding:

1. Which fields are stored
2. Units of measurement
3. Required vs optional fields
4. Data structure format

**Critical Action Required**: Before any reference management can work, the database schema, API routes, and data mapping must be aligned with the frontend interface.

