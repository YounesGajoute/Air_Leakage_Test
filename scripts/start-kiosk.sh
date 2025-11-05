#!/bin/bash
# Start the application in kiosk mode

# Find Chromium executable
CHROMIUM_CMD=""
if command -v chromium &> /dev/null; then
    CHROMIUM_CMD="chromium"
elif command -v chromium-browser &> /dev/null; then
    CHROMIUM_CMD="chromium-browser"
elif [ -f /usr/bin/chromium ]; then
    CHROMIUM_CMD="/usr/bin/chromium"
else
    echo "❌ Chromium not found. Please install it first:"
    echo "   sudo apt-get update && sudo apt-get install -y chromium"
    exit 1
fi

# Check for X server
if [ -z "$DISPLAY" ]; then
    echo "⚠️  No DISPLAY environment variable set"
    echo "   Attempting to set DISPLAY to :0..."
    
    # Try to detect display
    if [ -S /tmp/.X11-unix/X0 ]; then
        export DISPLAY=:0
        echo "✅ Set DISPLAY=:0"
    elif [ -S /tmp/.X11-unix/X1 ]; then
        export DISPLAY=:1
        echo "✅ Set DISPLAY=:1"
    else
        echo "❌ Cannot find X server. This script must be run:"
        echo "   1. On the Raspberry Pi desktop (not via SSH)"
        echo "   2. Or with X11 forwarding enabled"
        echo ""
        echo "If running via SSH, try:"
        echo "   export DISPLAY=:0"
        echo "   xhost +local:"
        echo "   $0"
        exit 1
    fi
fi

# Get the frontend URL (default to 5174, but can be overridden)
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5174}"

echo "🚀 Starting kiosk mode..."
echo "   Browser: $CHROMIUM_CMD"
echo "   Display: $DISPLAY"
echo "   URL: $FRONTEND_URL"

# Kill any existing Chromium instances
pkill -f "$CHROMIUM_CMD" 2>/dev/null || true
sleep 1

# Disable screen blanking (requires X11)
xset s off 2>/dev/null || echo "⚠️  Could not disable screen blanking"
xset -dpms 2>/dev/null || echo "⚠️  Could not disable DPMS"
xset s noblank 2>/dev/null || echo "⚠️  Could not disable screen blank"

# Start Chromium in kiosk mode
echo "🌐 Launching Chromium..."
$CHROMIUM_CMD \
    --kiosk \
    --start-fullscreen \
    --app="$FRONTEND_URL" \
    --noerrdialogs \
    --disable-infobars \
    --incognito \
    --touch-events=enabled \
    --disable-session-crashed-bubble \
    --disable-restore-session-state \
    --disable-features=TranslateUI \
    --disable-ipc-flooding-protection \
    --no-sandbox \
    "$FRONTEND_URL" 2>&1 &

CHROMIUM_PID=$!
echo "✅ Chromium started (PID: $CHROMIUM_PID)"
echo "   Press Alt+F4 or Ctrl+C to exit"

# Wait for Chromium
wait $CHROMIUM_PID 2>/dev/null || true
