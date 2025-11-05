# USB Detection Troubleshooting Guide

## Issue: USB Monitor Service Failed to Start

### Problem
The `usb-monitor.service` was failing with exit code 1, preventing the main service from starting.

### Root Cause
The script was using `set -e` which causes the script to exit on any error. When no USB devices were present (normal scenario), some commands would return non-zero exit codes, causing the script to fail.

### Solution Applied
1. **Improved error handling**: Added proper error suppression for expected failures
2. **Graceful handling of missing USB devices**: Script now succeeds even when no USB devices are found
3. **Updated service configuration**: Added `SuccessExitStatus=0 1` to accept both success and "no devices found" as valid outcomes

### Verification

Check USB monitor service status:
```bash
sudo systemctl status usb-monitor.service
```

Check logs:
```bash
sudo journalctl -u usb-monitor.service -n 50
```

Manual test:
```bash
sudo /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
```

## Expected Behavior

### On Boot (No USB Device)
- Service starts successfully
- Logs show: "No USB devices found (this is normal if no USB drive is inserted)"
- Service exits with success (0)

### On Boot (USB Device Present)
- Service starts successfully
- USB device is detected and mounted
- Logs show mount information
- Service exits with success (0)

### When USB Device is Inserted
- Udev rules automatically mount the device
- Device appears in `/media/` or `/mnt/`
- Backend API can detect it via `/api/history/usb/status`

## Testing USB Detection

### 1. Check Current USB Status
```bash
# Via API (if backend is running)
curl http://localhost:8000/api/history/usb/status

# Via filesystem
ls -la /media/
ls -la /mnt/
mount | grep usb
```

### 2. Insert USB Device
```bash
# Watch logs in real-time
sudo journalctl -u usb-monitor.service -f

# Or check udev logs
sudo udevadm monitor --kernel --property --subsystem-match=block
```

### 3. Manual Detection
```bash
sudo /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
cat /var/log/air-leakage-usb-detection.log
```

## Common Issues

### Issue: USB device not mounting automatically

**Solution:**
1. Check udev rules are installed:
   ```bash
   ls -la /etc/udev/rules.d/99-usb-air-leakage-test.rules
   ```

2. Reload udev rules:
   ```bash
   sudo udevadm control --reload-rules
   sudo udevadm trigger
   ```

3. Check device permissions:
   ```bash
   sudo udevadm info /dev/sdb1  # Replace with your device
   ```

### Issue: USB device mounted but not writable

**Solution:**
1. Check mount options:
   ```bash
   mount | grep usb
   ```

2. Check directory permissions:
   ```bash
   ls -la /media/
   ```

3. Verify user is in correct groups:
   ```bash
   groups bot
   sudo usermod -a -G plugdev,dialout bot
   ```

### Issue: Service keeps restarting

**Solution:**
1. Check for errors in logs:
   ```bash
   sudo journalctl -u usb-monitor.service -n 100
   ```

2. Verify script syntax:
   ```bash
   bash -n /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
   ```

3. Check file permissions:
   ```bash
   ls -la /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
   ```

## Service Dependencies

The services start in this order:
1. `systemd-udevd.service` - System udev daemon
2. `usb-monitor.service` - USB detection and mounting
3. `air-leakage-test.service` - Main backend service

## Log Files

- Systemd journal: `sudo journalctl -u usb-monitor.service`
- USB detection log: `/var/log/air-leakage-usb-detection.log`
- Udev logs: `sudo journalctl -u systemd-udevd`

## Maintenance

### Restart USB Detection
```bash
sudo systemctl restart usb-monitor.service
```

### Re-run Detection Script
```bash
sudo /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
```

### Check All Services Status
```bash
sudo systemctl status usb-monitor.service air-leakage-test.service
```

