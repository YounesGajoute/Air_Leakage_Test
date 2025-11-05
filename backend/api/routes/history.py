"""
History API routes for test history and results
"""
import csv
import io
import subprocess
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel
from datetime import datetime

import sys
import os

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedDatabase, UnifiedTestResultDB, get_unified_database

router = APIRouter(prefix="/api/history", tags=["history"])


def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()


def get_test_result_db() -> UnifiedTestResultDB:
    """Dependency to get UnifiedTestResultDB instance"""
    return UnifiedTestResultDB()


# ==================== Pydantic Models ====================

class ChamberResult(BaseModel):
    chamber: int
    enabled: bool
    pressure_target: float
    pressure_threshold: float
    pressure_tolerance: float
    final_pressure: Optional[float] = None
    result: Optional[bool] = None


class TestRecord(BaseModel):
    id: int
    timestamp: str
    operator_id: Optional[str] = None
    operator_name: Optional[str] = None
    reference: Optional[str] = None
    barcode: Optional[str] = None
    counter: Optional[int] = None
    test_mode: str
    test_duration: int
    overall_result: bool
    chambers: List[ChamberResult]


class HistoryResponse(BaseModel):
    status: str
    tests: List[TestRecord]
    total: int
    limit: int
    offset: int


class TestDetailResponse(BaseModel):
    status: str
    test: TestRecord


# ==================== History Endpoints ====================

