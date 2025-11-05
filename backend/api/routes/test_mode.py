"""
Test Mode Management API routes
Integrates with core.test_mode_manager.TestModeManager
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

from core.test_mode_manager import (
    TestMode,
    TestModeManager,
    get_test_mode_manager
)

router = APIRouter(prefix="/api/test-mode", tags=["test-mode"])


# ==================== Pydantic Models ====================

class TestModeResponse(BaseModel):
    status: str
    current_mode: str
    mode_name: str
    mode_description: str
    features: dict
    best_for: str


class SetTestModeRequest(BaseModel):
    mode: str  # "manual", "reference", or "sequential"


class SetTestModeResponse(BaseModel):
    status: str
    previous_mode: str
    current_mode: str
    message: str


class TestModeFeaturesResponse(BaseModel):
    status: str
    modes: dict


class TestModeComparisonResponse(BaseModel):
    status: str
    comparison: dict


# ==================== Test Mode Endpoints ====================

@router.get("", response_model=TestModeResponse)
async def get_test_mode():
    """Get current test mode"""
    try:
        mode_manager = get_test_mode_manager()
        current_mode = mode_manager.get_mode()
        
        return {
            "status": "success",
            "current_mode": current_mode.value,
            "mode_name": mode_manager.get_mode_name(current_mode),
            "mode_description": mode_manager.get_mode_description(current_mode),
            "features": mode_manager.get_mode_features(current_mode),
            "best_for": mode_manager.get_mode_best_for(current_mode)
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test mode: {str(e)}"
        )


@router.post("", response_model=SetTestModeResponse)
async def set_test_mode(
    request: SetTestModeRequest,
    user: dict = Depends(require_admin)
):
    """Set test mode (admin only)"""
    try:
        mode_manager = get_test_mode_manager()
        
        # Validate mode
        try:
            new_mode = TestMode(request.mode.lower())
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid test mode: {request.mode}. Must be one of: manual, reference, sequential"
            )
        
        # Check if mode is enabled
        if not mode_manager.is_mode_enabled(new_mode):
            raise HTTPException(
                status_code=400,
                detail=f"Test mode '{request.mode}' is not enabled"
            )
        
        # Check if mode switching is allowed
        if not mode_manager.is_mode_switching_allowed():
            raise HTTPException(
                status_code=403,
                detail="Mode switching is not allowed"
            )
        
        previous_mode = mode_manager.get_mode()
        username = user.get('username', 'unknown')
        success = mode_manager.set_mode(new_mode, user=username)
        
        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to set test mode"
            )
        
        return {
            "status": "success",
            "previous_mode": previous_mode.value,
            "current_mode": new_mode.value,
            "message": f"Test mode changed from {previous_mode.value} to {new_mode.value}"
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to set test mode: {str(e)}"
        )


@router.get("/features", response_model=TestModeFeaturesResponse)
async def get_test_mode_features():
    """Get features for all test modes"""
    try:
        mode_manager = get_test_mode_manager()
        
        modes = {}
        for mode in TestMode:
            modes[mode.value] = {
                "name": mode_manager.get_mode_name(mode),
                "description": mode_manager.get_mode_description(mode),
                "features": mode_manager.get_mode_features(mode),
                "best_for": mode_manager.get_mode_best_for(mode),
                "enabled": mode_manager.is_mode_enabled(mode)
            }
        
        return {
            "status": "success",
            "modes": modes
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test mode features: {str(e)}"
        )


@router.get("/comparison", response_model=TestModeComparisonResponse)
async def get_test_mode_comparison():
    """Get comparison table of all test modes"""
    try:
        mode_manager = get_test_mode_manager()
        comparison = mode_manager.get_mode_comparison_table()
        
        return {
            "status": "success",
            "comparison": comparison
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get test mode comparison: {str(e)}"
        )


@router.get("/enabled", response_model=dict)
async def get_enabled_modes():
    """Get list of enabled test modes"""
    try:
        mode_manager = get_test_mode_manager()
        enabled_modes = mode_manager.get_enabled_modes()
        
        return {
            "status": "success",
            "enabled_modes": [mode.value for mode in enabled_modes]
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get enabled modes: {str(e)}"
        )


@router.get("/requires-counter-validation", response_model=dict)
async def requires_counter_validation():
    """Check if current mode requires counter validation"""
    try:
        mode_manager = get_test_mode_manager()
        requires = mode_manager.requires_counter_validation()
        
        return {
            "status": "success",
            "requires_counter_validation": requires,
            "current_mode": mode_manager.get_mode().value
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check counter validation requirement: {str(e)}"
        )

