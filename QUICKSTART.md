# Quick Start Guide

## 🚀 Getting Started

### Step 1: Install Frontend Dependencies

```bash
cd frontend
npm install
```

This will install all required packages including:
- React 18
- TypeScript
- Vite
- TailwindCSS
- Radix UI components
- React Router

### Step 2: Configure Environment

```bash
cd frontend
cp .env.example .env
```

Edit `.env` file with your API configuration:
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_WS_BASE_URL=ws://localhost:8000
```

### Step 3: Start Development Server

```bash
npm run dev
```

The application will be available at:
- **Frontend:** http://localhost:5173
- **Backend API:** http://localhost:8000 (should be running separately)

### Step 4: Build for Production

```bash
npm run build
```

Output will be in `frontend/dist/` directory.

## 📋 Available Scripts

```bash
npm run dev          # Start development server
npm run build        # Build for production
npm run preview      # Preview production build
npm run lint         # Run ESLint
npm run type-check   # TypeScript type checking
```

## 🏗️ Project Status

### ✅ Completed
- Project structure created
- TypeScript configuration
- Vite build setup
- TailwindCSS with design system
- Basic routing structure
- Authentication hook and context
- API client setup
- WebSocket client setup
- Type definitions for all domains

### 🚧 To Be Implemented
- Main view components
- Barcode scanning integration
- Counter validation UI
- Quality override dialog
- Test mode selector
- Multi-chamber pressure gauges
- Motor control interface
- Test history view
- Reference management UI
- Settings interface
- Calibration interface
- Diagnostics view

## 📚 Documentation

- [Architecture Overview](docs/ARCHITECTURE.md)
- [Frontend Setup](docs/FRONTEND_SETUP.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Backend API Documentation](../BACKEND_API_DOCUMENTATION.md)
- [Project Structure](STRUCTURE.md)

## 🔧 Troubleshooting

### Port Already in Use
If port 5173 is already in use:
```bash
# Edit vite.config.ts and change port
server: {
  port: 5174  # or any available port
}
```

### Module Not Found Errors
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### TypeScript Errors
```bash
# Run type check to see detailed errors
npm run type-check
```

## 🎯 Next Steps

1. **Start Backend API** (if not already running)
2. **Test Authentication** - Try logging in
3. **Implement Main View** - Start with basic layout
4. **Add Barcode Scanner** - Integrate barcode input
5. **Connect WebSocket** - Test real-time updates
6. **Build Components** - Implement one component at a time

## 💡 Development Tips

- Use the browser DevTools to inspect components
- Check the Network tab for API calls
- Use React DevTools extension for debugging
- Review the TypeScript types in `src/types/` for API contracts
- See `BACKEND_API_DOCUMENTATION.md` for API endpoint details

## 📞 Support

For issues or questions, refer to:
- [Backend API Documentation](../BACKEND_API_DOCUMENTATION.md)
- [Air Leakage Test Specification](../Air_leakage_Test.md)
- [UI Rebuild Roadmap](../UI_REBUILD_ROADMAP.md)

