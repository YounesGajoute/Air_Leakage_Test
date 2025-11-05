"""
Scan Mode Management API routes
Integrates with core.scan_mode_manager.ScanModeManager
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
import os

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

# Import permission middleware
try:
    from api.middleware.permissions import require_admin
    PERMISSIONS_AVAILABLE = True
except ImportError:
    PERMISSIONS_AVAILABLE = False
    async def require_admin():
        return {}

from core.scan_mode_manager import (
    ScanMode,
    ScanModeManager,
    create_scan_mode_manager
)

router = APIRouter(prefix="/api/scan-mode", tags=["scan-mode"])

# Singleton instance
_scan_mode_manager = None

def get_scan_mode_manager() -> ScanModeManager:
    """Get singleton ScanModeManager instance"""
    global _scan_mode_manager
    if _scan_mode_manager is None:
        config_path = os.path.join(backend_dir, "config", "scan_mode.json")
        _scan_mode_manager = create_scan_mode_manager(config_path)
    return _scan_mode_manager


# ==================== Pydantic Models ====================

class ScanModeResponse(BaseModel):
    status: str
    current_mode: str
    mode_description: str
    validation_enabled: bool
    sequential_enforced: bool
    duplicate_blocking: bool
    auto_reset: bool
    emergency_bypass: bool


class SetScanModeRequest(BaseModel):
    mode: str  # "simple" or "counter"


class SetScanModeResponse(BaseModel):
    status: str
    previous_mode: str
    current_mode: str
    message: str


class ValidationRulesResponse(BaseModel):
    status: str
    rules: dict


class EmergencyBypassRequest(BaseModel):
    reason: str
    admin_user: Optional[str] = None  # Optional, will use authenticated user if not provided


# ==================== Scan Mode Endpoints ====================

@router.get("", response_model=ScanModeResponse)
async def get_scan_mode():
    """Get current scan mode and settings"""
    try:
        mode_manager = get_scan_mode_manager()
        current_mode = mode_manager.get_mode()
        
        return {
            "status": "success",
            "current_mode": current_mode.value,
            "mode_description": mode_manager.get_mode_description(),
            "validation_enabled": mode_manager.is_validation_enabled(),
            "sequential_enforced": mode_manager.is_sequential_enforced(),
            "duplicate_blocking": mode_manager.is_duplicate_blocking_enabled(),
            "auto_reset": mode_manager.is_auto_reset_enabled(),
            "emergency_bypass": mode_manager.is_emergency_bypass_active()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get scan mode: {str(e)}"
        )


@router.post("", response_model=SetScanModeResponse)
async def set_scan_mode(
    request: SetScanModeRequest,
    user: dict = Depends(require_admin)
):
    """Set scan mode (admin only)"""
    try:
        mode_manager = get_scan_mode_manager()
        
        # Validate mode
        try:
            new_mode = ScanMode(request.mode.lower())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid scan mode: {request.mode}. Must be 'simple' or 'counter'"
            )
        
        admin_user = user.get('username', 'unknown')
        previous_mode = mode_manager.get_mode()
        success = mode_manager.set_mode(new_mode, admin_user=admin_user)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to set scan mode"
            )
        
        return {
            "status": "success",
            "previous_mode": previous_mode.value,
            "current_mode": new_mode.value,
            "message": f"Scan mode changed from {previous_mode.value} to {new_mode.value}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set scan mode: {str(e)}"
        )


@router.get("/validation-rules", response_model=ValidationRulesResponse)
async def get_validation_rules():
    """Get current validation rules"""
    try:
        mode_manager = get_scan_mode_manager()
        rules = mode_manager.get_validation_rules()
        
        return {
            "status": "success",
            "rules": rules
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get validation rules: {str(e)}"
        )


@router.post("/enable-counter-mode", response_model=dict)
async def enable_counter_mode(
    user: dict = Depends(require_admin)
):
    """Enable counter mode (full validation) - Admin only"""
    try:
        mode_manager = get_scan_mode_manager()
        admin_user = user.get('username', 'unknown')
        success = mode_manager.enable_counter_mode(admin_user=admin_user)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to enable counter mode"
            )
        
        return {
            "status": "success",
            "message": "Counter mode enabled",
            "current_mode": mode_manager.get_mode().value
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to enable counter mode: {str(e)}"
        )


@router.post("/enable-simple-mode", response_model=dict)
async def enable_simple_mode(
    user: dict = Depends(require_admin)
):
    """Enable simple mode (legacy, no validation) - Admin only"""
    try:
        mode_manager = get_scan_mode_manager()
        admin_user = user.get('username', 'unknown')
        success = mode_manager.enable_simple_mode(admin_user=admin_user)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to enable simple mode"
            )
        
        return {
            "status": "success",
            "message": "Simple mode enabled",
            "current_mode": mode_manager.get_mode().value
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to enable simple mode: {str(e)}"
        )


@router.post("/emergency-bypass", response_model=dict)
async def enable_emergency_bypass(
    request: EmergencyBypassRequest,
    user: dict = Depends(require_admin)
):
    """Enable emergency bypass (disables all validation) - Admin only"""
    try:
        mode_manager = get_scan_mode_manager()
        # Use authenticated user's username, fallback to request.admin_user, then 'unknown'
        admin_user = user.get('username') or request.admin_user or 'unknown'
        success = mode_manager.enable_emergency_bypass(
            admin_user=admin_user,
            reason=request.reason
        )
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to enable emergency bypass"
            )
        
        return {
            "status": "success",
            "message": "Emergency bypass enabled",
            "warning": "ALL COUNTER VALIDATION DISABLED",
            "reason": request.reason,
            "admin_user": admin_user
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to enable emergency bypass: {str(e)}"
        )


@router.post("/disable-emergency-bypass", response_model=dict)
async def disable_emergency_bypass(
    user: dict = Depends(require_admin)
):
    """Disable emergency bypass (return to normal operation) - Admin only"""
    try:
        mode_manager = get_scan_mode_manager()
        admin_user = user.get('username', 'unknown')
        success = mode_manager.disable_emergency_bypass(admin_user=admin_user)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to disable emergency bypass"
            )
        
        return {
            "status": "success",
            "message": "Emergency bypass disabled",
            "current_mode": mode_manager.get_mode().value,
            "validation_enabled": mode_manager.is_validation_enabled()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to disable emergency bypass: {str(e)}"
        )


@router.get("/should-validate-counter", response_model=dict)
async def should_validate_counter():
    """Check if counter validation should be performed"""
    try:
        mode_manager = get_scan_mode_manager()
        should_validate = mode_manager.should_validate_counter()
        
        return {
            "status": "success",
            "should_validate_counter": should_validate,
            "current_mode": mode_manager.get_mode().value,
            "emergency_bypass": mode_manager.is_emergency_bypass_active()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check validation requirement: {str(e)}"
        )

