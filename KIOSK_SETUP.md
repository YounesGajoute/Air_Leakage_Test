# Kiosk Mode Setup Guide

## Prerequisites

1. **Raspberry Pi with desktop environment** (not headless)
2. **Chromium installed** (already installed ✓)
3. **Frontend dev server running** or production build
4. **X11 display server** running

## Running from Desktop

If you're on the Raspberry Pi desktop, simply run:

```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test
./scripts/start-kiosk.sh
```

## Running from SSH

If you're connected via SSH, you need to set up X11:

### Option 1: Enable X11 Forwarding (Recommended)

```bash
# Connect with X11 forwarding
ssh -X user@raspberrypi

# Or enable in SSH config
echo "X11Forwarding yes" | sudo tee -a /etc/ssh/sshd_config
sudo systemctl restart sshd
```

### Option 2: Use Display :0

```bash
# On the Raspberry Pi (via SSH)
export DISPLAY=:0
xhost +local:
./scripts/start-kiosk.sh
```

### Option 3: Run on Desktop Directly

The easiest way is to:
1. Log in to the Raspberry Pi desktop directly (not via SSH)
2. Open a terminal on the desktop
3. Run the kiosk script

## Troubleshooting

### Error: Missing X server or $DISPLAY

**Solution 1:** Set DISPLAY variable
```bash
export DISPLAY=:0
./scripts/start-kiosk.sh
```

**Solution 2:** Check if X server is running
```bash
ps aux | grep X
# Should show Xorg or similar process
```

**Solution 3:** Start X server if not running
```bash
# Usually X starts automatically on desktop login
# If not, check:
sudo systemctl status display-manager
```

### Error: Cannot connect to X server

**Solution:**
```bash
# Allow local connections
xhost +local:
# Then try again
```

### Test X11 Connection

```bash
# Test if X11 works
xeyes
# Or
xclock
```

If these work, Chromium should work too.

## Auto-Start on Boot

For production, set up auto-start (see `docs/DEPLOYMENT.md`):

1. Create systemd service
2. Configure to start after desktop login
3. Run kiosk script automatically

## Manual Kiosk Command

If you prefer to run manually:

```bash
export DISPLAY=:0
chromium --kiosk --start-fullscreen --app=http://localhost:5174 \
  --noerrdialogs --disable-infobars --incognito \
  --touch-events=enabled
```

## Exit Kiosk Mode

- **Alt+F4** - Close Chromium
- **Ctrl+Alt+T** - Open terminal
- **Ctrl+Alt+F1** - Switch to console

