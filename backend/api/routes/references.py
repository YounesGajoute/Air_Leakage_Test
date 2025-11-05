"""
References API routes for managing test references
"""
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
import os

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedDatabase, get_unified_database

router = APIRouter(prefix="/api/refs", tags=["references"])


def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()


# ==================== Pydantic Models ====================

class ChamberConfig(BaseModel):
    chamber: int
    target_pressure: float  # mbar
    pressure_threshold: float  # mbar
    pressure_tolerance: float  # mbar
    enabled: bool
    test_duration: Optional[float] = None  # Deprecated - use reference-level test_duration
    inspection_time: Optional[float] = None  # Legacy field for backward compatibility


class Reference(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    part_number: Optional[str] = None
    chambers: Optional[List[ChamberConfig]] = None
    parameters: Optional[dict] = None  # Legacy format
    units: Optional[dict] = None  # Legacy format
    test_duration: Optional[int] = None  # seconds
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ReferencesResponse(BaseModel):
    status: str
    references: List[Reference]
    count: int


class ReferenceResponse(BaseModel):
    status: str
    reference: Reference


class ReferenceCreateRequest(BaseModel):
    id: str  # barcode
    name: str
    description: Optional[str] = None
    part_number: Optional[str] = None
    chambers: List[ChamberConfig]
    test_duration: int  # seconds


# ==================== Reference Endpoints ====================

@router.get("", response_model=ReferencesResponse, include_in_schema=True)
@router.get("/", response_model=ReferencesResponse, include_in_schema=True)
async def get_all_references(db: UnifiedDatabase = Depends(get_database)):
    """Get all test references"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all active references
            cursor.execute('''
                SELECT id, barcode, description, test_duration, created_at, last_modified
                FROM test_references
                WHERE is_active = 1
                ORDER BY last_used DESC, created_at DESC
            ''')
            
            references = []
            for row in cursor.fetchall():
                ref_id, barcode, description, test_duration, created_at, last_modified = row
                
                # Get chamber settings for this reference
                cursor.execute('''
                    SELECT chamber_number, pressure_target, pressure_threshold,
                           pressure_tolerance, is_enabled
                    FROM reference_chamber_settings
                    WHERE reference_id = ?
                    ORDER BY chamber_number
                ''', (ref_id,))
                
                chambers = []
                for ch_row in cursor.fetchall():
                    ch_num, target, threshold, tolerance, enabled = ch_row
                    # Convert 1-based chamber_number to 0-based for API
                    # Values are already in mbar
                    chambers.append({
                        "chamber": ch_num - 1,
                        "target_pressure": float(target),  # mbar
                        "pressure_threshold": float(threshold),  # mbar
                        "pressure_tolerance": float(tolerance),  # mbar
                        "test_duration": float(test_duration) if test_duration else 90.0,
                        "enabled": bool(enabled),
                        "inspection_time": float(test_duration) / 60.0 if test_duration else 1.5  # Convert seconds to minutes for legacy
                    })
                
                # Build reference object
                ref = {
                    "id": barcode,
                    "name": barcode,  # Use barcode as name
                    "description": description if description else None,
                    "part_number": None,  # Not stored in database currently
                    "chambers": chambers,
                    "test_duration": test_duration if test_duration else 90,
                    "created_at": created_at if created_at else None,
                    "updated_at": last_modified if last_modified else None
                }
                
                # Add legacy format for backward compatibility
                if chambers:
                    # Use first enabled chamber's values for legacy parameters
                    enabled_chambers = [ch for ch in chambers if ch["enabled"]]
                    if enabled_chambers:
                        first_ch = enabled_chambers[0]
                        ref["parameters"] = {
                            "target_pressure": first_ch["target_pressure"],
                            "inspection_time": first_ch["inspection_time"]
                        }
                        ref["units"] = {
                            "target_pressure": "mbar",
                            "inspection_time": "min"
                        }
                
                references.append(ref)
            
            return {
                "status": "success",
                "references": references,
                "count": len(references)
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get references: {str(e)}")


@router.get("/{reference_id}", response_model=ReferenceResponse)
async def get_reference(reference_id: str, db: UnifiedDatabase = Depends(get_database)):
    """Get a specific reference by ID (barcode)"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get reference by barcode
            cursor.execute('''
                SELECT id, barcode, description, test_duration, created_at, last_modified
                FROM test_references
                WHERE barcode = ? AND is_active = 1
            ''', (reference_id,))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Reference not found")
            
            ref_id, barcode, description, test_duration, created_at, last_modified = row
            
            # Get chamber settings for this reference
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled
                FROM reference_chamber_settings
                WHERE reference_id = ?
                ORDER BY chamber_number
            ''', (ref_id,))
            
            chambers = []
            for ch_row in cursor.fetchall():
                ch_num, target, threshold, tolerance, enabled = ch_row
                # Convert 1-based chamber_number to 0-based for API
                # Values are already in mbar
                chambers.append({
                    "chamber": ch_num - 1,
                    "target_pressure": float(target),  # mbar
                    "pressure_threshold": float(threshold),  # mbar
                    "pressure_tolerance": float(tolerance),  # mbar
                    "test_duration": float(test_duration) if test_duration else 90.0,
                    "enabled": bool(enabled),
                    "inspection_time": float(test_duration) / 60.0 if test_duration else 1.5  # Convert seconds to minutes for legacy
                })
            
            # Build reference object
            ref = {
                "id": barcode,
                "name": barcode,  # Use barcode as name
                "description": description if description else None,
                "part_number": None,  # Not stored in database currently
                "chambers": chambers,
                "test_duration": test_duration if test_duration else 90,
                "created_at": created_at if created_at else None,
                "updated_at": last_modified if last_modified else None
            }
            
            # Add legacy format for backward compatibility
            if chambers:
                # Use first enabled chamber's values for legacy parameters
                enabled_chambers = [ch for ch in chambers if ch["enabled"]]
                if enabled_chambers:
                    first_ch = enabled_chambers[0]
                    ref["parameters"] = {
                        "target_pressure": first_ch["target_pressure"],
                        "inspection_time": first_ch["inspection_time"]
                    }
                    ref["units"] = {
                        "target_pressure": "mbar",
                        "inspection_time": "min"
                    }
            
            return {
                "status": "success",
                "reference": ref
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get reference: {str(e)}")


@router.post("", response_model=ReferenceResponse, include_in_schema=True)
@router.post("/", response_model=ReferenceResponse, include_in_schema=True)
async def create_reference(
    request: ReferenceCreateRequest,
    db: UnifiedDatabase = Depends(get_database)
):
    """Create a new test reference"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if reference already exists
            cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (request.id,))
            existing = cursor.fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Reference with ID '{request.id}' already exists")
            
            # Insert reference
            cursor.execute('''
                INSERT INTO test_references (barcode, description, test_duration)
                VALUES (?, ?, ?)
            ''', (request.id, request.description, request.test_duration))
            reference_id = cursor.lastrowid
            
            # Insert chamber settings
            # Frontend sends pressure values in mbar, database stores in mbar
            for chamber in request.chambers:
                # Convert 0-based chamber index to 1-based chamber number
                chamber_number = chamber.chamber + 1
                cursor.execute('''
                    INSERT INTO reference_chamber_settings
                    (reference_id, chamber_number, pressure_target, pressure_threshold,
                     pressure_tolerance, is_enabled)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    reference_id,
                    chamber_number,
                    chamber.target_pressure,  # mbar
                    chamber.pressure_threshold,  # mbar
                    chamber.pressure_tolerance,  # mbar
                    1 if chamber.enabled else 0
                ))
            
            conn.commit()
            
            # Return the created reference
            cursor.execute('''
                SELECT id, barcode, description, test_duration, created_at, last_modified
                FROM test_references
                WHERE id = ?
            ''', (reference_id,))
            
            ref_id, barcode, description, test_duration, created_at, last_modified = cursor.fetchone()
            
            # Get chamber settings
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled
                FROM reference_chamber_settings
                WHERE reference_id = ?
                ORDER BY chamber_number
            ''', (ref_id,))
            
            chambers = []
            for ch_row in cursor.fetchall():
                ch_num, target, threshold, tolerance, enabled = ch_row
                # Convert 1-based chamber_number to 0-based for API
                # Values are already in mbar
                chambers.append({
                    "chamber": ch_num - 1,
                    "target_pressure": float(target),  # mbar
                    "pressure_threshold": float(threshold),  # mbar
                    "pressure_tolerance": float(tolerance),  # mbar
                    "test_duration": float(test_duration) if test_duration else 90.0,
                    "enabled": bool(enabled),
                    "inspection_time": float(test_duration) / 60.0 if test_duration else 1.5
                })
            
            ref = {
                "id": barcode,
                "name": request.name or barcode,
                "description": description if description else None,
                "part_number": request.part_number,
                "chambers": chambers,
                "test_duration": test_duration if test_duration else 90,
                "created_at": created_at if created_at else None,
                "updated_at": last_modified if last_modified else None
            }
            
            return {
                "status": "success",
                "reference": ref
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create reference: {str(e)}")


@router.put("/{reference_id}", response_model=ReferenceResponse, include_in_schema=True)
async def update_reference(
    reference_id: str,
    request: ReferenceCreateRequest,
    db: UnifiedDatabase = Depends(get_database)
):
    """Update an existing test reference"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if reference exists
            cursor.execute('''
                SELECT id FROM test_references 
                WHERE barcode = ? AND is_active = 1
            ''', (reference_id,))
            existing = cursor.fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail=f"Reference with ID '{reference_id}' not found")
            
            # Check if ID is being changed and if new ID already exists
            if request.id != reference_id:
                cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (request.id,))
                if cursor.fetchone():
                    raise HTTPException(status_code=400, detail=f"Reference with ID '{request.id}' already exists")
            
            ref_db_id = existing[0]
            
            # Update reference
            if request.id != reference_id:
                # Update barcode if changed
                cursor.execute('''
                    UPDATE test_references 
                    SET barcode = ?, description = ?, test_duration = ?, last_modified = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (request.id, request.description, request.test_duration, ref_db_id))
            else:
                cursor.execute('''
                    UPDATE test_references 
                    SET description = ?, test_duration = ?, last_modified = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (request.description, request.test_duration, ref_db_id))
            
            # Delete existing chamber settings
            cursor.execute('DELETE FROM reference_chamber_settings WHERE reference_id = ?', (ref_db_id,))
            
            # Insert updated chamber settings
            # Frontend sends pressure values in mbar, database stores in mbar
            for chamber in request.chambers:
                # Convert 0-based chamber index to 1-based chamber number
                chamber_number = chamber.chamber + 1
                cursor.execute('''
                    INSERT INTO reference_chamber_settings
                    (reference_id, chamber_number, pressure_target, pressure_threshold,
                     pressure_tolerance, is_enabled)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    ref_db_id,
                    chamber_number,
                    chamber.target_pressure,  # mbar
                    chamber.pressure_threshold,  # mbar
                    chamber.pressure_tolerance,  # mbar
                    1 if chamber.enabled else 0
                ))
            
            conn.commit()
            
            # Return the updated reference (use new ID if changed)
            final_barcode = request.id if request.id != reference_id else reference_id
            cursor.execute('''
                SELECT id, barcode, description, test_duration, created_at, last_modified
                FROM test_references
                WHERE barcode = ?
            ''', (final_barcode,))
            
            ref_id, barcode, description, test_duration, created_at, last_modified = cursor.fetchone()
            
            # Get chamber settings
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled
                FROM reference_chamber_settings
                WHERE reference_id = ?
                ORDER BY chamber_number
            ''', (ref_id,))
            
            chambers = []
            for ch_row in cursor.fetchall():
                ch_num, target, threshold, tolerance, enabled = ch_row
                # Convert 1-based chamber_number to 0-based for API
                # Values are already in mbar
                chambers.append({
                    "chamber": ch_num - 1,
                    "target_pressure": float(target),  # mbar
                    "pressure_threshold": float(threshold),  # mbar
                    "pressure_tolerance": float(tolerance),  # mbar
                    "test_duration": float(test_duration) if test_duration else 90.0,
                    "enabled": bool(enabled),
                    "inspection_time": float(test_duration) / 60.0 if test_duration else 1.5
                })
            
            ref = {
                "id": barcode,
                "name": request.name or barcode,
                "description": description if description else None,
                "part_number": request.part_number,
                "chambers": chambers,
                "test_duration": test_duration if test_duration else 90,
                "created_at": created_at if created_at else None,
                "updated_at": last_modified if last_modified else None
            }
            
            return {
                "status": "success",
                "reference": ref
            }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update reference: {str(e)}")

