# Air Leakage Test System - Complete API Routes Documentation

## Base URL
- **Development**: `http://localhost:8000`
- **Production**: Configure via environment variable `VITE_API_BASE_URL`

---

## Table of Contents
1. [Health Check Endpoints](#health-check-endpoints)
2. [Authentication Routes](#authentication-routes)
3. [Settings Routes](#settings-routes)
4. [Calibration Routes](#calibration-routes)
5. [Test Routes](#test-routes)
6. [Counter Routes](#counter-routes)
7. [WebSocket Routes](#websocket-routes)
8. [Missing Endpoints (Frontend Calls)](#missing-endpoints-frontend-calls)

---

## Health Check Endpoints

### `GET /`
**Description**: Basic health check endpoint  
**Authentication**: None  
**Response**:
```json
{
  "status": "online",
  "service": "Air Leakage Test System",
  "version": "1.0.0"
}
```

### `GET /health`
**Description**: Detailed health check  
**Authentication**: None  
**Response**:
```json
{
  "status": "healthy",
  "service": "Air Leakage Test System",
  "version": "1.0.0"
}
```

### `GET /api/test`
**Description**: Test endpoint to verify API is working  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "message": "API is working",
  "timestamp": "2024-01-01T12:00:00"
}
```

---

## Authentication Routes

**Base Path**: `/api/auth`

### `POST /api/auth/login`
**Description**: Authenticate user with username and password  
**Authentication**: None  
**Request Body**:
```json
{
  "username": "string",
  "password": "string"
}
```
**Response**:
```json
{
  "status": "success",
  "user_id": "string",
  "username": "string",
  "role": "string",
  "token": "string",
  "expires_at": "2024-01-01T12:00:00"
}
```

### `GET /api/auth/me`
**Description**: Get current authenticated user information  
**Authentication**: Required (Bearer token)  
**Headers**: `Authorization: Bearer <token>`  
**Response**:
```json
{
  "id": "string",
  "username": "string",
  "id_number": "string",
  "role": "string",
  "is_active": true,
  "created_at": "2024-01-01T12:00:00",
  "last_login": "2024-01-01T12:00:00"
}
```

### `POST /api/auth/logout`
**Description**: Logout user and invalidate token  
**Authentication**: Optional (Bearer token)  
**Headers**: `Authorization: Bearer <token>` (optional)  
**Response**:
```json
{
  "status": "success",
  "message": "Logged out successfully"
}
```

### `GET /api/auth/roles`
**Description**: Get available roles and their permissions  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "roles": [
    {
      "name": "string",
      "level": 0,
      "permissions": [],
      "tabs": []
    }
  ]
}
```

### `POST /api/auth/refresh`
**Description**: Refresh authentication token  
**Authentication**: Required (Bearer token)  
**Headers**: `Authorization: Bearer <token>`  
**Response**:
```json
{
  "status": "success",
  "token": "string",
  "expires_at": "2024-01-01T12:00:00"
}
```

---

## Settings Routes

**Base Path**: `/api/settings`

### System Settings

#### `GET /api/settings/system`
**Description**: Get all system settings  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "settings": {
    "require_login": false,
    "session_timeout": 600,
    "test_mode": "sequential",
    "test_duration": 30,
    "calibration_method": "offset_only"
  }
}
```

#### `PUT /api/settings/system`
**Description**: Update system settings  
**Authentication**: None  
**Request Body**:
```json
{
  "require_login": false,
  "session_timeout": 600,
  "test_mode": "sequential",
  "test_duration": 30,
  "calibration_method": "offset_only"
}
```
**Response**:
```json
{
  "status": "success",
  "message": "System settings updated"
}
```

### Chamber Settings

#### `GET /api/settings/chambers`
**Description**: Get chamber configurations  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "chambers": [
    {
      "chamber": 0,
      "enabled": true,
      "pressure_target": 150.0,
      "pressure_threshold": 5.0,
      "pressure_tolerance": 2.0
    }
  ]
}
```

#### `POST /api/settings/chambers`
**Description**: Update chamber configurations  
**Authentication**: None  
**Request Body**:
```json
{
  "chambers": [
    {
      "chamber": 0,
      "enabled": true,
      "pressure_target": 150.0,
      "pressure_threshold": 5.0,
      "pressure_tolerance": 2.0
    }
  ]
}
```
**Response**:
```json
{
  "status": "success",
  "message": "Chamber configuration updated"
}
```

### User Management

#### `GET /api/settings/users`
**Description**: Get all users  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "users": [
    {
      "id": "string",
      "username": "string",
      "id_number": "string",
      "role": "string",
      "is_active": true,
      "created_at": "2024-01-01T12:00:00",
      "last_login": "2024-01-01T12:00:00"
    }
  ],
  "count": 0
}
```

#### `POST /api/settings/users`
**Description**: Create a new user  
**Authentication**: None  
**Request Body**:
```json
{
  "username": "string",
  "id_number": "string",
  "password": "string",
  "role": "string"
}
```
**Response**:
```json
{
  "status": "success",
  "user_id": "string",
  "message": "User created successfully"
}
```

#### `PUT /api/settings/users/{user_id}`
**Description**: Update a user  
**Authentication**: None  
**Path Parameters**: `user_id` (string)  
**Request Body**:
```json
{
  "id_number": "string",
  "role": "string",
  "is_active": true,
  "password": "string"
}
```
**Response**:
```json
{
  "status": "success",
  "user_id": "string",
  "message": "User updated successfully"
}
```

#### `DELETE /api/settings/users/{user_id}`
**Description**: Delete a user  
**Authentication**: None  
**Path Parameters**: `user_id` (string)  
**Response**:
```json
{
  "status": "success",
  "user_id": "string",
  "message": "User deleted successfully"
}
```

---

## Calibration Routes

**Base Path**: `/api/calibration`

### `GET /api/calibration/chambers`
**Description**: Get calibration data for all chambers  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "chambers": [
    {
      "chamber": 0,
      "offset": 0.0,
      "last_calibrated": "2024-01-01T12:00:00",
      "calibrated_by": "string"
    }
  ]
}
```

### `POST /api/calibration/chambers/{chamber_id}/offset`
**Description**: Set calibration offset for a chamber  
**Authentication**: None  
**Path Parameters**: `chamber_id` (int, 0-2)  
**Request Body**:
```json
{
  "offset": 0.0,
  "known_pressure": 0.0
}
```
**Response**:
```json
{
  "status": "success",
  "chamber": 0,
  "offset": 0.0,
  "message": "Calibration offset saved"
}
```

### `GET /api/calibration/history`
**Description**: Get calibration history  
**Authentication**: None  
**Query Parameters**:
- `limit` (int, optional): Number of records to return (default: 100, max: 1000)
- `chamber` (int, optional): Filter by chamber (0-2)

**Response**:
```json
{
  "status": "success",
  "history": [
    {
      "id": 0,
      "chamber": 0,
      "offset": 0.0,
      "calibration_date": "2024-01-01T12:00:00",
      "calibrated_by": "string",
      "known_pressure": 0.0
    }
  ]
}
```

---

## Test Routes

**Base Path**: `/api/tests`

### `GET /api/tests/status`
**Description**: Get current test status  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "test_running": false,
  "test_state": "IDLE",
  "test_mode": "sequential",
  "current_reference": null,
  "current_pressure": [0.0, 0.0, 0.0],
  "time_remaining": 0,
  "elapsed_time": 0,
  "chambers": [
    {
      "chamber": 0,
      "enabled": true,
      "pressure_target": 150.0,
      "pressure_threshold": 5.0,
      "pressure_tolerance": 2.0,
      "current_pressure": 0.0,
      "phase": "IDLE",
      "result": null
    }
  ],
  "statusMessage": "System Ready"
}
```

---

## Counter Routes

**Base Path**: `/api/counter`

### `GET /api/counter/status`
**Description**: Get current counter status  
**Authentication**: None  
**Response**:
```json
{
  "status": "success",
  "current_counter": 0,
  "last_barcode": "string",
  "last_reference_id": "string",
  "last_scan_time": "2024-01-01T12:00:00",
  "scans_today": 0,
  "reset_count": 0,
  "expected_next": 1
}
```

### `POST /api/counter/validate`
**Description**: Validate counter sequence from barcode  
**Authentication**: None  
**Request Body**:
```json
{
  "barcode": "string",
  "user_id": "string",
  "username": "string"
}
```
**Response** (Success):
```json
{
  "status": "success",
  "valid": true,
  "barcode": "string",
  "reference_id": "string",
  "counter_value": 0,
  "message": "Counter validated successfully"
}
```
**Response** (Error):
```json
{
  "status": "error",
  "valid": false,
  "barcode": "string",
  "error_type": "sequence_error",
  "error_message": "Counter Sequence Error\nExpected: 00001\nScanned: 00002",
  "expected_counter": 1,
  "scanned_counter": 2,
  "can_override": true
}
```

### `POST /api/counter/override`
**Description**: Apply quality override for counter validation error  
**Authentication**: None  
**Request Body**:
```json
{
  "barcode": "string",
  "operator_user_id": "string",
  "operator_username": "string",
  "quality_username": "string",
  "quality_password": "string",
  "reason": "string",
  "comment": "string"
}
```
**Response**:
```json
{
  "status": "success",
  "valid": true,
  "override_applied": true,
  "barcode": "string",
  "reference_id": "string",
  "counter_value": 0,
  "message": "Override applied successfully",
  "override_record": {
    "timestamp": "2024-01-01T12:00:00",
    "quality_user": "string"
  }
}
```

---

## WebSocket Routes

**Base Path**: `/ws`

### `WS /ws/telemetry`
**Description**: WebSocket endpoint for real-time telemetry data  
**Authentication**: None  
**Connection**: `ws://localhost:8000/ws/telemetry`

**Client Messages**:
- Subscribe to channels:
  ```json
  {
    "type": "subscribe",
    "channels": ["pressure", "test_status", "counter"]
  }
  ```
- Unsubscribe from channels:
  ```json
  {
    "type": "unsubscribe",
    "channels": ["pressure"]
  }
  ```
- Ping (keepalive):
  ```json
  {
    "type": "ping",
    "timestamp": "2024-01-01T12:00:00"
  }
  ```

**Server Messages**:
- Connection confirmation:
  ```json
  {
    "type": "connected",
    "message": "WebSocket connected successfully"
  }
  ```
- Subscription confirmation:
  ```json
  {
    "type": "subscribed",
    "channels": ["pressure", "test_status"]
  }
  ```
- Pong response:
  ```json
  {
    "type": "pong",
    "timestamp": "2024-01-01T12:00:00"
  }
  ```

---

## Missing Endpoints (Frontend Calls)

The following endpoints are called by the frontend but are **NOT implemented** in the backend:

### ❌ Missing: Reference Management
- `GET /api/refs` - Get all references
- `GET /api/refs/{reference_id}` - Get specific reference

**Frontend Usage**: `referenceApi.ts`

### ❌ Missing: Barcode Validation
- `POST /api/barcode/validate` - Validate barcode
- `POST /api/barcode/scan` - Scan barcode

**Frontend Usage**: `barcodeApi.ts`

### ❌ Missing: Test Control
- `POST /api/tests/start` - Start test
- `POST /api/tests/stop` - Stop test

**Frontend Usage**: `testApi.ts`

### ❌ Missing: IO Status
- `GET /api/io/status` - Get IO/system status

**Frontend Usage**: `testApi.ts` → `getSystemStatus()`

### ❌ Missing: Diagnostics
- `GET /api/settings/diagnostics` - Get system diagnostics

**Frontend Usage**: `settingsApi.ts` → `getDiagnostics()`

---

## Error Responses

All endpoints may return the following error format:

```json
{
  "detail": "Error message description"
}
```

**HTTP Status Codes**:
- `200` - Success
- `400` - Bad Request (validation error)
- `401` - Unauthorized (authentication required or invalid token)
- `404` - Not Found (resource doesn't exist)
- `500` - Internal Server Error

---

## Authentication

Most endpoints require authentication via Bearer token:

```
Authorization: Bearer <token>
```

Tokens are obtained via `/api/auth/login` and expire after 24 hours.

---

## Notes

1. **Chamber IDs**: API uses 0-based indexing (0, 1, 2) while database uses 1-based (1, 2, 3)
2. **Counter Format**: Barcodes are expected in format `REFERENCE_ID + COUNTER` (last 5 digits)
3. **WebSocket**: Real-time updates are available via WebSocket connection
4. **CORS**: Currently allows all origins (`*`) - should be configured for production

---

## Implementation Status

✅ **Implemented Routes**:
- All health check endpoints
- All authentication routes
- All settings routes
- All calibration routes
- Test status endpoint
- All counter routes
- WebSocket telemetry

❌ **Missing Routes**:
- Reference management (`/api/refs/*`)
- Barcode validation (`/api/barcode/*`)
- Test control (`/api/tests/start`, `/api/tests/stop`)
- IO status (`/api/io/status`)
- Diagnostics (`/api/settings/diagnostics`)

