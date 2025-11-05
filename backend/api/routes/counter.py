"""
Counter API routes
Integrates with core.global_counter_manager.GlobalCounterManager
and core.quality_override_system.QualityOverrideSystem
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

import sys
import os

# Add backend directory to path to import database module
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedUserDB
from api.routes.auth import get_current_user

# Import core modules
try:
    from core.global_counter_manager import (
        GlobalCounterManager,
        create_counter_manager,
        CounterValidationError,
        ValidationResult
    )
    from core.quality_override_system import (
        QualityOverrideSystem,
        create_override_system
    )
    from core.scan_mode_manager import create_scan_mode_manager
    COUNTER_MANAGER_AVAILABLE = True
except ImportError as e:
    import logging
    logging.warning(f"Counter modules not available: {e}")
    COUNTER_MANAGER_AVAILABLE = False

router = APIRouter(prefix="/api/counter", tags=["counter"])

# Singleton instances
_counter_manager_instance = None
_override_system_instance = None


def get_counter_manager() -> Optional[GlobalCounterManager]:
    """Get GlobalCounterManager instance"""
    global _counter_manager_instance
    if not COUNTER_MANAGER_AVAILABLE:
        return None
    
    if _counter_manager_instance is None:
        db_path = os.path.join(backend_dir, "data", "techmac_counter.db")
        _counter_manager_instance = create_counter_manager(db_path)
    return _counter_manager_instance


def get_override_system() -> Optional[QualityOverrideSystem]:
    """Get QualityOverrideSystem instance"""
    global _override_system_instance
    if not COUNTER_MANAGER_AVAILABLE:
        return None
    
    if _override_system_instance is None:
        db_path = os.path.join(backend_dir, "data", "techmac_counter.db")
        _override_system_instance = create_override_system(db_path)
    return _override_system_instance


def get_user_db() -> UnifiedUserDB:
    """Dependency to get UnifiedUserDB instance"""
    return UnifiedUserDB()


# ==================== Pydantic Models ====================

class CounterStateResponse(BaseModel):
    status: str
    current_counter: int
    last_barcode: Optional[str] = None
    last_reference_id: Optional[str] = None
    last_scan_time: Optional[str] = None
    scans_today: int
    reset_count: int
    expected_next: int


class CounterValidationRequest(BaseModel):
    barcode: str
    user_id: str
    username: str


class CounterValidationResponse(BaseModel):
    status: str
    valid: bool
    barcode: str
    reference_id: Optional[str] = None
    counter_value: Optional[int] = None
    message: Optional[str] = None
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    expected_counter: Optional[int] = None
    scanned_counter: Optional[int] = None
    can_override: Optional[bool] = None


class OverrideRequest(BaseModel):
    barcode: str
    operator_user_id: str
    operator_username: str
    quality_username: str
    quality_password: str
    reason: str
    comment: Optional[str] = None


class OverrideResponse(BaseModel):
    status: str
    valid: bool
    override_applied: bool
    barcode: str
    reference_id: Optional[str] = None
    counter_value: Optional[int] = None
    message: Optional[str] = None
    override_record: Optional[dict] = None


@router.get("/statistics", response_model=dict)
async def get_counter_statistics():
    """Get counter system statistics"""
    try:
        counter_manager = get_counter_manager()
        
        if counter_manager is None:
            raise HTTPException(
                status_code=503,
                detail="Counter management system not available"
            )
        
        stats = counter_manager.get_statistics()
        
        return {
            "status": "success",
            "statistics": stats
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get counter statistics: {str(e)}"
        )


@router.get("/history", response_model=dict)
async def get_scan_history(limit: int = 100, offset: int = 0):
    """Get scan history"""
    try:
        counter_manager = get_counter_manager()
        
        if counter_manager is None:
            raise HTTPException(
                status_code=503,
                detail="Counter management system not available"
            )
        
        history = counter_manager.get_scan_history(limit=limit, offset=offset)
        
        return {
            "status": "success",
            "scans": history,
            "count": len(history)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get scan history: {str(e)}"
        )


@router.get("/override-history", response_model=dict)
async def get_override_history(limit: int = 100, offset: int = 0):
    """Get override history"""
    try:
        override_system = get_override_system()
        
        if override_system is None:
            raise HTTPException(
                status_code=503,
                detail="Override system not available"
            )
        
        history = override_system.get_override_history(limit=limit, offset=offset)
        
        return {
            "status": "success",
            "overrides": history,
            "count": len(history)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get override history: {str(e)}"
        )


# ==================== Counter Endpoints ====================

@router.get("/status", response_model=CounterStateResponse)
async def get_counter_status():
    """Get current counter status using GlobalCounterManager"""
    try:
        counter_manager = get_counter_manager()
        
        if counter_manager is None:
            raise HTTPException(
                status_code=503,
                detail="Counter management system not available"
            )
        
        state = counter_manager.get_counter_state()
        expected_next = counter_manager.get_expected_counter()
        
        # Get statistics for scans today
        stats = counter_manager.get_statistics()
        scans_today = stats.get('scans_today', 0)
        reset_count = stats.get('reset_count', 0)
        
        return {
            "status": "success",
            "current_counter": state['current_counter'],
            "last_barcode": state.get('last_barcode'),
            "last_reference_id": state.get('last_reference_id'),
            "last_scan_time": state.get('last_updated'),
            "scans_today": scans_today,
            "reset_count": reset_count,
            "expected_next": expected_next
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get counter status: {str(e)}")


@router.post("/validate", response_model=CounterValidationResponse)
async def validate_counter(
    request: CounterValidationRequest
):
    """Validate counter sequence from barcode using GlobalCounterManager"""
    try:
        counter_manager = get_counter_manager()
        override_system = get_override_system()
        
        if counter_manager is None:
            return CounterValidationResponse(
                status="error",
                valid=False,
                barcode=request.barcode,
                error_type="system_error",
                error_message="Counter management system not available",
                can_override=False
            )
        
        # Check scan mode to determine if validation should be performed
        scan_mode_manager = create_scan_mode_manager()
        if not scan_mode_manager.should_validate_counter():
            # In simple mode or emergency bypass - accept any barcode
            return CounterValidationResponse(
                status="success",
                valid=True,
                barcode=request.barcode,
                message="Barcode accepted (validation disabled)",
                can_override=False
            )
        
        # Use GlobalCounterManager for validation
        try:
            result = counter_manager.validate_scan(
                barcode=request.barcode.strip(),
                user_id=request.user_id,
                username=request.username,
                skip_sequence_check=False
            )
            
            return CounterValidationResponse(
                status="success",
                valid=True,
                barcode=result['barcode'],
                reference_id=result['reference_id'],
                counter_value=result['counter_value'],
                message=result['message'],
                can_override=False
            )
            
        except CounterValidationError as e:
            # Determine if error can be overridden
            can_override = False
            if override_system:
                can_override = override_system.can_override_error_type(e.result.value)
            
            return CounterValidationResponse(
                status="error",
                valid=False,
                barcode=e.barcode or request.barcode,
                error_type=e.result.value,
                error_message=e.message,
                expected_counter=e.expected,
                scanned_counter=e.scanned,
                can_override=can_override
            )
    
    except Exception as e:
        return CounterValidationResponse(
            status="error",
            valid=False,
            barcode=request.barcode,
            error_type="system_error",
            error_message=f"Failed to validate counter: {str(e)}",
            can_override=False
        )


@router.post("/override", response_model=OverrideResponse)
async def apply_override(
    request: OverrideRequest
):
    """Apply quality override for counter validation error using QualityOverrideSystem"""
    try:
        counter_manager = get_counter_manager()
        override_system = get_override_system()
        
        if counter_manager is None or override_system is None:
            return OverrideResponse(
                status="error",
                valid=False,
                override_applied=False,
                barcode=request.barcode,
                message="Override system not available"
            )
        
        # Step 1: Authenticate quality user for override
        auth_success, auth_message = override_system.authenticate_for_override(
            username=request.quality_username,
            password=request.quality_password
        )
        
        if not auth_success:
            return OverrideResponse(
                status="error",
                valid=False,
                override_applied=False,
                barcode=request.barcode,
                message=auth_message
            )
        
        # Step 2: Get user info for override
        from core.roles import get_role_manager
        role_manager = get_role_manager()
        quality_user_info = role_manager.get_user_info(request.quality_username)
        
        if not quality_user_info:
            return OverrideResponse(
                status="error",
                valid=False,
                override_applied=False,
                barcode=request.barcode,
                message="Quality user information not found"
            )
        
        quality_user_id = str(quality_user_info.get('id', ''))
        
        # Step 3: Validate barcode format first (cannot override format errors)
        try:
            is_valid, reference_id, counter_value = counter_manager.validate_barcode_format(
                request.barcode.strip()
            )
            barcode = f"{reference_id}{counter_value:05d}"  # Normalize format
        except CounterValidationError as e:
            if e.result == ValidationResult.FORMAT_ERROR:
                return OverrideResponse(
                    status="error",
                    valid=False,
                    override_applied=False,
                    barcode=request.barcode,
                    message=f"Format errors cannot be overridden: {e.message}"
                )
            raise
        
        # Step 4: Check for duplicates (cannot override duplicates)
        try:
            counter_manager.check_duplicate(barcode)
        except CounterValidationError as e:
            if e.result == ValidationResult.DUPLICATE:
                return OverrideResponse(
                    status="error",
                    valid=False,
                    override_applied=False,
                    barcode=barcode,
                    message=f"Duplicate barcodes cannot be overridden: {e.message}"
                )
            raise
        
        # Step 5: Get current state for error message
        state = counter_manager.get_counter_state()
        expected_counter = counter_manager.get_expected_counter()
        
        # Step 6: Validate with override (skips sequence check)
        try:
            result = counter_manager.validate_with_override(
                barcode=barcode,
                user_id=request.operator_user_id,
                username=request.operator_username,
                override_user_id=quality_user_id,
                override_username=request.quality_username,
                override_reason=request.reason,
                override_comment=request.comment
            )
            
            return OverrideResponse(
                status="success",
                valid=True,
                override_applied=True,
                barcode=result['barcode'],
                reference_id=result['reference_id'],
                counter_value=result['counter_value'],
                message="Override applied successfully",
                override_record={
                    "override_user": result.get('override_user'),
                    "override_reason": result.get('override_reason'),
                    "timestamp": state.get('last_updated')
                }
            )
            
        except CounterValidationError as e:
            return OverrideResponse(
                status="error",
                valid=False,
                override_applied=False,
                barcode=barcode,
                message=f"Override failed: {e.message}"
            )
    
    except Exception as e:
        return OverrideResponse(
            status="error",
            valid=False,
            override_applied=False,
            barcode=request.barcode,
            message=f"Failed to apply override: {str(e)}"
        )


class CounterResetRequest(BaseModel):
    reason: str


class CounterResetResponse(BaseModel):
    status: str
    message: Optional[str] = None


@router.post("/reset", response_model=CounterResetResponse)
async def reset_counter(
    request: CounterResetRequest,
    user: dict = Depends(get_current_user)
):
    """Reset counter to 0 (admin only)"""
    try:
        counter_manager = get_counter_manager()
        
        if counter_manager is None:
            raise HTTPException(
                status_code=503,
                detail="Counter management system not available"
            )
        
        # Check if user has admin permissions
        from core.roles import get_role_manager
        role_manager = get_role_manager()
        username = user.get('username', '')
        
        if not role_manager.check_permission(username, 'counter_reset'):
            raise HTTPException(
                status_code=403,
                detail="Admin permission required to reset counter"
            )
        
        # Validate reason
        if not request.reason or not request.reason.strip():
            raise HTTPException(
                status_code=400,
                detail="Reason is required for counter reset"
            )
        
        # Reset counter
        success = counter_manager.reset_counter(
            admin_user=username,
            reason=request.reason.strip()
        )
        
        if success:
            return CounterResetResponse(
                status="success",
                message="Counter reset successfully"
            )
        else:
            raise HTTPException(
                status_code=500,
                detail="Failed to reset counter"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset counter: {str(e)}"
        )

