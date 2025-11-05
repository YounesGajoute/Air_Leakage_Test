#!/bin/bash
# Install Chromium Browser for Kiosk Mode

set -e

echo "🔍 Checking for Chromium installation..."

if command -v chromium &> /dev/null || command -v chromium-browser &> /dev/null; then
    echo "✅ Chromium is already installed"
    which chromium chromium-browser 2>/dev/null | head -1
    exit 0
fi

echo "📦 Installing Chromium..."

# Update package list
sudo apt-get update

# Install Chromium
sudo apt-get install -y chromium-browser

echo "✅ Chromium installed successfully"

# Verify installation
if command -v chromium &> /dev/null; then
    echo "Chromium path: $(which chromium)"
elif command -v chromium-browser &> /dev/null; then
    echo "Chromium path: $(which chromium-browser)"
fi

echo ""
echo "To run in kiosk mode:"
echo "  chromium --kiosk --start-fullscreen http://localhost:5174"
echo "  OR"
echo "  chromium-browser --kiosk --start-fullscreen http://localhost:5174"

