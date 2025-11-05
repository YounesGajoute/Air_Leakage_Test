# Development Mode Configuration

## Overview

The application supports a development mode that enables mock hardware for testing without physical hardware. This is useful when running `npm run dev` for frontend development.

## Enabling Development Mode

To enable development mode, set the `DEV_MODE` environment variable:

```bash
export DEV_MODE=1
```

Or when running the backend:

```bash
DEV_MODE=1 python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

## What Development Mode Does

When `DEV_MODE=1`:

1. **Mock Pressure Sensor**: Uses `MockPressureSensor` instead of real `PressureSensor`
   - Simulates realistic pressure readings
   - Supports all pressure sensor API methods
   - No hardware required

2. **GPIO Simulation**: Automatically switches to simulation mode if RPi.GPIO fails
   - Only in dev mode - production will fail if hardware is not available
   - GPIO operations are simulated in memory
   - No GPIO errors logged repeatedly

3. **Hardware Testing**: Allows full application testing without hardware
   - Tests can run completely in software
   - All API endpoints work with mock hardware
   - Realistic simulation of hardware behavior

## Production Mode

When `DEV_MODE` is not set or is `0`:

- Uses real hardware components
- Fails if hardware is not available (proper error handling)
- Requires actual GPIO, pressure sensors, etc.
- No automatic fallback to simulation

## Integration with Frontend

When running `npm run dev`:

1. Set `DEV_MODE=1` in your backend environment
2. Start the backend with dev mode enabled
3. The frontend will work with mock hardware
4. All features can be tested without physical hardware

## Example Startup Script

Create a `start-dev.sh` script:

```bash
#!/bin/bash
export DEV_MODE=1
cd /path/to/backend
source venv/bin/activate
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Then run:
```bash
chmod +x start-dev.sh
./start-dev.sh
```

## Verification

To verify dev mode is active, check the logs:

```
INFO: DEV MODE: Using MockPressureSensor for testing
WARNING: DEV MODE: Running in simulation mode for all GPIO operations.
```

If you see these messages, dev mode is active and mock hardware is being used.

