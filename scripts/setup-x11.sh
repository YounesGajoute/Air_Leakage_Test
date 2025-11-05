#!/bin/bash
# Setup X11 display for kiosk mode (if running via SSH)

echo "🔧 Setting up X11 display..."

# Check if running via SSH
if [ -n "$SSH_CONNECTION" ]; then
    echo "⚠️  Detected SSH session"
    echo "   For kiosk mode, you should run this on the Raspberry Pi desktop directly"
    echo ""
    echo "However, if you need to run from SSH:"
    echo ""
    echo "1. Allow X11 connections:"
    echo "   xhost +local:"
    echo ""
    echo "2. Set DISPLAY variable:"
    echo "   export DISPLAY=:0"
    echo ""
    echo "3. Then run the kiosk script"
    echo ""
    
    # Try to set up display
    if [ -z "$DISPLAY" ]; then
        export DISPLAY=:0
        echo "✅ Set DISPLAY=:0"
    fi
    
    # Allow local connections
    xhost +local: 2>/dev/null && echo "✅ Allowed local X11 connections" || echo "⚠️  Could not allow X11 connections (may need to run on desktop)"
else
    echo "✅ Running on local desktop"
    if [ -z "$DISPLAY" ]; then
        export DISPLAY=:0
        echo "✅ Set DISPLAY=:0"
    fi
fi

echo ""
echo "Current DISPLAY: $DISPLAY"
echo "You can now run: ./scripts/start-kiosk.sh"

