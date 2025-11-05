#!/bin/bash
# USB Status Check Script
# Periodically checks USB device status and ensures they're accessible

MEDIA_DIR="/media"
MNT_DIR="/mnt"
API_URL="http://localhost:8000/api/history/usb/status"

# Check if USB devices are mounted
check_mounted_usb() {
    local count=0
    
    # Check /media directory
    if [ -d "$MEDIA_DIR" ]; then
        for mount_point in "$MEDIA_DIR"/*; do
            if [ -d "$mount_point" ] && mountpoint -q "$mount_point" 2>/dev/null; then
                count=$((count + 1))
            fi
        done
    fi
    
    # Check /mnt directory
    if [ -d "$MNT_DIR" ]; then
        for mount_point in "$MNT_DIR"/*; do
            if [ -d "$mount_point" ] && mountpoint -q "$mount_point" 2>/dev/null; then
                count=$((count + 1))
            fi
        done
    fi
    
    echo $count
}

# Check API endpoint
check_api_status() {
    if command -v curl &> /dev/null; then
        if curl -s -f "$API_URL" > /dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

# Ensure media directories exist
ensure_directories() {
    [ -d "$MEDIA_DIR" ] || mkdir -p "$MEDIA_DIR"
    [ -d "$MNT_DIR" ] || mkdir -p "$MNT_DIR"
    chmod 755 "$MEDIA_DIR" 2>/dev/null || true
    chmod 755 "$MNT_DIR" 2>/dev/null || true
}

# Main check
main() {
    ensure_directories
    
    # Check if backend API is running
    if ! check_api_status; then
        # Backend not running, just check filesystem
        MOUNTED_COUNT=$(check_mounted_usb)
        if [ "$MOUNTED_COUNT" -gt 0 ]; then
            echo "USB devices detected: $MOUNTED_COUNT"
        fi
    else
        # Backend is running, trigger USB status check via API
        curl -s "$API_URL" > /dev/null 2>&1 || true
    fi
}

main

exit 0

