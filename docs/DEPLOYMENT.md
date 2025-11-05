# Deployment Guide

## Raspberry Pi 5 Kiosk Mode Deployment

### Prerequisites

1. Raspberry Pi 5 with touchscreen display
2. Raspberry Pi OS installed
3. Backend API running on port 8000

### Step 1: Install Node.js

```bash
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs
```

### Step 2: Build Frontend

```bash
cd frontend
npm install
npm run build
```

### Step 3: Install Web Server

```bash
sudo apt-get install -y nginx
```

### Step 4: Configure Nginx

Create `/etc/nginx/sites-available/air-leakage-test`:

```nginx
server {
    listen 80;
    server_name localhost;
    
    root /opt/air-leakage-test/frontend/dist;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
    
    location /ws {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/air-leakage-test /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 5: Install Chromium

```bash
sudo apt-get install -y chromium-browser
```

### Step 6: Create Kiosk Script

Create `/opt/air-leakage-test/start-kiosk.sh`:

```bash
#!/bin/bash
xset s off
xset -dpms
xset s noblank
unclutter -idle 0.5 -root &
chromium-browser --kiosk --incognito --disable-infobars http://localhost
```

Make executable:
```bash
chmod +x /opt/air-leakage-test/start-kiosk.sh
```

### Step 7: Configure Auto-start

Edit `~/.config/lxsession/LXDE-pi/autostart`:

```
@lxpanel --profile LXDE-pi
@pcmanfm --desktop --profile LXDE-pi
@xscreensaver -no-splash
@xset s off
@xset -dpms
@xset s noblank
@unclutter -idle 0.5 -root
@chromium-browser --kiosk --incognito --disable-infobars http://localhost
```

### Step 8: Deploy Application

```bash
sudo mkdir -p /opt/air-leakage-test
sudo cp -r frontend/dist /opt/air-leakage-test/frontend/
```

### Testing

1. Reboot Raspberry Pi
2. Application should auto-start in kiosk mode
3. Touchscreen should be responsive

## Troubleshooting

### Display Issues
- Check display configuration: `sudo raspi-config`
- Verify touchscreen calibration

### Network Issues
- Verify backend API is running: `curl http://localhost:8000/health`
- Check firewall settings

### Performance Issues
- Disable unnecessary services
- Optimize Chromium flags
- Check memory usage: `free -h`

