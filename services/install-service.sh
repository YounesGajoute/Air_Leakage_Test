#!/bin/bash
# Installation script for Air Leakage Test Systemd Service

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SERVICE_NAME="air-leakage-test.service"
SERVICE_FILE="$SCRIPT_DIR/$SERVICE_NAME"
SYSTEMD_DIR="/etc/systemd/system"
INSTALLED_SERVICE="$SYSTEMD_DIR/$SERVICE_NAME"

echo "🔧 Installing Air Leakage Test Systemd Service..."
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "❌ Please run as root (use sudo)"
    exit 1
fi

# Check if service file exists
if [ ! -f "$SERVICE_FILE" ]; then
    echo "❌ Service file not found: $SERVICE_FILE"
    exit 1
fi

# Check if backend directory exists
if [ ! -d "$PROJECT_ROOT/backend" ]; then
    echo "❌ Backend directory not found: $PROJECT_ROOT/backend"
    exit 1
fi

# Check if virtual environment exists
if [ ! -d "$PROJECT_ROOT/backend/venv" ]; then
    echo "⚠️  Virtual environment not found. Creating one..."
    cd "$PROJECT_ROOT/backend"
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    echo "✓ Virtual environment created"
fi

# Copy service files
echo "📋 Copying service files to $SYSTEMD_DIR..."
cp "$SERVICE_FILE" "$INSTALLED_SERVICE"
echo "✓ Main service file installed"

# Copy USB monitor service
USB_MONITOR_SERVICE="$SCRIPT_DIR/usb-monitor.service"
if [ -f "$USB_MONITOR_SERVICE" ]; then
    cp "$USB_MONITOR_SERVICE" "$SYSTEMD_DIR/"
    echo "✓ USB monitor service installed"
fi

# Copy USB check service (optional)
USB_CHECK_SERVICE="$SCRIPT_DIR/usb-check.service"
if [ -f "$USB_CHECK_SERVICE" ]; then
    cp "$USB_CHECK_SERVICE" "$SYSTEMD_DIR/"
    echo "✓ USB check service installed"
fi

# Reload systemd
echo "🔄 Reloading systemd daemon..."
systemctl daemon-reload
echo "✓ Systemd daemon reloaded"

# Enable service
echo "🔌 Enabling service to start at boot..."
systemctl enable "$SERVICE_NAME"
echo "✓ Service enabled"

# Check if user exists and is in required groups
SERVICE_USER=$(grep "^User=" "$INSTALLED_SERVICE" | cut -d'=' -f2)
if [ -n "$SERVICE_USER" ] && id "$SERVICE_USER" &>/dev/null; then
    echo "👤 Adding user $SERVICE_USER to required groups..."
    usermod -a -G plugdev,dialout "$SERVICE_USER" 2>/dev/null || echo "⚠️  Could not add user to groups (may already be in groups)"
fi

echo ""
echo "✅ Installation complete!"
echo ""
echo "📝 Service commands:"
echo "   Start:   sudo systemctl start $SERVICE_NAME"
echo "   Stop:    sudo systemctl stop $SERVICE_NAME"
echo "   Status:  sudo systemctl status $SERVICE_NAME"
echo "   Logs:    sudo journalctl -u $SERVICE_NAME -f"
# Install udev rules
UDEV_RULES_FILE="$SCRIPT_DIR/99-usb-air-leakage-test.rules"
UDEV_RULES_DIR="/etc/udev/rules.d"
if [ -f "$UDEV_RULES_FILE" ]; then
    echo "📋 Installing udev rules for USB device detection..."
    cp "$UDEV_RULES_FILE" "$UDEV_RULES_DIR/"
    udevadm control --reload-rules
    udevadm trigger
    echo "✓ Udev rules installed and reloaded"
fi

# Enable USB monitor service
if systemctl list-unit-files | grep -q "usb-monitor.service"; then
    echo "🔌 Enabling USB monitor service..."
    systemctl enable usb-monitor.service
    systemctl start usb-monitor.service
    echo "✓ USB monitor service enabled and started"
fi

echo ""
echo "🚀 Starting main service now..."
systemctl start "$SERVICE_NAME"

sleep 2

if systemctl is-active --quiet "$SERVICE_NAME"; then
    echo "✅ Service started successfully!"
    echo ""
    echo "📊 Service status:"
    systemctl status "$SERVICE_NAME" --no-pager -l
else
    echo "❌ Service failed to start. Check logs with:"
    echo "   sudo journalctl -u $SERVICE_NAME -n 50"
    exit 1
fi

