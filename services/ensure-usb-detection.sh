#!/bin/bash
# USB Device Detection Script for Air Leakage Test System
# Ensures USB devices are properly detected and accessible

set -euo pipefail

LOG_FILE="/var/log/air-leakage-usb-detection.log"
MEDIA_DIR="/media"
MNT_DIR="/mnt"
USER_ID="1000"
GROUP_ID="1000"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Ensure media directories exist with correct permissions
ensure_media_directories() {
    log "Ensuring media directories exist..."
    
    # Create media directory if it doesn't exist
    if [ ! -d "$MEDIA_DIR" ]; then
        mkdir -p "$MEDIA_DIR"
        log "Created $MEDIA_DIR directory"
    fi
    
    # Create mnt directory if it doesn't exist
    if [ ! -d "$MNT_DIR" ]; then
        mkdir -p "$MNT_DIR"
        log "Created $MNT_DIR directory"
    fi
    
    # Set permissions
    chmod 755 "$MEDIA_DIR"
    chmod 755 "$MNT_DIR"
    log "Set permissions on media directories"
}

# Check and mount USB devices
detect_and_mount_usb() {
    log "Scanning for USB devices..."
    
    # First, check for already-mounted USB devices
    EXISTING_MOUNTS=$(mount | grep -E "^/dev/sd[a-z][0-9]+" | grep -E "/media|/mnt" | awk '{print $1}' | sed 's|/dev/||' || true)
    if [ -n "$EXISTING_MOUNTS" ]; then
        log "Found already-mounted USB devices: $EXISTING_MOUNTS"
        for device in $EXISTING_MOUNTS; do
            MOUNT_POINT=$(mount | grep "^/dev/$device" | awk '{print $3}')
            log "Device /dev/$device is already mounted at $MOUNT_POINT"
        done
    fi
    
    # Find USB block devices - check both sda and sdb-z
    USB_DEVICES=""
    
    if command -v lsblk &> /dev/null; then
        # Get all block devices (including sda) and filter for partitions
        # Exclude the root filesystem by checking if it's mounted at /
        ALL_SD_DEVICES=$(lsblk -o NAME,TYPE,MOUNTPOINT -n 2>/dev/null | grep -E "sd[a-z][0-9]+" | awk '{print $1}' || true)
        
        for device in $ALL_SD_DEVICES; do
            # Skip if it's the root filesystem
            MOUNT_POINT=$(lsblk -o MOUNTPOINT -n "/dev/$device" 2>/dev/null || echo "")
            if [ "$MOUNT_POINT" = "/" ]; then
                continue
            fi
            
            # Check if it's a USB device
            if udevadm info "/dev/$device" 2>/dev/null | grep -q "ID_BUS=usb"; then
                USB_DEVICES="$USB_DEVICES $device"
            fi
        done
        USB_DEVICES=$(echo $USB_DEVICES | tr ' ' '\n' | sort -u | tr '\n' ' ' | xargs)
    else
        # Fallback: check /dev/sd* directly (including sda)
        USB_DEVICES=$(ls /dev/sd[a-z][0-9] 2>/dev/null | sed 's|/dev/||' || true)
    fi
    
    if [ -z "$USB_DEVICES" ]; then
        log "No USB devices found in block devices (this is normal if no USB drive is inserted)"
        # If we found existing mounts, that's still success
        if [ -n "$EXISTING_MOUNTS" ]; then
            log "USB devices are already mounted, detection complete"
            return 0
        fi
        return 0
    fi
    
    # Check each potential USB device
    for device in $USB_DEVICES; do
        # Check if device exists
        if [ ! -e "/dev/$device" ]; then
            continue
        fi
        
        # Check if it's a USB device (handle case where udevadm might fail)
        if ! udevadm info "/dev/$device" 2>/dev/null | grep -q "ID_BUS=usb"; then
            continue
        fi
        
        # Get filesystem type (handle errors gracefully)
        FS_TYPE=$(udevadm info "/dev/$device" 2>/dev/null | grep "ID_FS_TYPE=" | cut -d'=' -f2 || echo "")
        FS_LABEL=$(udevadm info "/dev/$device" 2>/dev/null | grep "ID_FS_LABEL=" | cut -d'=' -f2 || echo "")
        
        if [ -z "$FS_TYPE" ]; then
            log "Device /dev/$device has no filesystem or udevadm query failed, skipping"
            continue
        fi
        
        # Determine mount point
        if [ -n "$FS_LABEL" ]; then
            MOUNT_POINT="$MEDIA_DIR/$FS_LABEL"
        else
            MOUNT_POINT="$MEDIA_DIR/usb-$device"
        fi
        
        # Check if already mounted
        if mountpoint -q "$MOUNT_POINT" 2>/dev/null; then
            log "Device /dev/$device already mounted at $MOUNT_POINT"
            continue
        fi
        
        # Create mount point (handle errors)
        if ! mkdir -p "$MOUNT_POINT" 2>/dev/null; then
            log "Failed to create mount point: $MOUNT_POINT"
            continue
        fi
        
        if ! chmod 755 "$MOUNT_POINT" 2>/dev/null; then
            log "Failed to set permissions on mount point: $MOUNT_POINT"
        fi
        
        # Mount based on filesystem type
        case "$FS_TYPE" in
            vfat|fat32|FAT32)
                if mount -t vfat -o rw,uid=$USER_ID,gid=$GROUP_ID,umask=0000 "/dev/$device" "$MOUNT_POINT" 2>/dev/null; then
                    log "Successfully mounted /dev/$device (FAT32) to $MOUNT_POINT"
                else
                    log "Failed to mount /dev/$device (FAT32)"
                    rmdir "$MOUNT_POINT" 2>/dev/null || true
                fi
                ;;
            ntfs|NTFS)
                if command -v ntfs-3g &> /dev/null; then
                    if mount -t ntfs-3g -o rw,uid=$USER_ID,gid=$GROUP_ID,umask=0000 "/dev/$device" "$MOUNT_POINT" 2>/dev/null; then
                        log "Successfully mounted /dev/$device (NTFS) to $MOUNT_POINT"
                    else
                        log "Failed to mount /dev/$device (NTFS)"
                        rmdir "$MOUNT_POINT" 2>/dev/null || true
                    fi
                else
                    log "ntfs-3g not available, skipping NTFS device /dev/$device"
                fi
                ;;
            ext4|ext3|ext2)
                if mount -t "$FS_TYPE" -o rw,uid=$USER_ID,gid=$GROUP_ID "/dev/$device" "$MOUNT_POINT" 2>/dev/null; then
                    log "Successfully mounted /dev/$device ($FS_TYPE) to $MOUNT_POINT"
                else
                    log "Failed to mount /dev/$device ($FS_TYPE)"
                    rmdir "$MOUNT_POINT" 2>/dev/null || true
                fi
                ;;
            *)
                log "Unsupported filesystem type $FS_TYPE for /dev/$device"
                ;;
        esac
    done
}

