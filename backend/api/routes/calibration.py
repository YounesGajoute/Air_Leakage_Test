"""
Calibration API routes for chamber offset calibration
Integrates with core.calibration_manager.CalibrationManager
"""
import re
import sys
import os
import logging
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING, Any
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedDatabase, get_unified_database
from api.middleware.permissions import require_maintenance
from api.routes.auth import get_current_user

# Try to import CalibrationManager
if TYPE_CHECKING:
    from core.calibration_manager import CalibrationManager as CalibrationManagerType
else:
    CalibrationManagerType = Any

try:
    from core.calibration_manager import CalibrationManager
    CALIBRATION_MANAGER_AVAILABLE = True
except ImportError as e:
    logging.warning(f"CalibrationManager not available: {e}")
    CALIBRATION_MANAGER_AVAILABLE = False
    CalibrationManager = None

router = APIRouter(prefix="/api/calibration", tags=["calibration"])

# Global calibration manager instance
_calibration_manager_instance = None


def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()


def get_calibration_manager() -> Optional[CalibrationManagerType]:
    """Get CalibrationManager instance (returns None if hardware not available)"""
    global _calibration_manager_instance
    if not CALIBRATION_MANAGER_AVAILABLE:
        return None
    
    if CalibrationManager is None:
        return None
    
    if _calibration_manager_instance is None:
        try:
            # Try to import hardware components
            from config.constants import MOCK_HARDWARE
            
            # Use mock pressure sensor in dev mode, real sensor in production
            # If real sensor fails, fall back to mock
            from database.database import UnifiedCalibrationDB
            
            if MOCK_HARDWARE:
                from hardware.mock_pressure_sensor import MockPressureSensor
                pressure_sensor = MockPressureSensor()
            else:
                try:
                    from hardware.pressure_sensor import PressureSensor
                    pressure_sensor = PressureSensor()
                    # Try to initialize to check if hardware is available
                    if hasattr(pressure_sensor, 'ensure_initialized'):
                        if not pressure_sensor.ensure_initialized():
                            raise Exception("Pressure sensor initialization failed")
                except Exception as e:
                    # Fall back to mock if real sensor fails
                    logging.warning(f"Real pressure sensor not available ({e}), falling back to mock sensor")
                    from hardware.mock_pressure_sensor import MockPressureSensor
                    pressure_sensor = MockPressureSensor()
            calibration_db = UnifiedCalibrationDB()
            
            # Type guard: CalibrationManager is not None at this point
            if CalibrationManager is not None:
                _calibration_manager_instance = CalibrationManager(
                    pressure_sensor=pressure_sensor,
                    calibration_db=calibration_db
                )
            else:
                return None
        except Exception as e:
            logging.warning(f"Could not initialize CalibrationManager: {e}")
            return None
    
    return _calibration_manager_instance


# ==================== Pydantic Models ====================

class ChamberCalibration(BaseModel):
    chamber: int
    offset: float
    last_calibrated: Optional[str] = None
    calibrated_by: Optional[str] = None


class SetOffsetRequest(BaseModel):
    offset: float
    known_pressure: Optional[float] = None


class CalibrationHistoryEntry(BaseModel):
    id: int
    chamber: int
    offset: float
    calibration_date: str
    calibrated_by: Optional[str] = None
    known_pressure: Optional[float] = None


class CalibrationResponse(BaseModel):
    status: str
    chambers: Optional[List[ChamberCalibration]] = None
    history: Optional[List[CalibrationHistoryEntry]] = None
    chamber: Optional[int] = None
    offset: Optional[float] = None
    message: Optional[str] = None


# ==================== Calibration Endpoints ====================

