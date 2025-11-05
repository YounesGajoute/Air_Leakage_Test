# Troubleshooting Guide

## Port Already in Use

### Issue: Port 5173 is already in use

**Solution 1: Use Different Port (Already Configured)**
The vite.config.ts has been updated to use port 5174 instead. Just run:
```bash
npm run dev
```

**Solution 2: Kill Process on Port 5173**
If you want to use port 5173:
```bash
# Find process using port 5173
lsof -ti:5173

# Kill the process
kill -9 $(lsof -ti:5173)

# Then run dev server
npm run dev
```

**Solution 3: Change Port in Config**
Edit `vite.config.ts` and change:
```typescript
server: {
  port: 5174,  // Change to any available port
  strictPort: false,  // Allow Vite to find next available port
}
```

## Common Issues

### Module Not Found Errors
```bash
# Clear node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### TypeScript Errors
```bash
# Run type check
npm run type-check

# Clear TypeScript cache
rm -rf node_modules/.cache
```

### WebSocket Connection Errors
- Ensure backend API is running on port 8000
- Check `.env` file has correct `VITE_WS_BASE_URL`
- Verify CORS settings in backend

### Build Errors
```bash
# Clear build cache
rm -rf dist .vite

# Rebuild
npm run build
```

