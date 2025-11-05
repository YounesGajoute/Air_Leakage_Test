# Development Guide

## Default Credentials

For development and testing purposes, use these credentials:

**Admin User:**
- Username: `admin`
- Password: `9012`

**Note:** These are development credentials only. Change passwords in production!

## Testing the Application

1. **Start the backend API:**
   ```bash
   # In the backend directory
   python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
   ```

2. **Start the frontend:**
   ```bash
   # In the frontend directory
   npm run dev
   ```

3. **Access the application:**
   - Frontend: http://localhost:5174
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

4. **Login:**
   - Navigate to http://localhost:5174
   - You'll be redirected to the login page
   - Enter username: `admin`
   - Enter password: `9012`
   - Click "Login"

## Testing Features

After logging in, you can test:
- Main view with dual gauge
- Reference selection
- Test start/stop (requires backend API)
- Navigation between views
- WebSocket connections (requires backend)

## Creating Additional Users

Use the backend API to create users:

```bash
curl -X POST http://localhost:8000/api/settings/users \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <admin_token>" \
  -d '{
    "username": "operator",
    "id_number": "OP001",
    "password": "password123",
    "role": "OPERATOR"
  }'
```

## Troubleshooting

See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for common issues.