@router.get("/chambers", response_model=CalibrationResponse)
async def get_chambers(db: UnifiedDatabase = Depends(get_database)):
    """Get calibration data for all chambers using CalibrationManager"""
    try:
        calibration_manager = get_calibration_manager()
        
        if calibration_manager:
            # Use CalibrationManager to get offsets (reads from database)
            offsets = calibration_manager.load_all_chamber_offsets()
            
            chambers = []
            for chamber_id in range(3):
                # Get history for additional info
                history = calibration_manager.get_calibration_history(chamber_id, limit=1)
                
                last_calibrated = None
                calibrated_by = None
                if history:
                    # Convert datetime to string if needed
                    cal_date = history[0].calibration_date
                    if isinstance(cal_date, datetime):
                        last_calibrated = cal_date.isoformat()
                    else:
                        last_calibrated = cal_date
                    # Note: calibrated_by not available from CalibrationManager history
                
                chambers.append({
                    "chamber": chamber_id,
                    "offset": offsets[chamber_id] if chamber_id < len(offsets) else 0.0,
                    "last_calibrated": last_calibrated,
                    "calibrated_by": calibrated_by,
                })
            
            return {
                "status": "success",
                "chambers": chambers
            }
        else:
            # Fallback: Direct database access
            with db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get active offsets for all chambers
                chambers = []
                for chamber_num in range(1, 4):  # 1-based for database
                    cursor.execute('''
                        SELECT co.offset_value, co.applied_at, ce.performed_by, u.username
                        FROM chamber_offsets co
                        LEFT JOIN calibration_events ce ON co.calibration_event_id = ce.id
                        LEFT JOIN users u ON ce.performed_by = u.id
                        WHERE co.chamber_number = ? AND co.is_active = 1
                        ORDER BY co.applied_at DESC
                        LIMIT 1
                    ''', (chamber_num,))
                    
                    row = cursor.fetchone()
                    if row:
                        offset, applied_at, performed_by, username = row
                        # Convert datetime to string if needed
                        last_calibrated = None
                        if applied_at:
                            if isinstance(applied_at, datetime):
                                last_calibrated = applied_at.isoformat()
                            else:
                                last_calibrated = applied_at
                        
                        chambers.append({
                            "chamber": chamber_num - 1,  # Convert to 0-based for API
                            "offset": float(offset) if offset else 0.0,
                            "last_calibrated": last_calibrated,
                            "calibrated_by": username if username else None,
                        })
                    else:
                        # No calibration found, return default
                        chambers.append({
                            "chamber": chamber_num - 1,
                            "offset": 0.0,
                            "last_calibrated": None,
                            "calibrated_by": None,
                        })
                
                return {
                    "status": "success",
                    "chambers": chambers
                }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chamber calibrations: {str(e)}")


@router.post("/chambers/{chamber_id}/offset")
async def set_chamber_offset(
    chamber_id: int,
    request: SetOffsetRequest,
    user: dict = Depends(require_maintenance),
    db: UnifiedDatabase = Depends(get_database)
):
    """Set calibration offset for chamber using CalibrationManager (Maintenance or higher required)"""
    try:
        # Validate chamber ID
        if not 0 <= chamber_id <= 2:
            raise HTTPException(status_code=400, detail="Invalid chamber ID. Must be 0-2")
        
        # Validate offset range
        if not -100.0 <= request.offset <= 100.0:
            raise HTTPException(status_code=400, detail="Offset must be between -100 and 100 mbar")
        
        # Try to use CalibrationManager first (applies offset to hardware)
        calibration_manager = get_calibration_manager()
        
        if calibration_manager:
            # Use CalibrationManager - this will apply offset to pressure sensor
            success = calibration_manager.save_chamber_offset(
                chamber_id=chamber_id,
                offset=request.offset
            )
            
            if success:
                return {
                    "status": "success",
                    "chamber": chamber_id,
                    "offset": request.offset,
                    "message": "Calibration offset saved and applied to pressure sensor"
                }
            else:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to save calibration offset"
                )
        else:
            # Fallback: Save to database only (if hardware not available)
            # Convert to 1-based for database
            chamber_num = chamber_id + 1
            
            with db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create calibration event
                notes = f"Offset calibration: {request.offset:.1f} mbar"
                if request.known_pressure:
                    notes += f" (known pressure: {request.known_pressure:.1f} mbar)"
                
                cursor.execute('''
                    INSERT INTO calibration_events (calibration_type, notes)
                    VALUES ('offset', ?)
                ''', (notes,))
                event_id = cursor.lastrowid
                
                # Deactivate existing active offset
                cursor.execute('''
                    UPDATE chamber_offsets
                    SET is_active = 0
                    WHERE chamber_number = ? AND is_active = 1
                ''', (chamber_num,))
                
                # Insert new active offset
                cursor.execute('''
                    INSERT INTO chamber_offsets 
                        (calibration_event_id, chamber_number, offset_value, is_active)
                    VALUES (?, ?, ?, 1)
                ''', (
                    event_id,
                    chamber_num,
                    request.offset
                ))
                
                conn.commit()
                
                return {
                    "status": "success",
                    "chamber": chamber_id,
                    "offset": request.offset,
                    "message": "Calibration offset saved (hardware not available - offset not applied)"
                }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to set chamber offset: {str(e)}")