@router.get("/tests", response_model=HistoryResponse)
async def get_test_history(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    start_date: Optional[str] = Query(None, description="Start date in ISO 8601 format"),
    end_date: Optional[str] = Query(None, description="End date in ISO 8601 format"),
    reference_id: Optional[str] = Query(None, description="Filter by reference ID"),
    operator_id: Optional[str] = Query(None, description="Filter by operator ID"),
    result: Optional[str] = Query(None, description="Filter by result: PASS or FAIL"),
    db: UnifiedDatabase = Depends(get_database)
):
    """Get test history with optional filters"""
    try:
        test_db = UnifiedTestResultDB()
        
        # Build query conditions
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        if reference_id:
            conditions.append("reference_barcode = ?")
            params.append(reference_id)
        
        if operator_id:
            conditions.append("operator_id = ?")
            params.append(operator_id)
        
        if result:
            # Convert PASS/FAIL to boolean
            overall_result = result.upper() == "PASS"
            conditions.append("overall_result = ?")
            params.append(1 if overall_result else 0)
        
        # Build WHERE clause with table prefixes
        where_parts = []
        where_params = []
        for i, condition in enumerate(conditions):
            # Replace column names with table prefixes
            if 'timestamp' in condition:
                where_parts.append(condition.replace('timestamp', 'tr.timestamp'))
            elif 'reference_barcode' in condition:
                where_parts.append(condition.replace('reference_barcode', 'tr.reference_barcode'))
            elif 'operator_id' in condition:
                where_parts.append(condition.replace('operator_id', 'tr.operator_id'))
            elif 'overall_result' in condition:
                where_parts.append(condition.replace('overall_result', 'tr.overall_result'))
            else:
                where_parts.append(condition)
            where_params.append(params[i])
        
        where_clause = " AND ".join(where_parts) if where_parts else "1=1"
        
        # Get total count
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT COUNT(*) FROM test_runs tr
                WHERE {where_clause}
            """, where_params)
            total = cursor.fetchone()[0]
            
            # Get test runs with pagination
            # Join with users table to get operator_name
            cursor.execute(f"""
                SELECT tr.id, tr.timestamp, tr.operator_id, u.username as operator_name, 
                       tr.reference_barcode as reference, tr.test_mode, tr.test_duration, tr.overall_result
                FROM test_runs tr
                LEFT JOIN users u ON tr.operator_id = u.id
                WHERE {where_clause}
                ORDER BY tr.timestamp DESC, tr.id DESC
                LIMIT ? OFFSET ?
            """, where_params + [limit, offset])
            
            rows = cursor.fetchall()
            
            tests = []
            for row in rows:
                test_id, timestamp, operator_id, operator_name, reference, \
                test_mode, test_duration, overall_result = row
                
                # Get chamber results for this test
                cursor.execute("""
                    SELECT chamber_number, is_enabled, pressure_target, pressure_threshold,
                           pressure_tolerance, final_pressure, result
                    FROM chamber_test_results
                    WHERE test_run_id = ?
                    ORDER BY chamber_number ASC
                """, (test_id,))
                
                chambers = []
                for chamber_row in cursor.fetchall():
                    chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                    chambers.append(ChamberResult(
                        chamber=chamber_num - 1,  # Convert to 0-based
                        enabled=bool(enabled),
                        pressure_target=float(target) if target else 0.0,
                        pressure_threshold=float(threshold) if threshold else 0.0,
                        pressure_tolerance=float(tolerance) if tolerance else 0.0,
                        final_pressure=float(final_pressure) if final_pressure else None,
                        result=bool(result) if result is not None else None
                    ))
                
                # Format timestamp
                if isinstance(timestamp, str):
                    timestamp_str = timestamp
                else:
                    timestamp_str = timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp)
                
                tests.append(TestRecord(
                    id=test_id,
                    timestamp=timestamp_str,
                    operator_id=str(operator_id) if operator_id else None,
                    operator_name=operator_name,
                    reference=reference,
                    barcode=None,  # Not stored in test_runs table
                    counter=None,  # Not stored in test_runs table
                    test_mode=test_mode or "manual",
                    test_duration=test_duration or 0,
                    overall_result=bool(overall_result),
                    chambers=chambers
                ))
        
        return HistoryResponse(
            status="success",
            tests=tests,
            total=total,
            limit=limit,
            offset=offset
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test history: {str(e)}"
        )


@router.get("/tests/{test_id}", response_model=TestDetailResponse)
async def get_test_details(
    test_id: int,
    db: UnifiedDatabase = Depends(get_database)
):
    """Get detailed test result by ID"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get test run with operator name
            cursor.execute("""
                SELECT tr.id, tr.timestamp, tr.operator_id, u.username as operator_name, 
                       tr.reference_barcode as reference, tr.test_mode, tr.test_duration, tr.overall_result
                FROM test_runs tr
                LEFT JOIN users u ON tr.operator_id = u.id
                WHERE tr.id = ?
            """, (test_id,))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Test not found")
            
            test_id_db, timestamp, operator_id, operator_name, reference, \
            test_mode, test_duration, overall_result = row
            
            # Get chamber results
            cursor.execute("""
                SELECT chamber_number, is_enabled, pressure_target, pressure_threshold,
                       pressure_tolerance, final_pressure, result
                FROM chamber_test_results
                WHERE test_run_id = ?
                ORDER BY chamber_number ASC
            """, (test_id_db,))
            
            chambers = []
            for chamber_row in cursor.fetchall():
                chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                chambers.append(ChamberResult(
                    chamber=chamber_num - 1,  # Convert to 0-based
                    enabled=bool(enabled),
                    pressure_target=float(target) if target else 0.0,
                    pressure_threshold=float(threshold) if threshold else 0.0,
                    pressure_tolerance=float(tolerance) if tolerance else 0.0,
                    final_pressure=float(final_pressure) if final_pressure else None,
                    result=bool(result) if result is not None else None
                ))
            
            # Format timestamp
            if isinstance(timestamp, str):
                timestamp_str = timestamp
            else:
                timestamp_str = timestamp.isoformat() if hasattr(timestamp, 'isoformat') else str(timestamp)
            
            test_record = TestRecord(
                id=test_id_db,
                timestamp=timestamp_str,
                operator_id=str(operator_id) if operator_id else None,
                operator_name=operator_name,
                reference=reference,
                barcode=None,  # Not stored in test_runs table
                counter=None,  # Not stored in test_runs table
                test_mode=test_mode or "manual",
                test_duration=test_duration or 0,
                overall_result=bool(overall_result),
                chambers=chambers
            )
        
        return TestDetailResponse(
            status="success",
            test=test_record
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test details: {str(e)}"
        )


# ==================== USB Export Endpoints ====================

class USBDeviceInfo(BaseModel):
    path: str
    label: Optional[str] = None
    filesystem: Optional[str] = None
    available: bool
    writable: bool


class USBStatusResponse(BaseModel):
    status: str
    usb_connected: bool
    devices: List[USBDeviceInfo]
    message: Optional[str] = None