# Verify USB detection
verify_usb_detection() {
    log "Verifying USB device detection..."
    
    # Count mounted USB devices (including sda)
    MOUNTED_USB=$(mount | grep -E "^/dev/sd[a-z][0-9]+" | grep -E "$MEDIA_DIR|$MNT_DIR" | grep -v " / " || true)
    MOUNTED_COUNT=$(echo "$MOUNTED_USB" | grep -v "^$" | wc -l)
    
    if [ "$MOUNTED_COUNT" -gt 0 ]; then
        log "Found $MOUNTED_COUNT USB device(s) mounted:"
        echo "$MOUNTED_USB" | while read line; do
            if [ -n "$line" ]; then
                log "  $line"
            fi
        done
        
        # Also check if they're accessible
        for mount_line in $MOUNTED_USB; do
            MOUNT_POINT=$(echo "$mount_line" | awk '{print $3}')
            if [ -n "$MOUNT_POINT" ] && [ -d "$MOUNT_POINT" ]; then
                if [ -w "$MOUNT_POINT" ]; then
                    log "  ✓ $MOUNT_POINT is writable"
                else
                    log "  ⚠ $MOUNT_POINT is not writable"
                fi
            fi
        done
        
        return 0
    else
        log "No USB devices currently mounted (this is normal if no USB drive is inserted)"
        return 0
    fi
}

# Main execution
main() {
    log "=== USB Detection Script Started ==="
    
    # Ensure media directories exist (this should always succeed)
    ensure_media_directories || {
        log "ERROR: Failed to ensure media directories"
        exit 1
    }
    
    # Detect and mount USB devices (this can succeed even if no USB devices found)
    detect_and_mount_usb || {
        log "WARNING: USB detection encountered issues, but continuing..."
    }
    
    # Verify USB detection (this should always succeed)
    verify_usb_detection || {
        log "WARNING: USB verification encountered issues"
    }
    
    log "=== USB Detection Script Completed ==="
}

# Run main function with error handling
if ! main; then
    log "ERROR: USB detection script failed"
    exit 1
fi

exit 0

