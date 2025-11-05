# Air Leakage Test System - Backend

FastAPI backend for the Air Leakage Test System.

## Setup

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)

### Installation

1. **Create virtual environment** (if not already created):
   ```bash
   python3 -m venv venv
   ```

2. **Install dependencies**:
   ```bash
   ./venv/bin/pip install -r requirements.txt
   ```

3. **Initialize database** (automatic on first run):
   The database will be automatically initialized at `data/techmac_unified.db` when the server starts.

## Running the Server

### Development Mode
```bash
./start.sh
```

Or manually:
```bash
source venv/bin/activate
python3 main.py
```

The server will start on `http://0.0.0.0:8000`

### Production Mode
For production, use a production WSGI server like gunicorn:
```bash
./venv/bin/gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000
```

## API Endpoints

### Health Check
- `GET /` - Basic health check
- `GET /health` - Detailed health check

### Authentication
- `POST /api/auth/login` - Login with username and password
- `GET /api/auth/me` - Get current user info
- `POST /api/auth/logout` - Logout
- `POST /api/auth/refresh` - Refresh token
- `GET /api/auth/roles` - Get available roles

## Database

The database is located at `data/techmac_unified.db` and is automatically initialized with:
- User management tables
- Test result tables
- Reference profile tables
- Calibration data tables
- Configuration tables

## Project Structure

```
backend/
├── api/              # API routes and middleware
│   ├── routes/       # Route handlers
│   └── middleware/   # Custom middleware
├── config/           # Configuration files
├── core/             # Core business logic
├── database/         # Database management
├── data/             # Database files
├── hardware/         # Hardware interface modules
├── main.py           # Application entry point
├── requirements.txt  # Python dependencies
└── start.sh          # Startup script
```

## Development

The server runs with auto-reload enabled in development mode. Changes to Python files will automatically restart the server.

## Testing

To test the server:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "Air Leakage Test System",
  "version": "1.0.0"
}
```