@router.get("/history", response_model=CalibrationResponse)
async def get_calibration_history(
    limit: int = Query(100, ge=1, le=1000),
    chamber: Optional[int] = Query(None, ge=0, le=2),
    db: UnifiedDatabase = Depends(get_database)
):
    """Get calibration history using CalibrationManager"""
    try:
        calibration_manager = get_calibration_manager()
        
        if calibration_manager and chamber is not None:
            # Use CalibrationManager for specific chamber
            history_entries = calibration_manager.get_calibration_history(chamber, limit=limit)
            
            history = []
            for entry in history_entries:
                # Convert datetime to string if needed
                calibration_date = entry.calibration_date
                if isinstance(calibration_date, datetime):
                    calibration_date = calibration_date.isoformat()
                elif calibration_date is None:
                    calibration_date = ""
                
                history.append({
                    "id": getattr(entry, 'id', 0),
                    "chamber": chamber,
                    "offset": entry.offset,
                    "calibration_date": calibration_date,
                    "calibrated_by": None,  # Not available from CalibrationManager
                    "known_pressure": None,
                })
            
            return {
                "status": "success",
                "history": history
            }
        else:
            # Fallback: Direct database access (for all chambers or when manager not available)
            with db.get_connection() as conn:
                cursor = conn.cursor()
                
                if chamber is not None:
                    # Get history for specific chamber
                    chamber_num = chamber + 1  # Convert to 1-based
                    cursor.execute('''
                        SELECT co.id, co.chamber_number, co.offset_value, co.applied_at, 
                               ce.performed_by, u.username, ce.notes
                        FROM chamber_offsets co
                        LEFT JOIN calibration_events ce ON co.calibration_event_id = ce.id
                        LEFT JOIN users u ON ce.performed_by = u.id
                        WHERE co.chamber_number = ?
                        ORDER BY co.applied_at DESC
                        LIMIT ?
                    ''', (chamber_num, limit))
                else:
                    # Get history for all chambers
                    cursor.execute('''
                        SELECT co.id, co.chamber_number, co.offset_value, co.applied_at, 
                               ce.performed_by, u.username, ce.notes
                        FROM chamber_offsets co
                        LEFT JOIN calibration_events ce ON co.calibration_event_id = ce.id
                        LEFT JOIN users u ON ce.performed_by = u.id
                        ORDER BY co.applied_at DESC
                        LIMIT ?
                    ''', (limit,))
                
                rows = cursor.fetchall()
                
                history = []
                for row in rows:
                    # Try to extract known_pressure from notes if available
                    known_pressure = None
                    if row[6]:  # notes
                        match = re.search(r'known pressure: ([\d.]+)', row[6])
                        if match:
                            try:
                                known_pressure = float(match.group(1))
                            except:
                                pass
                    
                    # Convert datetime to string if needed
                    calibration_date = row[3] if row[3] else ""
                    if isinstance(calibration_date, datetime):
                        calibration_date = calibration_date.isoformat()
                    elif calibration_date is None:
                        calibration_date = ""
                    
                    history.append({
                        "id": row[0],
                        "chamber": row[1] - 1,  # Convert to 0-based
                        "offset": float(row[2]) if row[2] else 0.0,
                        "calibration_date": calibration_date,
                        "calibrated_by": row[5] if row[5] else None,  # username
                        "known_pressure": known_pressure,
                    })
                
                return {
                    "status": "success",
                    "history": history
                }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get calibration history: {str(e)}")

