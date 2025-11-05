# Scripts

## install-chromium.sh

Installs Chromium browser for kiosk mode.

```bash
./scripts/install-chromium.sh
```

Or manually:
```bash
sudo apt-get update
sudo apt-get install -y chromium-browser
```

## start-kiosk.sh

Starts the application in kiosk mode using Chromium.

**Prerequisites:**
- Chromium must be installed
- Frontend dev server running (or production build)
- X11 display available

**Usage:**
```bash
# Default URL (http://localhost:5174)
./scripts/start-kiosk.sh

# Custom URL
FRONTEND_URL=http://localhost:3000 ./scripts/start-kiosk.sh
```

**Features:**
- Fullscreen kiosk mode
- No error dialogs
- Disabled screen blanking
- Touch events enabled
- Auto-restart on crash (via systemd)

## Exit Kiosk Mode

Press `Alt+F4` or `Ctrl+Alt+T` to exit kiosk mode.

## Systemd Service

For auto-start on boot, create a systemd service (see `docs/DEPLOYMENT.md`).

