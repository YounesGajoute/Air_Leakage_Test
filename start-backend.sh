#!/bin/bash
# Quick start script for Air Leakage Test Backend

cd "$(dirname "$0")/backend"

echo "🚀 Starting Air Leakage Test Backend..."
echo ""

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "⚠ No virtual environment found. Creating one..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✓ Installing dependencies..."
    pip install --upgrade pip
    pip install fastapi uvicorn[standard] python-multipart
fi

# Start the server
echo ""
echo "📍 Backend will be available at: http://localhost:8000"
echo "📖 API docs will be at: http://localhost:8000/docs"
echo "🔍 Health check: http://localhost:8000/health"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python -m uvicorn main:app --host 0.0.0.0 --port 8000

