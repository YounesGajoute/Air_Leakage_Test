# Login Troubleshooting Guide

## Quick Checks

1. **Backend Server Running?**
   ```bash
   cd Air_Leakage_Test/backend
   python3 main.py
   ```
   Should see: `🚀 Starting Air Leakage Test System API...`

2. **Test API Connection**
   Open browser console and test:
   ```javascript
   fetch('http://localhost:8000/api/test')
     .then(r => r.json())
     .then(console.log)
   ```

3. **Check Browser Console**
   - Open Developer Tools (F12)
   - Look for console logs showing login attempts
   - Check for CORS errors or network errors

## Common Issues

### Issue 1: Backend Not Running
**Symptom:** Network error or connection refused
**Solution:** Start the backend server

### Issue 2: CORS Error
**Symptom:** "CORS policy" error in console
**Solution:** Backend CORS is configured to allow all origins, but check if backend is running

### Issue 3: Wrong Credentials
**Symptom:** "Invalid username or password"
**Solution:** 
- Username: `admin` (lowercase, no spaces)
- Password: `9012` (no spaces)
- Try: `operator` / `9012` or `maintenance` / `9012`

### Issue 4: Database Not Found
**Symptom:** "User not found" or database errors
**Solution:** Database should auto-create. Check if `backend/data/techmac_unified.db` exists

### Issue 5: Whitespace in Input
**Symptom:** Login fails even with correct password
**Solution:** Code now trims automatically, but ensure no extra spaces

## Testing Authentication

1. **Direct Database Test:**
   ```bash
   cd Air_Leakage_Test/backend
   python3 << 'EOF'
   from database.database import UnifiedUserDB
   user_db = UnifiedUserDB()
   result = user_db.authenticate_user('admin', '9012')
   print(f"Authentication result: {result}")
   EOF
   ```

2. **API Test:**
   ```bash
   curl -X POST http://localhost:8000/api/auth/login \
     -H "Content-Type: application/json" \
     -d '{"username":"admin","password":"9012"}'
   ```

## Debug Steps

1. Check browser console for errors
2. Check backend logs for authentication attempts
3. Verify database has users:
   - Username: `admin`, Password hash should match `9012`
4. Test API endpoint directly with curl
5. Verify frontend is connecting to correct backend URL (default: `http://localhost:8000`)

## Default Credentials

- **Admin:** `admin` / `9012`
- **Maintenance:** `maintenance` / `9012`  
- **Operator:** `operator` / `9012`

All passwords are: `9012`