class ExportToUSBRequest(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    reference_id: Optional[str] = None
    operator_id: Optional[str] = None
    result: Optional[str] = None
    usb_path: Optional[str] = None  # Optional: specify USB path, otherwise auto-detect


class ExportToUSBResponse(BaseModel):
    status: str
    success: bool
    file_path: Optional[str] = None
    message: Optional[str] = None


def find_usb_devices() -> List[USBDeviceInfo]:
    """Find available USB devices"""
    import subprocess
    import platform
    
    devices = []
    
    if platform.system().lower() != 'linux':
        return devices
    
    try:
        # Primary method: Check mount table directly for USB devices
        # This is the most reliable method as it works regardless of mount point structure
        try:
            # Try reading /proc/mounts directly (more reliable than mount command)
            try:
                with open('/proc/mounts', 'r') as f:
                    mount_lines = f.readlines()
            except Exception:
                # Fallback to mount command
                result = subprocess.run(
                    ['mount'],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                mount_lines = result.stdout.split('\n') if result.returncode == 0 else []
            
            for line in mount_lines:
                if not line.strip():
                    continue
                    
                # Parse mount line
                # Format: /dev/sda1 /media/bot/DE48-785C vfat rw,... 0 0
                # or: /dev/sda1 on /media/bot/DE48-785C type vfat (...)
                parts = line.split()
                
                # Handle /proc/mounts format
                # Format: /dev/sda1 /media/bot/DE48-785C vfat rw,... 0 0
                if len(parts) >= 3 and parts[0].startswith('/dev/sd') and parts[1].startswith('/'):
                    device_path = parts[0]  # e.g., /dev/sda1
                    mount_point = parts[1]  # e.g., /media/bot/DE48-785C
                    filesystem_type = parts[2] if len(parts) > 2 else None  # e.g., vfat
                    
                    # Skip root filesystem and system mounts
                    if mount_point == '/' or mount_point.startswith('/boot') or mount_point.startswith('/proc') or mount_point.startswith('/sys') or mount_point.startswith('/dev') or mount_point.startswith('/run'):
                        continue
                    
                    # Check if it's a USB device
                    is_usb = _is_usb_device(device_path)
                    # Fallback: assume /dev/sd* devices are USB (main disk is typically /dev/mmcblk* on Raspberry Pi)
                    if not is_usb:
                        # On Raspberry Pi, main disk is usually mmcblk, so sd* is likely USB
                        # But be cautious - if udevadm fails, we'll still check
                        is_usb = True  # Assume USB for /dev/sd* devices
                    
                    if is_usb and os.path.exists(mount_point):
                        label = os.path.basename(mount_point) or device_path.split('/')[-1]
                        device_info = _get_device_info(mount_point, label, filesystem_type)
                        if device_info and not any(d.path == mount_point for d in devices):
                            devices.append(device_info)
                
                # Handle mount command format: /dev/sda1 on /media/bot/DE48-785C type vfat
                elif len(parts) >= 4 and parts[0].startswith('/dev/sd') and parts[1] == 'on':
                    device_path = parts[0]  # e.g., /dev/sda1
                    mount_point = parts[2]  # e.g., /media/bot/DE48-785C
                    
                    # Skip root filesystem and system mounts
                    if mount_point == '/' or mount_point.startswith('/boot') or mount_point.startswith('/proc') or mount_point.startswith('/sys') or mount_point.startswith('/dev') or mount_point.startswith('/run'):
                        continue
                    
                    # Check if it's a USB device
                    is_usb = _is_usb_device(device_path)
                    # Fallback: assume /dev/sd* devices are USB (main disk is typically /dev/mmcblk* on Raspberry Pi)
                    if not is_usb:
                        is_usb = True  # Assume USB for /dev/sd* devices
                    
                    if is_usb and os.path.exists(mount_point):
                        label = os.path.basename(mount_point) or device_path.split('/')[-1]
                        # Try to extract filesystem from mount line (format: ... type vfat ...)
                        filesystem_type = None
                        if 'type' in parts:
                            type_idx = parts.index('type')
                            if type_idx + 1 < len(parts):
                                filesystem_type = parts[type_idx + 1]
                        device_info = _get_device_info(mount_point, label, filesystem_type)
                        if device_info and not any(d.path == mount_point for d in devices):
                            devices.append(device_info)
        except Exception as e:
            # Fallback to directory scanning if mount command fails
            import logging
            logging.getLogger('history').debug(f"Error reading mount table: {e}")
            pass
        
        # Secondary method: Scan all mount points for USB devices
        # This is a fallback if mount table parsing doesn't work
        if len(devices) == 0:
            # Check common mount point directories
            mount_dirs = ['/media', '/mnt']
            
            for base_path in mount_dirs:
                if not os.path.exists(base_path):
                    continue
                    
                # Check direct children first
                try:
                    for item in os.listdir(base_path):
                        full_path = os.path.join(base_path, item)
                        if not os.path.isdir(full_path):
                            continue
                        
                        # Check if it's a mount point
                        if _is_mount_point(full_path):
                            device_info = _get_device_info(full_path, item, None)
                            if device_info and _is_usb_device_from_path(full_path):
                                if not any(d.path == full_path for d in devices):
                                    devices.append(device_info)
                        else:
                            # Check subdirectories (e.g., /media/bot/DE48-785C)
                            try:
                                for sub_item in os.listdir(full_path):
                                    sub_path = os.path.join(full_path, sub_item)
                                    if os.path.isdir(sub_path) and _is_mount_point(sub_path):
                                        device_info = _get_device_info(sub_path, sub_item, None)
                                        if device_info and _is_usb_device_from_path(sub_path):
                                            if not any(d.path == sub_path for d in devices):
                                                devices.append(device_info)
                            except PermissionError:
                                continue
                            except Exception:
                                continue
                except PermissionError:
                    continue
                except Exception:
                    continue
        
        return devices
    except Exception as e:
        return devices


def _is_mount_point(path: str) -> bool:
    """Check if a path is a mount point"""
    try:
        result = subprocess.run(
            ['mountpoint', '-q', path],
            capture_output=True,
            timeout=1
        )
        return result.returncode == 0
    except Exception:
        # Fallback: check if df shows it as a separate filesystem
        try:
            result = subprocess.run(
                ['df', path],
                capture_output=True,
                text=True,
                timeout=1
            )
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    # Check if it's mounted from /dev/sd* (USB device)
                    parts = lines[1].split()
                    if len(parts) > 0 and '/dev/sd' in parts[0]:
                        return True
        except Exception:
            pass
        return False


def _is_usb_device(device_path: str) -> bool:
    """Check if a device path is a USB device"""
    try:
        result = subprocess.run(
            ['udevadm', 'info', device_path],
            capture_output=True,
            text=True,
            timeout=2
        )
        if result.returncode == 0:
            return 'ID_BUS=usb' in result.stdout
    except Exception:
        pass
    return False


def _is_usb_device_from_path(mount_point: str) -> bool:
    """Check if a mount point is from a USB device by checking the underlying device"""
    try:
        # Get the device path from df
        result = subprocess.run(
            ['df', mount_point],
            capture_output=True,
            text=True,
            timeout=1
        )
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                parts = lines[1].split()
                if len(parts) > 0 and '/dev/sd' in parts[0]:
                    device_path = parts[0]
                    return _is_usb_device(device_path)
    except Exception:
        pass
    return False


def _get_device_info(path: str, label: str, filesystem_type: Optional[str] = None) -> Optional[USBDeviceInfo]:
    """Get device information for a mount point"""
    try:
        if not os.path.exists(path) or not os.path.isdir(path):
            return None
        
        # Check if writable
        writable = os.access(path, os.W_OK)
        
        # Get filesystem type (use provided type or try to detect)
        filesystem = filesystem_type
        if not filesystem:
            try:
                result = subprocess.run(
                    ['df', '-T', path],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if result.returncode == 0 and result.stdout:
                    lines = result.stdout.strip().split('\n')
                    # Skip header line, get the data line
                    for line in lines[1:]:
                        if line.strip():
                            parts = line.split()
                            if len(parts) >= 2:
                                # parts[0] = device, parts[1] = filesystem type
                                filesystem = parts[1]
                                break
            except Exception as e:
                # Silently fail - filesystem type is optional
                pass
        
        return USBDeviceInfo(
            path=path,
            label=label,
            filesystem=filesystem,
            available=True,
            writable=writable
        )
    except Exception:
        return None


@router.get("/usb/status", response_model=USBStatusResponse)
async def get_usb_status():
    """Get USB device status"""
    try:
        devices = find_usb_devices()
        usb_connected = len(devices) > 0
        
        return USBStatusResponse(
            status="success",
            usb_connected=usb_connected,
            devices=devices,
            message="USB device found" if usb_connected else "No USB device detected. Please insert a USB drive."
        )
    except Exception as e:
        return USBStatusResponse(
            status="error",
            usb_connected=False,
            devices=[],
            message=f"Error checking USB status: {str(e)}"
        )


@router.post("/usb/export", response_model=ExportToUSBResponse)
async def export_to_usb(
    request: ExportToUSBRequest,
    db: UnifiedDatabase = Depends(get_database)
):
    """Export test history to USB device"""
    try:
        # Find USB device
        usb_path = None
        
        if request.usb_path:
            # Use specified path if provided
            if os.path.exists(request.usb_path) and os.access(request.usb_path, os.W_OK):
                usb_path = request.usb_path
            else:
                return ExportToUSBResponse(
                    status="error",
                    success=False,
                    message=f"Specified USB path is not accessible: {request.usb_path}"
                )
        else:
            # Auto-detect USB
            devices = find_usb_devices()
            if not devices:
                return ExportToUSBResponse(
                    status="error",
                    success=False,
                    message="No USB device detected. Please insert a USB drive and try again."
                )
            
            # Use first available writable device
            for device in devices:
                if device.writable and device.available:
                    usb_path = device.path
                    break
            
            if not usb_path:
                return ExportToUSBResponse(
                    status="error",
                    success=False,
                    message="No writable USB device found."
                )
        
        # Build query conditions (same as export_history_csv)
        conditions = []
        params = []
        
        if request.start_date:
            conditions.append("timestamp >= ?")
            params.append(request.start_date)
        
        if request.end_date:
            conditions.append("timestamp <= ?")
            params.append(request.end_date)
        
        if request.reference_id:
            conditions.append("reference_barcode = ?")
            params.append(request.reference_id)
        
        if request.operator_id:
            conditions.append("operator_id = ?")
            params.append(request.operator_id)
        
        if request.result:
            overall_result = request.result.upper() == "PASS"
            conditions.append("overall_result = ?")
            params.append(1 if overall_result else 0)
        
        # Build WHERE clause
        where_parts = []
        where_params = []
        for i, condition in enumerate(conditions):
            if 'timestamp' in condition:
                where_parts.append(condition.replace('timestamp', 'tr.timestamp'))
            elif 'reference_barcode' in condition:
                where_parts.append(condition.replace('reference_barcode', 'tr.reference_barcode'))
            elif 'operator_id' in condition:
                where_parts.append(condition.replace('operator_id', 'tr.operator_id'))
            elif 'overall_result' in condition:
                where_parts.append(condition.replace('overall_result', 'tr.overall_result'))
            else:
                where_parts.append(condition)
            where_params.append(params[i])
        
        where_clause = " AND ".join(where_parts) if where_parts else "1=1"
        
        # Get all test runs matching filters
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT tr.id, tr.timestamp, tr.operator_id, u.username as operator_name, 
                       tr.reference_barcode as reference, tr.test_mode, tr.test_duration, tr.overall_result
                FROM test_runs tr
                LEFT JOIN users u ON tr.operator_id = u.id
                WHERE {where_clause}
                ORDER BY tr.timestamp DESC, tr.id DESC
            """, where_params)
            
            rows = cursor.fetchall()
            
            if not rows:
                return ExportToUSBResponse(
                    status="error",
                    success=False,
                    message="No test data found matching the specified filters."
                )
            
            # Generate filename with timestamp
            timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"test_history_export_{timestamp_str}.csv"
            file_path = os.path.join(usb_path, filename)
            
            # Create CSV file
            with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write header
                writer.writerow([
                    'Test ID', 'Timestamp', 'Operator ID', 'Operator Name', 'Reference',
                    'Test Mode', 'Duration (s)', 'Overall Result',
                    'Chamber', 'Chamber Enabled', 'Pressure Target', 'Pressure Threshold',
                    'Pressure Tolerance', 'Final Pressure', 'Chamber Result'
                ])
                
                # Write data (flattened - one row per chamber)
                for row in rows:
                    test_id, timestamp, operator_id, operator_name, reference, \
                    test_mode, test_duration, overall_result = row
                    
                    # Get chamber results
                    cursor.execute("""
                        SELECT chamber_number, is_enabled, pressure_target, pressure_threshold,
                               pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number ASC
                    """, (test_id,))
                    
                    chambers = cursor.fetchall()
                    
                    if chambers:
                        for chamber_row in chambers:
                            chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                            writer.writerow([
                                test_id,
                                timestamp,
                                operator_id,
                                operator_name or '',
                                reference or '',
                                test_mode or 'manual',
                                test_duration or 0,
                                'PASS' if overall_result else 'FAIL',
                                chamber_num - 1,  # 0-based for display
                                'Yes' if enabled else 'No',
                                f"{target:.3f}" if target else '0.000',
                                f"{threshold:.3f}" if threshold else '0.000',
                                f"{tolerance:.3f}" if tolerance else '0.000',
                                f"{final_pressure:.3f}" if final_pressure else '',
                                'PASS' if result else 'FAIL'
                            ])
                    else:
                        # No chamber data - write test-level row
                        writer.writerow([
                            test_id,
                            timestamp,
                            operator_id,
                            operator_name or '',
                            reference or '',
                            test_mode or 'manual',
                            test_duration or 0,
                            'PASS' if overall_result else 'FAIL',
                            '', '', '', '', '', '', ''
                        ])
        
        return ExportToUSBResponse(
            status="success",
            success=True,
            file_path=file_path,
            message=f"Successfully exported {len(rows)} test records to USB device."
        )
        
    except PermissionError:
        return ExportToUSBResponse(
            status="error",
            success=False,
            message="Permission denied. Cannot write to USB device."
        )
    except Exception as e:
        return ExportToUSBResponse(
            status="error",
            success=False,
            message=f"Failed to export to USB: {str(e)}"
        )


# ==================== Export Endpoints (Legacy - for browser downloads) ====================

@router.get("/export/csv")
async def export_history_csv(
    start_date: Optional[str] = Query(None, description="Start date in ISO 8601 format"),
    end_date: Optional[str] = Query(None, description="End date in ISO 8601 format"),
    reference_id: Optional[str] = Query(None, description="Filter by reference ID"),
    operator_id: Optional[str] = Query(None, description="Filter by operator ID"),
    result: Optional[str] = Query(None, description="Filter by result: PASS or FAIL"),
    db: UnifiedDatabase = Depends(get_database)
):
    """Export test history to CSV format"""
    try:
        # Build query conditions (same as get_test_history)
        conditions = []
        params = []
        
        if start_date:
            conditions.append("timestamp >= ?")
            params.append(start_date)
        
        if end_date:
            conditions.append("timestamp <= ?")
            params.append(end_date)
        
        if reference_id:
            conditions.append("reference_barcode = ?")
            params.append(reference_id)
        
        if operator_id:
            conditions.append("operator_id = ?")
            params.append(operator_id)
        
        if result:
            overall_result = result.upper() == "PASS"
            conditions.append("overall_result = ?")
            params.append(1 if overall_result else 0)
        
        # Build WHERE clause with table prefixes
        where_parts = []
        where_params = []
        for i, condition in enumerate(conditions):
            if 'timestamp' in condition:
                where_parts.append(condition.replace('timestamp', 'tr.timestamp'))
            elif 'reference_barcode' in condition:
                where_parts.append(condition.replace('reference_barcode', 'tr.reference_barcode'))
            elif 'operator_id' in condition:
                where_parts.append(condition.replace('operator_id', 'tr.operator_id'))
            elif 'overall_result' in condition:
                where_parts.append(condition.replace('overall_result', 'tr.overall_result'))
            else:
                where_parts.append(condition)
            where_params.append(params[i])
        
        where_clause = " AND ".join(where_parts) if where_parts else "1=1"
        
        # Get all test runs matching filters
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"""
                SELECT tr.id, tr.timestamp, tr.operator_id, u.username as operator_name, 
                       tr.reference_barcode as reference, tr.test_mode, tr.test_duration, tr.overall_result
                FROM test_runs tr
                LEFT JOIN users u ON tr.operator_id = u.id
                WHERE {where_clause}
                ORDER BY tr.timestamp DESC, tr.id DESC
            """, where_params)
            
            rows = cursor.fetchall()
            
            # Create CSV in memory
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow([
                'Test ID', 'Timestamp', 'Operator ID', 'Operator Name', 'Reference',
                'Test Mode', 'Duration (s)', 'Overall Result',
                'Chamber', 'Chamber Enabled', 'Pressure Target', 'Pressure Threshold',
                'Pressure Tolerance', 'Final Pressure', 'Chamber Result'
            ])
            
            # Write data (flattened - one row per chamber)
            for row in rows:
                test_id, timestamp, operator_id, operator_name, reference, \
                test_mode, test_duration, overall_result = row
                
                # Get chamber results
                cursor.execute("""
                    SELECT chamber_number, is_enabled, pressure_target, pressure_threshold,
                           pressure_tolerance, final_pressure, result
                    FROM chamber_test_results
                    WHERE test_run_id = ?
                    ORDER BY chamber_number ASC
                """, (test_id,))
                
                chambers = cursor.fetchall()
                
                if chambers:
                    for chamber_row in chambers:
                        chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                        writer.writerow([
                            test_id,
                            timestamp,
                            operator_id,
                            operator_name or '',
                            reference or '',
                            test_mode or 'manual',
                            test_duration or 0,
                            'PASS' if overall_result else 'FAIL',
                            chamber_num - 1,  # 0-based for display
                            'Yes' if enabled else 'No',
                            f"{target:.3f}" if target else '0.000',
                            f"{threshold:.3f}" if threshold else '0.000',
                            f"{tolerance:.3f}" if tolerance else '0.000',
                            f"{final_pressure:.3f}" if final_pressure else '',
                            'PASS' if result else 'FAIL'
                        ])
                else:
                    # No chamber data - write test-level row
                    writer.writerow([
                        test_id,
                        timestamp,
                        operator_id,
                        operator_name or '',
                        reference or '',
                        test_mode or 'manual',
                        test_duration or 0,
                        'PASS' if overall_result else 'FAIL',
                        '', '', '', '', '', '', ''
                    ])
        
        # Return CSV as response
        output.seek(0)
        csv_content = output.getvalue()
        
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=test_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export CSV: {str(e)}"
        )


@router.get("/export/pdf/{test_id}")
async def export_test_pdf(
    test_id: int,
    db: UnifiedDatabase = Depends(get_database)
):
    """Export single test result to PDF format"""
    try:
        # Get test details (reuse get_test_details logic)
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT tr.id, tr.timestamp, tr.operator_id, u.username as operator_name, 
                       tr.reference_barcode as reference, tr.test_mode, tr.test_duration, tr.overall_result
                FROM test_runs tr
                LEFT JOIN users u ON tr.operator_id = u.id
                WHERE tr.id = ?
            """, (test_id,))
            
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Test not found")
            
            test_id_db, timestamp, operator_id, operator_name, reference, \
            test_mode, test_duration, overall_result = row
            
            # Get chamber results
            cursor.execute("""
                SELECT chamber_number, is_enabled, pressure_target, pressure_threshold,
                       pressure_tolerance, final_pressure, result
                FROM chamber_test_results
                WHERE test_run_id = ?
                ORDER BY chamber_number ASC
            """, (test_id_db,))
            
            chambers = cursor.fetchall()
        
        # Generate simple PDF using reportlab (if available) or return HTML
        try:
            from reportlab.lib.pagesizes import letter  # type: ignore[reportMissingModuleSource]
            from reportlab.lib import colors  # type: ignore[reportMissingModuleSource]
            from reportlab.lib.units import inch  # type: ignore[reportMissingModuleSource]
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer  # type: ignore[reportMissingModuleSource]
            from reportlab.lib.styles import getSampleStyleSheet  # type: ignore[reportMissingModuleSource]
            from io import BytesIO
            
            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=letter)
            elements = []
            styles = getSampleStyleSheet()
            
            # Title
            title = Paragraph(f"Test Result Report - Test ID: {test_id_db}", styles['Title'])
            elements.append(title)
            elements.append(Spacer(1, 0.2*inch))
            
            # Test information
            test_info = [
                ['Test ID:', str(test_id_db)],
                ['Timestamp:', str(timestamp)],
                ['Operator:', operator_name or f'ID: {operator_id}'],
                ['Reference:', reference or 'N/A'],
                ['Test Mode:', test_mode or 'manual'],
                ['Duration:', f'{test_duration} seconds'],
                ['Overall Result:', 'PASS' if overall_result else 'FAIL']
            ]
            
            info_table = Table(test_info, colWidths=[2*inch, 4*inch])
            info_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(info_table)
            elements.append(Spacer(1, 0.3*inch))
            
            # Chamber results
            if chambers:
                chamber_header = Paragraph("Chamber Results", styles['Heading2'])
                elements.append(chamber_header)
                elements.append(Spacer(1, 0.1*inch))
                
                chamber_data = [['Chamber', 'Enabled', 'Target', 'Threshold', 'Tolerance', 'Final Pressure', 'Result']]
                for chamber_row in chambers:
                    chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                    chamber_data.append([
                        str(chamber_num - 1),
                        'Yes' if enabled else 'No',
                        f"{target:.3f}" if target else '0.000',
                        f"{threshold:.3f}" if threshold else '0.000',
                        f"{tolerance:.3f}" if tolerance else '0.000',
                        f"{final_pressure:.3f}" if final_pressure else 'N/A',
                        'PASS' if result else 'FAIL'
                    ])
                
                chamber_table = Table(chamber_data, colWidths=[0.7*inch, 0.7*inch, 0.8*inch, 0.8*inch, 0.8*inch, 1*inch, 0.7*inch])
                chamber_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 9)
                ]))
                elements.append(chamber_table)
            
            # Build PDF
            doc.build(elements)
            buffer.seek(0)
            
            return Response(
                content=buffer.getvalue(),
                media_type="application/pdf",
                headers={
                    "Content-Disposition": f"attachment; filename=test_result_{test_id_db}.pdf"
                }
            )
        except ImportError:
            # Fallback to HTML if reportlab not available
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Test Result - {test_id_db}</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 20px; }}
                    h1 {{ color: #333; }}
                    table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                    th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                    th {{ background-color: #4CAF50; color: white; }}
                    tr:nth-child(even) {{ background-color: #f2f2f2; }}
                </style>
            </head>
            <body>
                <h1>Test Result Report</h1>
                <h2>Test ID: {test_id_db}</h2>
                <table>
                    <tr><th>Field</th><th>Value</th></tr>
                    <tr><td>Timestamp</td><td>{timestamp}</td></tr>
                    <tr><td>Operator</td><td>{operator_name or f'ID: {operator_id}'}</td></tr>
                    <tr><td>Reference</td><td>{reference or 'N/A'}</td></tr>
                    <tr><td>Test Mode</td><td>{test_mode or 'manual'}</td></tr>
                    <tr><td>Duration</td><td>{test_duration} seconds</td></tr>
                    <tr><td>Overall Result</td><td>{'PASS' if overall_result else 'FAIL'}</td></tr>
                </table>
                <h2>Chamber Results</h2>
                <table>
                    <tr>
                        <th>Chamber</th><th>Enabled</th><th>Target</th><th>Threshold</th>
                        <th>Tolerance</th><th>Final Pressure</th><th>Result</th>
                    </tr>
            """
            
            for chamber_row in chambers:
                chamber_num, enabled, target, threshold, tolerance, final_pressure, result = chamber_row
                html_content += f"""
                    <tr>
                        <td>{chamber_num - 1}</td>
                        <td>{'Yes' if enabled else 'No'}</td>
                        <td>{target:.3f if target else '0.000'}</td>
                        <td>{threshold:.3f if threshold else '0.000'}</td>
                        <td>{tolerance:.3f if tolerance else '0.000'}</td>
                        <td>{final_pressure:.3f if final_pressure else 'N/A'}</td>
                        <td>{'PASS' if result else 'FAIL'}</td>
                    </tr>
                """
            
            html_content += """
                </table>
            </body>
            </html>
            """
            
            return Response(
                content=html_content,
                media_type="text/html",
                headers={
                    "Content-Disposition": f"attachment; filename=test_result_{test_id_db}.html"
                }
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export PDF: {str(e)}"
        )

