# Air Leakage Test System
## React-Based Touchscreen Frontend Application

**Version:** 1.0.0  
**Date:** 2025-01-27  
**Platform:** Raspberry Pi 5 with Touchscreen Display

---

## Project Overview

This is a modern React-based touchscreen frontend application for the Multi-Chamber Air Leakage Test System. It replaces the Python/Tkinter UI with a web-based interface optimized for kiosk mode operation.

## System Architecture

- **Frontend:** React 18 + TypeScript + Vite + TailwindCSS
- **Backend:** FastAPI (separate repository/installation)
- **Communication:** REST API + WebSockets
- **Deployment:** Chromium in kiosk mode on Raspberry Pi 5

## Project Structure

```
Air_Leakage_Test/
├── frontend/              # React frontend application
├── backend/               # FastAPI backend (if separate)
├── docs/                  # Documentation
├── scripts/               # Deployment and utility scripts
└── README.md              # This file
```

## Quick Start

### Frontend Development

```bash
cd frontend
npm install
npm run dev
```

### Production Build

```bash
cd frontend
npm run build
```

### Kiosk Deployment

See `docs/DEPLOYMENT.md` for detailed deployment instructions.

## Features

- ✅ Modern, touch-optimized UI
- ✅ Real-time pressure monitoring
- ✅ Multi-chamber test support
- ✅ Barcode scanning with counter validation
- ✅ Quality override system
- ✅ Test history and export
- ✅ User authentication and authorization
- ✅ Motor control interface
- ✅ Calibration tools

## Documentation

- [Frontend Setup Guide](docs/FRONTEND_SETUP.md)
- [Backend API Documentation](../BACKEND_API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Architecture Overview](docs/ARCHITECTURE.md)

## License

Proprietary - Techma

