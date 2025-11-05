# Systemd Service Files

This directory contains systemd service files for the Air Leakage Test System.

## Files

- `air-leakage-test.service` - Main backend service for the Air Leakage Test System
- `usb-monitor.service` - USB device detection and mounting service (runs at boot)
- `usb-check.service` - Periodic USB status check service (optional, runs continuously)
- `99-usb-air-leakage-test.rules` - Udev rules for automatic USB device mounting
- `ensure-usb-detection.sh` - Script to detect and mount USB devices
- `check-usb-status.sh` - Script to periodically check USB status
- `install-service.sh` - Automated installation script

## Installation

### Automatic Installation (Recommended)

```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test
sudo ./services/install-service.sh
```

This will:
- Install all service files
- Install udev rules for USB detection
- Enable services to start at boot
- Start the services

### Manual Installation

#### 1. Install udev rules for USB detection

```bash
sudo cp services/99-usb-air-leakage-test.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

#### 2. Install service files

```bash
sudo cp services/air-leakage-test.service /etc/systemd/system/
sudo cp services/usb-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
```

#### 3. Enable services to start at boot

```bash
sudo systemctl enable usb-monitor.service
sudo systemctl enable air-leakage-test.service
```

#### 4. Start the services

```bash
sudo systemctl start usb-monitor.service
sudo systemctl start air-leakage-test.service
```

### 4. Check service status

```bash
sudo systemctl status air-leakage-test.service
```

### 5. View logs

```bash
# View recent logs
sudo journalctl -u air-leakage-test.service -f

# View logs from boot
sudo journalctl -u air-leakage-test.service -b

# View last 100 lines
sudo journalctl -u air-leakage-test.service -n 100
```

## Service Management

### Start/Stop/Restart

```bash
sudo systemctl start air-leakage-test.service
sudo systemctl stop air-leakage-test.service
sudo systemctl restart air-leakage-test.service
```

### Enable/Disable at boot

```bash
sudo systemctl enable air-leakage-test.service   # Enable at boot
sudo systemctl disable air-leakage-test.service  # Disable at boot
```

### Check if running

```bash
sudo systemctl is-active air-leakage-test.service
```

## Configuration

### Update Service Paths

If you need to change the installation paths, edit the service file:

```bash
sudo nano /etc/systemd/system/air-leakage-test.service
```

After making changes:

```bash
sudo systemctl daemon-reload
sudo systemctl restart air-leakage-test.service
```

### USB Device Access

The service is configured to:
- Access USB devices mounted at `/media` and `/mnt`
- Run with `plugdev` and `dialout` group permissions
- Automatically wait for network to be online before starting

### User Configuration

The service runs as user `bot` by default. To change this:

1. Edit the service file:
   ```bash
   sudo nano /etc/systemd/system/air-leakage-test.service
   ```

2. Change `User=bot` and `Group=bot` to your desired user

3. Reload and restart:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl restart air-leakage-test.service
   ```

## Troubleshooting

### Service fails to start

1. Check logs:
   ```bash
   sudo journalctl -u air-leakage-test.service -n 50
   ```

2. Verify paths exist:
   ```bash
   ls -la /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend/venv/bin/python
   ```

3. Check permissions:
   ```bash
   ls -la /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend/
   ```

### USB devices not accessible

1. Check USB monitor service status:
   ```bash
   sudo systemctl status usb-monitor.service
   sudo journalctl -u usb-monitor.service -n 50
   ```

2. Run USB detection script manually:
   ```bash
   sudo /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/services/ensure-usb-detection.sh
   ```

3. Check udev rules:
   ```bash
   sudo udevadm info /dev/sdb1  # Replace with your USB device
   sudo udevadm test /dev/sdb1
   ```

4. Ensure user is in correct groups:
   ```bash
   sudo usermod -a -G plugdev,dialout bot
   ```

5. Verify USB mount points:
   ```bash
   ls -la /media
   ls -la /mnt
   mount | grep usb
   ```

6. Check service has access:
   ```bash
   sudo systemctl show air-leakage-test.service | grep SupplementaryGroups
   ```

7. Check USB detection log:
   ```bash
   sudo tail -f /var/log/air-leakage-usb-detection.log
   ```

### Service keeps restarting

1. Check for errors in logs:
   ```bash
   sudo journalctl -u air-leakage-test.service --since "10 minutes ago"
   ```

2. Verify database is accessible:
   ```bash
   ls -la /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend/data/
   ```

3. Check port 8000 is not in use:
   ```bash
   sudo netstat -tulpn | grep 8000
   ```

## Production Recommendations

1. **Use Gunicorn**: For production, uncomment the Gunicorn ExecStart line in the service file
2. **Configure Logging**: Set up log rotation in `/etc/logrotate.d/`
3. **Monitor Service**: Use monitoring tools like `monit` or `supervisor`
4. **Firewall**: Ensure port 8000 is accessible if needed
5. **Backup**: Set up automatic database backups

## Uninstallation

To remove the service:

```bash
sudo systemctl stop air-leakage-test.service
sudo systemctl disable air-leakage-test.service
sudo rm /etc/systemd/system/air-leakage-test.service
sudo systemctl daemon-reload
```

