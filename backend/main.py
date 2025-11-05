"""
FastAPI Application - Air Leakage Test System
Main entry point for the API server
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime
import uvicorn
import logging

from api.routes import auth, settings, calibration, tests, websocket, counter, references, io_control, test_mode, scan_mode, hardware, history
import asyncio

# Set up logger for main application
logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s - [MAIN] - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# Background task to broadcast test status
async def broadcast_test_status_periodically():
    """Background task that periodically broadcasts TestManager status via WebSocket"""
    while True:
        try:
            await asyncio.sleep(0.5)  # Check every 500ms for real-time updates
            
            # Get TestManager instance
            test_manager = tests.get_test_manager()
            if test_manager is None:
                continue
            
            # Check if test is running
            if hasattr(test_manager, 'is_test_running') and test_manager.is_test_running():  # type: ignore[attr-defined]
                # Get current test state
                test_state = getattr(test_manager, 'test_state', 'IDLE')
                
                # Get elapsed time
                elapsed_time = int(getattr(test_manager, 'elapsed_time', 0.0))
                
                # Get chamber states
                chambers_data = []
                if hasattr(test_manager, 'chamber_states'):
                    for idx, chamber_state in enumerate(test_manager.chamber_states):
                        if chamber_state:
                            chambers_data.append({
                                "chamber": idx,
                                "enabled": getattr(chamber_state, 'enabled', False),
                                "current_pressure": getattr(chamber_state, 'current_pressure', 0.0),
                                "phase": str(getattr(chamber_state, 'phase', 'IDLE')),
                            })
                
                # Prepare broadcast message
                broadcast_message = {
                    "type": "test_status",
                    "test_state": test_state,
                    "state": test_state,  # Also include as 'state' for compatibility
                    "elapsed_sec": elapsed_time,
                    "chambers": chambers_data,
                    "timestamp": datetime.now().isoformat()
                }
                
                # Log before broadcasting
                logger.info(f"📢 [PERIODIC BROADCAST] Test running: True, State: {test_state}, Elapsed: {elapsed_time}s, Chambers: {len(chambers_data)}")
                
                # Broadcast test status
                await websocket.manager.broadcast(broadcast_message, channels=["test_status", "status"])
        except Exception as e:
            logger.error(f"❌ Error in broadcast_test_status_periodically: {e}", exc_info=True)
            await asyncio.sleep(1)  # Wait longer on error

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for startup and shutdown events"""
    # Startup
    print("🚀 Starting Air Leakage Test System API...")
    # Initialize database and other services here
    
    # Set the event loop for WebSocket broadcasting from TestManager callbacks
    # This allows callbacks running in different threads to broadcast WebSocket messages
    loop = asyncio.get_running_loop()
    tests.set_app_event_loop(loop)
    logger.info("✓ Event loop set for WebSocket broadcasting")
    
    # Start background task for test status broadcasting
    task = asyncio.create_task(broadcast_test_status_periodically())
    
    yield
    
    # Shutdown
    # Cancel background task
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    # Clear event loop reference
    tests.set_app_event_loop(None)
    # Cleanup connections here


app = FastAPI(
    title="Air Leakage Test System API",
    description="API for Air Leakage Test System with authentication",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(settings.router)
app.include_router(calibration.router)
app.include_router(tests.router)
app.include_router(websocket.router)
app.include_router(counter.router)
app.include_router(references.router)
app.include_router(io_control.router)
app.include_router(test_mode.router)
app.include_router(scan_mode.router)
app.include_router(hardware.router)
app.include_router(history.router)


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "service": "Air Leakage Test System",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "service": "Air Leakage Test System",
        "version": "1.0.0"
    }


@app.get("/api/test")
async def test_endpoint():
    """Test endpoint to verify API is working"""
    return {
        "status": "success",
        "message": "API is working",
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

