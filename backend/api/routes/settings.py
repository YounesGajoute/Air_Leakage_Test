"""
Settings API routes for system settings, chamber configurations, and user management
Integrates with core.roles.RoleManager for user management
"""
import json
import hashlib
import platform
import sys
import os
import time
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedDatabase, get_unified_database
from core.roles import get_role_manager
from api.middleware.permissions import require_admin, require_maintenance
from api.routes.auth import get_current_user

# Try to import TestModeManager for syncing test mode changes
try:
    from core.test_mode_manager import get_test_mode_manager, TestMode
    TEST_MODE_MANAGER_AVAILABLE = True
except ImportError:
    TEST_MODE_MANAGER_AVAILABLE = False
    get_test_mode_manager = None
    TestMode = None

router = APIRouter(prefix="/api/settings", tags=["settings"])


def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()


# ==================== Pydantic Models ====================

class SystemSettings(BaseModel):
    require_login: Optional[bool] = None
    session_timeout: Optional[int] = None
    test_mode: Optional[str] = None
    test_duration: Optional[int] = None
    calibration_method: Optional[str] = None


class SystemSettingsResponse(BaseModel):
    status: str
    settings: dict


class ChamberConfiguration(BaseModel):
    chamber: int
    enabled: bool
    pressure_target: float
    pressure_threshold: float
    pressure_tolerance: float


class ChamberSettingsRequest(BaseModel):
    chambers: List[ChamberConfiguration]


class ChamberSettingsResponse(BaseModel):
    status: str
    chambers: List[ChamberConfiguration]


class User(BaseModel):
    id: str
    username: str
    id_number: str
    role: str
    is_active: bool
    created_at: Optional[str] = None
    last_login: Optional[str] = None


class UsersResponse(BaseModel):
    status: str
    users: List[User]
    count: int


class CreateUserRequest(BaseModel):
    username: str
    id_number: str
    password: str
    role: str


class UpdateUserRequest(BaseModel):
    id_number: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class DiagnosticsResponse(BaseModel):
    status: str
    diagnostics: Dict[str, Any]


# ==================== System Settings Endpoints ====================

