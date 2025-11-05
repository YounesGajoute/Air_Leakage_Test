#!/bin/bash
# Backend startup script for Air Leakage Test System

cd "$(dirname "$0")"

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "Error: Virtual environment not found. Please run: python3 -m venv venv && ./venv/bin/pip install -r requirements.txt"
    exit 1
fi

# Check if database exists, initialize if needed
python3 -c "from database.database import UnifiedDatabase; UnifiedDatabase()" || {
    echo "Error: Database initialization failed"
    exit 1
}

# Check if port 8000 is already in use and kill existing processes
PORT=8000
if lsof -Pi :$PORT -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo "Port $PORT is already in use. Stopping existing server..."
    # Kill all processes using port 8000
    lsof -ti :$PORT | xargs kill -9 2>/dev/null || true
    sleep 1
    echo "Existing server stopped."
fi

# Start the server
echo "Starting Air Leakage Test System API server..."
python3 main.py

