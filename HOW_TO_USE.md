# How to Use the Air Leakage Test System

## Quick Start

### 1. Start the Backend Server

Open a terminal and run:

```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

Or if you have a virtual environment:

```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend
source venv/bin/activate  # or your venv path
python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

The backend will start on `http://localhost:8000`

### 2. Access the Frontend

The frontend is already deployed and running via nginx. You can access it in several ways:

#### Option A: From the Raspberry Pi (Local)
Open a web browser and navigate to:
```
http://localhost
```
or
```
http://127.0.0.1
```

#### Option B: From Another Device on the Network
If you know the Raspberry Pi's IP address (e.g., `192.168.1.100`), navigate to:
```
http://192.168.1.100
```

To find the Raspberry Pi's IP address:
```bash
hostname -I
```

### 3. Using the Application

1. **Login**: The application will prompt you to log in
   - Default credentials may be available (check backend documentation)
   - Or create a new user via the API

2. **Select Reference**: 
   - Choose a reference configuration for your test
   - Configure test parameters (pressure, time, etc.)

3. **Start Test**:
   - Click the "Start" button to begin the air leakage test
   - Monitor real-time pressure and time readings
   - The system will automatically manage the test cycle

4. **Stop Test**:
   - Click "Stop" to abort a running test if needed

## Running in Background (Production)

### Start Backend as a Service

To run the backend continuously, you can use `systemd` or `screen`/`tmux`:

#### Using screen (quick method):
```bash
screen -S backend
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000
# Press Ctrl+A then D to detach
```

To reattach later:
```bash
screen -r backend
```

#### Using systemd (permanent):
Create `/etc/systemd/system/air-leakage-backend.service`:

```ini
[Unit]
Description=Air Leakage Test Backend API
After=network.target

[Service]
Type=simple
User=bot
WorkingDirectory=/home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend
ExecStart=/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable air-leakage-backend
sudo systemctl start air-leakage-backend
sudo systemctl status air-leakage-backend
```

## Verify Everything is Working

1. **Check Backend**:
   ```bash
   curl http://localhost:8000/health
   ```
   Should return: `{"status":"healthy","service":"Air Leakage Test System","version":"1.0.0"}`

2. **Check Frontend**:
   ```bash
   curl http://localhost
   ```
   Should return HTML content

3. **Check Nginx**:
   ```bash
   sudo systemctl status nginx
   ```
   Should show "active (running)"

## Troubleshooting

### Backend won't start
- Check if port 8000 is already in use: `sudo lsof -i :8000`
- Verify Python dependencies are installed
- Check backend logs for errors

### Frontend shows connection errors
- Ensure backend is running on port 8000
- Check nginx logs: `sudo tail -f /var/log/nginx/error.log`
- Verify nginx configuration: `sudo nginx -t`

### Can't access from other devices
- Check firewall: `sudo ufw status`
- Ensure nginx is listening on all interfaces
- Verify backend is bound to `0.0.0.0` not just `localhost`

## Development Mode

For development with hot-reload:

```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

For frontend development:
```bash
cd /home/bot/Multi_Chamber_Test_Kiosk_UI/Air_Leakage_Test/frontend
npm run dev
```

