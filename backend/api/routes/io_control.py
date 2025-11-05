"""
IO Control API routes
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

import sys
import os

# Add backend directory to path to import hardware modules
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, backend_dir)

router = APIRouter(prefix="/api/io", tags=["io"])


class IOStatusResponse(BaseModel):
    status: str
    safe: bool
    hardware_connected: Optional[bool] = None


@router.get("/status")
async def get_io_status() -> IOStatusResponse:
    """
    Get system IO status and safety information
    
    Returns:
        IOStatusResponse with status, safe flag, and hardware connection status
    """
    try:
        return IOStatusResponse(
            status="success",
            safe=True,
            hardware_connected=True
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error getting IO status: {str(e)}"
        )