@router.get("/system", response_model=SystemSettingsResponse)
async def get_system_settings(db: UnifiedDatabase = Depends(get_database)):
    """Get all system settings"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT setting_key, setting_value, setting_type FROM system_settings')
            rows = cursor.fetchall()
            
            settings = {}
            for row in rows:
                key, value, value_type = row
                # Convert value based on type
                if value_type == 'boolean':
                    settings[key] = value.lower() == 'true'
                elif value_type == 'integer':
                    settings[key] = int(value)
                elif value_type == 'float':
                    settings[key] = float(value)
                elif value_type == 'json':
                    settings[key] = json.loads(value)
                else:
                    settings[key] = value
            
            # Set defaults if not present
            defaults = {
                'require_login': False,
                'session_timeout': 600,
                'test_mode': 'sequential',
                'test_duration': 90,  # Default test duration (90 seconds)
                'calibration_method': 'offset_only'
            }
            
            for key, default_value in defaults.items():
                if key not in settings:
                    settings[key] = default_value
            
            return {
                "status": "success",
                "settings": settings
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get system settings: {str(e)}")


@router.put("/system")
async def update_system_settings(
    settings: SystemSettings,
    db: UnifiedDatabase = Depends(get_database),
    user: dict = Depends(get_current_user)
):
    """Update system settings"""
    try:
        username = user.get('username', 'unknown') if user else 'unknown'
        
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Update each setting that was provided
            settings_dict = settings.dict(exclude_unset=True)
            
            # Track if test_mode is being updated
            test_mode_updated = False
            new_test_mode = None
            
            for key, value in settings_dict.items():
                # Determine value type
                if isinstance(value, bool):
                    value_type = 'boolean'
                    value_str = 'true' if value else 'false'
                elif isinstance(value, int):
                    value_type = 'integer'
                    value_str = str(value)
                elif isinstance(value, float):
                    value_type = 'float'
                    value_str = str(value)
                elif isinstance(value, (dict, list)):
                    value_type = 'json'
                    value_str = json.dumps(value)
                else:
                    value_type = 'string'
                    value_str = str(value)
                
                # Track test_mode changes for syncing with TestModeManager
                if key == 'test_mode':
                    test_mode_updated = True
                    new_test_mode = value
                
                # Insert or update
                cursor.execute('''
                    INSERT INTO system_settings (setting_key, setting_value, setting_type)
                    VALUES (?, ?, ?)
                    ON CONFLICT(setting_key) DO UPDATE SET
                        setting_value = excluded.setting_value,
                        setting_type = excluded.setting_type,
                        last_modified = CURRENT_TIMESTAMP
                ''', (key, value_str, value_type))
            
            conn.commit()
            
            # Sync test_mode with TestModeManager if it was updated
            if test_mode_updated and new_test_mode and TEST_MODE_MANAGER_AVAILABLE:
                try:
                    if get_test_mode_manager is not None:
                        mode_manager = get_test_mode_manager()
                        if mode_manager and TestMode:
                            # Ensure new_test_mode is a string
                            mode_str = str(new_test_mode).lower()
                            # Convert string to TestMode enum
                            try:
                                mode_enum = TestMode(mode_str)
                                success = mode_manager.set_mode(mode_enum, user=username)
                                if success:
                                    logger = logging.getLogger('settings')
                                    logger.info(f"Test mode synced with TestModeManager: {new_test_mode} by {username}")
                            except ValueError:
                                logger = logging.getLogger('settings')
                                logger.warning(f"Invalid test mode value: {new_test_mode}, not syncing with TestModeManager")
                except Exception as e:
                    logger = logging.getLogger('settings')
                    logger.warning(f"Failed to sync test_mode with TestModeManager: {e}")
            
            return {
                "status": "success",
                "message": "System settings updated"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update system settings: {str(e)}")


# ==================== Chamber Settings Endpoints ====================

@router.get("/chambers", response_model=ChamberSettingsResponse)
async def get_chamber_settings(db: UnifiedDatabase = Depends(get_database)):
    """Get chamber configurations"""
    try:
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled
                FROM chamber_configurations
                ORDER BY chamber_number
            ''')
            rows = cursor.fetchall()
            
            chambers = []
            for row in rows:
                chamber_num, target, threshold, tolerance, enabled = row
                chambers.append({
                    "chamber": chamber_num - 1,  # Convert to 0-based for API
                    "enabled": bool(enabled),
                    "pressure_target": float(target),
                    "pressure_threshold": float(threshold),
                    "pressure_tolerance": float(tolerance)
                })
            
            # If no chambers found, return defaults
            if not chambers:
                for i in range(3):
                    chambers.append({
                        "chamber": i,
                        "enabled": i < 2,  # First two enabled by default
                        "pressure_target": 150.0,
                        "pressure_threshold": 5.0,
                        "pressure_tolerance": 2.0
                    })
            
            return {
                "status": "success",
                "chambers": chambers
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chamber settings: {str(e)}")


@router.post("/chambers")
async def update_chamber_settings(
    request: ChamberSettingsRequest,
    db: UnifiedDatabase = Depends(get_database),
    user: dict = Depends(get_current_user)
):
    """Update chamber configurations"""
    logger = logging.getLogger('settings')
    # Ensure logger has a handler and is set to INFO level
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    
    try:
        logger.info(f"Updating chamber settings: {len(request.chambers)} chambers")
        print(f"[SETTINGS] Updating chamber settings: {len(request.chambers)} chambers")  # Also print for immediate visibility
        
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            for chamber_config in request.chambers:
                # Convert 0-based chamber index to 1-based for database
                chamber_num = chamber_config.chamber + 1
                
                logger.debug(
                    f"Saving chamber {chamber_num}: target={chamber_config.pressure_target}, "
                    f"threshold={chamber_config.pressure_threshold}, "
                    f"tolerance={chamber_config.pressure_tolerance}, "
                    f"enabled={chamber_config.enabled}"
                )
                
                cursor.execute('''
                    INSERT INTO chamber_configurations 
                        (chamber_number, pressure_target, pressure_threshold,
                         pressure_tolerance, is_enabled, last_modified)
                    VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(chamber_number) DO UPDATE SET
                        pressure_target = excluded.pressure_target,
                        pressure_threshold = excluded.pressure_threshold,
                        pressure_tolerance = excluded.pressure_tolerance,
                        is_enabled = excluded.is_enabled,
                        last_modified = CURRENT_TIMESTAMP
                ''', (
                    chamber_num,
                    chamber_config.pressure_target,
                    chamber_config.pressure_threshold,
                    chamber_config.pressure_tolerance,
                    1 if chamber_config.enabled else 0
                ))
            
            conn.commit()
            
            # Verify the save by querying back
            cursor.execute('''
                SELECT chamber_number, pressure_target, pressure_threshold,
                       pressure_tolerance, is_enabled, last_modified
                FROM chamber_configurations
                ORDER BY chamber_number
            ''')
            saved_chambers = cursor.fetchall()
            logger.info(f"Successfully saved chamber settings. Verified {len(saved_chambers)} chambers in database")
            print(f"[SETTINGS] Successfully saved chamber settings. Verified {len(saved_chambers)} chambers in database")
            for row in saved_chambers:
                logger.info(f"Database contains: chamber={row[0]}, target={row[1]}, threshold={row[2]}, tolerance={row[3]}, enabled={row[4]}")
                print(f"[SETTINGS] Database contains: chamber={row[0]}, target={row[1]}, threshold={row[2]}, tolerance={row[3]}, enabled={row[4]}")
            
            return {
                "status": "success",
                "message": "Chamber configuration updated"
            }
    except Exception as e:
        logger.error(f"Failed to update chamber settings: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to update chamber settings: {str(e)}")


# ==================== User Management Endpoints ====================

@router.get("/users", response_model=UsersResponse)
async def get_users(
    db: UnifiedDatabase = Depends(get_database),
    user: dict = Depends(require_admin)
):
    """Get all users (Admin only)"""
    try:
        # Use RoleManager to get all users via database
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT u.id, u.username, u.id_number, r.role_name, 
                       u.created_at, u.last_login, u.is_active
                FROM users u
                JOIN roles r ON u.role_id = r.id
                ORDER BY u.username
            ''')
            rows = cursor.fetchall()
            
            users = []
            for row in rows:
                users.append({
                    "id": str(row[0]),
                    "username": row[1],
                    "id_number": row[2],
                    "role": row[3],
                    "created_at": row[4] if row[4] else None,
                    "last_login": row[5] if row[5] else None,
                    "is_active": bool(row[6]) if row[6] is not None else True
                })
        
        return {
            "status": "success",
            "users": users,
            "count": len(users)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get users: {str(e)}")


@router.post("/users")
async def create_user(
    user: CreateUserRequest,
    current_user: dict = Depends(require_admin),
    role_manager = Depends(lambda: get_role_manager())
):
    """Create a new user (Admin only) - Uses RoleManager"""
    try:
        # Use RoleManager to create user
        success, error_message = role_manager.create_user(
            username=user.username,
            password=user.password,
            role=user.role,
            id_number=user.id_number
        )
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to create user: {error_message}"
            )
        
        # Get created user info to return ID
        user_info = role_manager.get_user_info(user.username)
        user_id = str(user_info['id']) if user_info else "unknown"
        
        return {
            "status": "success",
            "user_id": user_id,
            "message": "User created successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create user: {str(e)}")


@router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    updates: UpdateUserRequest,
    current_user: dict = Depends(require_admin),
    db: UnifiedDatabase = Depends(get_database),
    role_manager = Depends(lambda: get_role_manager())
):
    """Update a user (Admin only) - Uses RoleManager"""
    try:
        # Get user by ID to get username
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT username FROM users WHERE id = ?', (int(user_id),))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="User not found")
            username = row[0]
        
        # Use RoleManager to update user
        success, error_message = role_manager.update_user(
            username=username,
            password=updates.password,
            role=updates.role,
            id_number=updates.id_number
        )
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to update user: {error_message}"
            )
        
        # Handle is_active flag separately (if RoleManager doesn't support it)
        if updates.is_active is not None:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'UPDATE users SET is_active = ? WHERE username = ?',
                    (1 if updates.is_active else 0, username)
                )
                conn.commit()
        
        return {
            "status": "success",
            "user_id": user_id,
            "message": "User updated successfully"
        }
    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update user: {str(e)}")


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_admin),
    db: UnifiedDatabase = Depends(get_database),
    role_manager = Depends(lambda: get_role_manager())
):
    """Delete a user (Admin only) - Uses RoleManager"""
    try:
        # Get user by ID to get username
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT username FROM users WHERE id = ?', (int(user_id),))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="User not found")
            username = row[0]
        
        # Use RoleManager to delete user
        success = role_manager.delete_user(username)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail="Failed to delete user"
            )
        
        return {
            "status": "success",
            "user_id": user_id,
            "message": "User deleted successfully"
        }
    except HTTPException:
        raise
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.post("/users/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
    role_manager = Depends(lambda: get_role_manager())
):
    """Change password for the current logged-in user"""
    try:
        username = current_user.get('username')
        if not username:
            raise HTTPException(status_code=401, detail="User not authenticated")
        
        # Verify current password
        role = role_manager.authenticate_user(username, request.current_password)
        if not role:
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        # Update password
        success = role_manager.reset_user_password(username, request.new_password)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to change password"
            )
        
        return {
            "status": "success",
            "message": "Password changed successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to change password: {str(e)}")


# ==================== Diagnostics Endpoints ====================

@router.get("/diagnostics", response_model=DiagnosticsResponse)
async def get_diagnostics(
    db: UnifiedDatabase = Depends(get_database),
    user: dict = Depends(require_maintenance)
):
    """Get system diagnostics (MAINTENANCE or higher)"""
    try:
        diagnostics = {
            "hardware": {},
            "database": {}
        }
        
        # Hardware information
        diagnostics["hardware"] = {
            "valves": {},
            "pressure_sensors": {},
            "printer": {
                "connected": False,
                "name": None,
                "status": "unknown"
            }
        }
        
        # Try to get valve status
        try:
            from hardware.valve_controller import ValveController
            from hardware.gpio_manager import GPIOManager
            
            gpio_manager = GPIOManager()
            gpio_manager.initialize()  # Initialize GPIO before use
            valve_controller = ValveController(gpio_manager)
            
            if valve_controller:
                for chamber in range(3):
                    try:
                        inlet_state = valve_controller.get_valve_state(chamber, 'inlet')
                        outlet_state = valve_controller.get_valve_state(chamber, 'outlet')
                        empty_state = valve_controller.get_valve_state(chamber, 'empty')
                        diagnostics["hardware"]["valves"][chamber] = {
                            "inlet": inlet_state if inlet_state is not None else False,
                            "outlet": outlet_state if outlet_state is not None else False,
                            "empty": empty_state if empty_state is not None else False
                        }
                    except:
                        diagnostics["hardware"]["valves"][chamber] = {
                            "inlet": False,
                            "outlet": False,
                            "empty": False
                        }
        except Exception as e:
            diagnostics["hardware"]["valves"] = {"error": str(e)}
        
        # Try to get pressure sensor readings
        try:
            from config.constants import MOCK_HARDWARE
            
            # Use mock pressure sensor in dev mode, real sensor in production
            # If real sensor fails, fall back to mock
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
            if pressure_sensor:
                readings = {}
                for channel in range(4):
                    try:
                        reading = pressure_sensor.read_pressure(channel)
                        readings[channel] = reading
                    except:
                        readings[channel] = None
                diagnostics["hardware"]["pressure_sensors"] = readings
        except Exception as e:
            diagnostics["hardware"]["pressure_sensors"] = {"error": str(e)}
        
        # Try to get printer status
        try:
            from hardware.printer import PrinterManager
            printer_manager = PrinterManager()
            if printer_manager:
                is_available = printer_manager.is_printer_available()
                diagnostics["hardware"]["printer"] = {
                    "connected": is_available,
                    "name": None,  # PrinterManager doesn't expose printer name
                    "status": "connected" if is_available else "disconnected"
                }
        except Exception as e:
            diagnostics["hardware"]["printer"]["status"] = f"error: {str(e)}"
        
        # Database information
        try:
            db_path = db.db_path if hasattr(db, 'db_path') else None
            if db_path and os.path.exists(db_path):
                db_size = os.path.getsize(db_path)
                db_stat = os.stat(db_path)
                diagnostics["database"] = {
                    "path": db_path,
                    "size": db_size,
                    "size_mb": round(db_size / (1024 * 1024), 2),
                    "last_modified": datetime.fromtimestamp(db_stat.st_mtime).isoformat() if hasattr(datetime, 'fromtimestamp') else None,
                    "accessible": True
                }
                
                # Try to get last backup info
                try:
                    backup_dir = os.path.join(os.path.dirname(db_path), "backups")
                    if os.path.exists(backup_dir):
                        backups = [f for f in os.listdir(backup_dir) if f.endswith('.db')]
                        if backups:
                            latest_backup = max(backups, key=lambda f: os.path.getmtime(os.path.join(backup_dir, f)))
                            backup_path = os.path.join(backup_dir, latest_backup)
                            backup_time = os.path.getmtime(backup_path)
                            diagnostics["database"]["last_backup"] = datetime.fromtimestamp(backup_time).isoformat() if hasattr(datetime, 'fromtimestamp') else None
                except:
                    pass
            else:
                diagnostics["database"] = {
                    "path": "unknown",
                    "size": 0,
                    "accessible": False
                }
        except Exception as e:
            diagnostics["database"] = {
                "error": str(e),
                "accessible": False
            }
        
        return {
            "status": "success",
            "diagnostics": diagnostics
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get diagnostics: {str(e)}"
        )


# ==================== System Time Endpoints ====================

class SetSystemTimeRequest(BaseModel):
    datetime: str


@router.get("/system-time")
async def get_system_time():
    """Get current system time"""
    try:
        now = datetime.now()
        return {
            "status": "success",
            "current_time": now.isoformat(),
            "timezone": time.tzname[0] if time.tzname else None
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get system time: {str(e)}"
        )


@router.post("/system-time")
async def set_system_time(
    request: SetSystemTimeRequest,
    user: dict = Depends(require_admin)
):
    """Set system date and time (admin only)"""
    try:
        # Parse the datetime string
        try:
            dt = datetime.fromisoformat(request.datetime.replace('Z', '+00:00'))
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid datetime format. Use ISO format (YYYY-MM-DDTHH:MM:SS)"
            )
        
        # Try to use TimeManager if available
        try:
            from utils.time_manager import get_time_manager  # type: ignore[reportMissingImports]
            time_manager = get_time_manager()
            
            if time_manager:
                # Use TimeManager to set system time
                success = time_manager.set_system_time(
                    year=dt.year,
                    month=dt.month,
                    day=dt.day,
                    hour=dt.hour,
                    minute=dt.minute,
                    second=dt.second or 0
                )
                
                if success:
                    return {
                        "status": "success",
                        "message": "System time updated successfully"
                    }
                else:
                    raise HTTPException(
                        status_code=500,
                        detail="Failed to set system time"
                    )
        except ImportError:
            # Fallback: Try using system commands
            import subprocess
            import platform
            
            system = platform.system().lower()
            
            if system == 'linux':
                # Try timedatectl first (systemd-based systems)
                try:
                    dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                    result = subprocess.run(
                        ['sudo', 'timedatectl', 'set-time', dt_str],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        return {
                            "status": "success",
                            "message": "System time updated successfully"
                        }
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass
                
                # Fallback to date command
                try:
                    dt_str = dt.strftime("%Y%m%d %H:%M:%S")
                    result = subprocess.run(
                        ['sudo', 'date', '-s', dt_str],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )
                    if result.returncode == 0:
                        # Also sync to hardware clock
                        subprocess.run(['sudo', 'hwclock', '--systohc'], timeout=5)
                        return {
                            "status": "success",
                            "message": "System time updated successfully"
                        }
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass
            
            # If all methods fail, return error
            raise HTTPException(
                status_code=503,
                detail="System time management not available on this platform"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set system time: {str(e)}"
        )


# ==================== Role Tab Access Control Endpoints ====================

class RoleTabAccessResponse(BaseModel):
    status: str
    roles: Dict[str, Dict[str, Any]]


class UpdateRoleTabAccessRequest(BaseModel):
    role: str
    tabs: List[str]


def _get_default_role_tabs(role_name: str) -> Tuple[List[str], int]:
    """Get default tabs and level for a role."""
    defaults = {
        "OPERATOR": (["login", "main"], 1),
        "MAINTENANCE": (["login", "main", "settings", "calibration", "reference"], 2),
        "ADMIN": (["login", "main", "settings", "calibration", "reference"], 3),
        "NONE": (["login"], 0)
    }
    return defaults.get(role_name, ([], 0))


@router.get("/roles/tab-access", response_model=RoleTabAccessResponse)
async def get_role_tab_access(
    role_manager = Depends(lambda: get_role_manager()),
    user: dict = Depends(require_admin)
):
    """Get tab access permissions for all roles (Admin only)"""
    try:
        import logging
        logger = logging.getLogger('settings')
        
        roles = {}
        # Always return the standard roles for tab access management
        # This ensures we show all roles even if they haven't been used yet
        standard_roles = ["OPERATOR", "MAINTENANCE", "ADMIN", "NONE"]
        
        for role_name in standard_roles:
            try:
                tabs = role_manager.get_role_tab_access(role_name)
                level = role_manager.get_role_level(role_name)
                
                # Ensure tabs is a list (not None)
                if not tabs:
                    # Use defaults if no tabs found
                    tabs, level = _get_default_role_tabs(role_name)
                    logger.info(f"No tabs found for {role_name}, using defaults: {tabs}")
                
                # Ensure we have at least default tabs
                if not tabs:
                    tabs, level = _get_default_role_tabs(role_name)
                
                roles[role_name] = {
                    "level": level,
                    "tabs": tabs if isinstance(tabs, list) else [],
                    "available_tabs": ["login", "main", "settings", "calibration", "reference"]
                }
            except Exception as e:
                # If there's an error getting role info, use defaults
                logger.warning(f"Error getting role info for {role_name}: {e}, using defaults")
                
                # Get default values
                default_tabs, default_level = _get_default_role_tabs(role_name)
                
                roles[role_name] = {
                    "level": default_level,
                    "tabs": default_tabs,
                    "available_tabs": ["login", "main", "settings", "calibration", "reference"]
                }
        
        # Ensure we always return at least the standard roles
        if not roles:
            logger.warning("No roles found, initializing with defaults")
            for role_name in standard_roles:
                default_tabs, default_level = _get_default_role_tabs(role_name)
                roles[role_name] = {
                    "level": default_level,
                    "tabs": default_tabs,
                    "available_tabs": ["login", "main", "settings", "calibration", "reference"]
                }
        
        return {
            "status": "success",
            "roles": roles
        }
    except HTTPException:
        raise
    except Exception as e:
        import logging
        logger = logging.getLogger('settings')
        logger.error(f"Error getting role tab access: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get role tab access: {str(e)}")


@router.put("/roles/tab-access")
async def update_role_tab_access(
    request: UpdateRoleTabAccessRequest,
    role_manager = Depends(lambda: get_role_manager()),
    user: dict = Depends(require_admin)
):
    """Update tab access for a role (Admin only)"""
    try:
        if request.role not in ["OPERATOR", "MAINTENANCE", "ADMIN", "NONE"]:
            raise HTTPException(status_code=400, detail="Invalid role")
        
        # Validate tab names
        valid_tabs = ["login", "main", "settings", "calibration", "reference"]
        invalid_tabs = [tab for tab in request.tabs if tab not in valid_tabs]
        if invalid_tabs:
            raise HTTPException(status_code=400, detail=f"Invalid tab names: {invalid_tabs}")
        
        # Update tab access using RoleManager
        success = role_manager.set_role_tab_access(request.role, request.tabs)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to update role tab access"
            )
        
        return {
            "status": "success",
            "role": request.role,
            "tabs": request.tabs,
            "message": "Role tab access updated successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update role tab access: {str(e)}")


# ==================== Database Management Endpoints ====================

class DatabaseBackupResponse(BaseModel):
    status: str
    backup_path: Optional[str] = None
    message: str


@router.post("/database/backup", response_model=DatabaseBackupResponse)
async def backup_database(
    db: UnifiedDatabase = Depends(get_database),
    user: dict = Depends(require_admin)
):
    """Create a backup of the database (Admin only)"""
    try:
        # Create backup directory if it doesn't exist
        backup_dir = os.path.join(os.path.dirname(db.db_path), "backups")
        os.makedirs(backup_dir, exist_ok=True)
        
        # Generate backup filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"techmac_unified_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)
        
        # Create backup
        success = db.backup_database(backup_path)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to create database backup"
            )
        
        return {
            "status": "success",
            "backup_path": backup_path,
            "message": f"Database backed up successfully to {backup_filename}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to backup database: {str(e)}")

