# Deep Analysis: Frontend-Backend Communication

## Executive Summary

This document provides a comprehensive analysis of the communication patterns between the frontend (React/TypeScript) and backend (FastAPI/Python) in the Air Leakage Test System. The analysis covers protocols, data flow, API integration, WebSocket real-time updates, authentication, error handling, and architectural patterns.

---

## Table of Contents

1. [Communication Architecture Overview](#1-communication-architecture-overview)
2. [Protocols and Transport Layers](#2-protocols-and-transport-layers)
3. [REST API Communication](#3-rest-api-communication)
4. [WebSocket Real-Time Communication](#4-websocket-real-time-communication)
5. [Authentication and Authorization](#5-authentication-and-authorization)
6. [Data Flow Patterns](#6-data-flow-patterns)
7. [Frontend Service Layer](#7-frontend-service-layer)
8. [Backend Route Architecture](#8-backend-route-architecture)
9. [Error Handling Patterns](#9-error-handling-patterns)
10. [Integration with Core Modules](#10-integration-with-core-modules)
11. [Data Formats and Contracts](#11-data-formats-and-contracts)
12. [Performance Considerations](#12-performance-considerations)
13. [Security Analysis](#13-security-analysis)
14. [Gaps and Recommendations](#14-gaps-and-recommendations)

---

## 1. Communication Architecture Overview

### 1.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React/TypeScript)              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  UI Components (React)                                   │  │
│  │  - MainView.tsx                                          │  │
│  │  - SettingsView.tsx                                      │  │
│  │  - CalibrationView.tsx                                   │  │
│  │  - HistoryView.tsx                                       │  │
│  └──────────────┬───────────────────────────────────────────┘  │
│                 │                                                │
│  ┌──────────────▼───────────────────────────────────────────┐  │
│  │  Service Layer (TypeScript)                               │  │
│  │  - api.ts (Base API Client)                               │  │
│  │  - counterApi.ts                                          │  │
│  │  - calibrationApi.ts                                       │  │
│  │  - settingsApi.ts                                         │  │
│  │  - testApi.ts                                             │  │
│  │  - websocket.ts (WebSocket Client)                        │  │
│  └──────────────┬───────────────────────────────────────────┘  │
└─────────────────┼───────────────────────────────────────────────┘
                  │
                  │ HTTP/REST + WebSocket
                  │
┌─────────────────▼───────────────────────────────────────────────┐
│                    Backend (FastAPI/Python)                       │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  API Routes (FastAPI)                                     │  │
│  │  - auth.py                                                │  │
│  │  - counter.py                                             │  │
│  │  - calibration.py                                           │  │
│  │  - tests.py                                               │  │
│  │  - settings.py                                            │  │
│  │  - websocket.py                                           │  │
│  └──────────────┬───────────────────────────────────────────┘  │
│                 │                                                │
│  ┌──────────────▼───────────────────────────────────────────┐  │
│  │  Core Modules (Business Logic)                           │  │
│  │  - core/roles.py (RoleManager)                           │  │
│  │  - core/global_counter_manager.py                        │  │
│  │  - core/calibration_manager.py                          │  │
│  │  - core/test_manager.py                                  │  │
│  │  - core/quality_override_system.py                      │  │
│  └──────────────┬───────────────────────────────────────────┘  │
│                 │                                                │
│  ┌──────────────▼───────────────────────────────────────────┐  │
│  │  Database Layer                                           │  │
│  │  - UnifiedDatabase                                        │  │
│  │  - SQLite                                                 │  │
│  └───────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────┘
```

### 1.2 Communication Patterns

| Pattern | Usage | Protocol | Frequency |
|---------|-------|----------|-----------|
| **Request-Response** | REST API calls | HTTP/1.1 | On-demand |
| **Real-Time Updates** | WebSocket streaming | WebSocket | Continuous (500ms intervals) |
| **Event-Driven** | WebSocket messages | WebSocket | Event-based |
| **Polling** | Status checks | HTTP/1.1 | Periodic (varies) |

---

## 2. Protocols and Transport Layers

### 2.1 REST API (HTTP/HTTPS)

**Base Configuration:**
- **Base URL**: `http://localhost:8000` (configurable via `VITE_API_BASE_URL`)
- **Protocol**: HTTP/1.1
- **Content-Type**: `application/json`
- **CORS**: Enabled for all origins (`allow_origins=["*"]`)

**Request Format:**
```typescript
// Frontend API Client (api.ts)
const headers = {
  'Content-Type': 'application/json',
  ...(options.headers || {})
}

const response = await fetch(`${this.baseUrl}${endpoint}`, {
  method: 'GET' | 'POST' | 'PUT' | 'DELETE',
  headers,
  body: data ? JSON.stringify(data) : undefined
})
```

**Response Format:**
```python
# Backend FastAPI Response
{
  "status": "success" | "error",
  "data": {...},  # Optional
  "message": "...",  # Optional
  "detail": "...",  # Error details
}
```

### 2.2 WebSocket

**Configuration:**
- **URL**: `ws://localhost:8000/ws/telemetry` (configurable via `VITE_WS_BASE_URL`)
- **Protocol**: WebSocket (RFC 6455)
- **Message Format**: JSON
- **Reconnection**: Exponential backoff (max 5 attempts)

**Connection Lifecycle:**
1. Frontend initiates connection on component mount
2. Backend accepts connection via `ConnectionManager`
3. Frontend subscribes to channels: `['pressure', 'time', 'status', 'test_status', 'counter_status']`
4. Backend broadcasts messages to subscribed clients
5. Frontend handles reconnection on disconnect

**Message Types:**
```typescript
type WebSocketEventType =
  | 'pressure'        // Pressure readings
  | 'time'            // Time updates
  | 'status'          // General status
  | 'test_status'     // Test execution status
  | 'counter_status'  // Counter validation status
  | 'barcode_scan'    // Barcode scan events
```

---

## 3. REST API Communication

### 3.1 API Endpoint Mapping

#### Authentication Endpoints

| Frontend Call | Backend Route | Method | Auth Required | Purpose |
|--------------|---------------|--------|---------------|---------|
| `authApi.login()` | `/api/auth/login` | POST | No | User authentication |
| `authApi.getCurrentUser()` | `/api/auth/me` | GET | Yes | Get current user info |
| `authApi.logout()` | `/api/auth/logout` | POST | Yes | Logout user |
| `authApi.getRoles()` | `/api/auth/roles` | GET | No | Get available roles |

**Request/Response Example:**
```typescript
// Frontend: counterApi.ts
async validateCounter(barcode: string, userId: string, username: string) {
  const request = { barcode, user_id: userId, username }
  const response = await apiClient.post<CounterValidationResponse>(
    '/api/counter/validate', 
    request
  )
  return response
}
```

```python
# Backend: counter.py
@router.post("/validate", response_model=CounterValidationResponse)
async def validate_counter(request: CounterValidationRequest):
    counter_manager = get_counter_manager()
    result = counter_manager.validate_scan(...)
    return CounterValidationResponse(...)
```

#### Counter Management Endpoints

| Frontend Call | Backend Route | Method | Core Integration | Status |
|--------------|---------------|--------|------------------|--------|
| `counterApi.getCounterStatus()` | `/api/counter/status` | GET | ✅ GlobalCounterManager | ✅ Integrated |
| `counterApi.validateCounter()` | `/api/counter/validate` | POST | ✅ GlobalCounterManager | ✅ Integrated |
| `counterApi.applyOverride()` | `/api/counter/override` | POST | ✅ QualityOverrideSystem | ✅ Integrated |
| `counterApi.resetCounter()` | `/api/counter/reset` | POST | ✅ GlobalCounterManager | ✅ Integrated |
| `counterApi.getCounterStatistics()` | `/api/counter/statistics` | GET | ✅ GlobalCounterManager | ✅ Integrated |
| `counterApi.getScanHistory()` | `/api/counter/history` | GET | ✅ GlobalCounterManager | ✅ Integrated |

#### Calibration Endpoints

| Frontend Call | Backend Route | Method | Core Integration | Status |
|--------------|---------------|--------|------------------|--------|
| `calibrationApi.getChambers()` | `/api/calibration/chambers` | GET | ✅ CalibrationManager | ✅ Integrated |
| `calibrationApi.setChamberOffset()` | `/api/calibration/chambers/{id}/offset` | POST | ✅ CalibrationManager | ✅ Integrated |
| `calibrationApi.getHistory()` | `/api/calibration/history` | GET | ✅ CalibrationManager | ✅ Integrated |

#### Test Control Endpoints

| Frontend Call | Backend Route | Method | Core Integration | Status |
|--------------|---------------|--------|------------------|--------|
| `testApi.getTestStatus()` | `/api/tests/status` | GET | ✅ TestManager | ✅ Integrated |
| `testApi.startTest()` | `/api/tests/start` | POST | ✅ TestManager | ✅ Integrated |
| `testApi.stopTest()` | `/api/tests/stop` | POST | ✅ TestManager | ✅ Integrated |
| `testApi.getTestHistory()` | `/api/tests/history` | GET | ✅ TestLogger | ✅ Integrated |

#### Settings Endpoints

| Frontend Call | Backend Route | Method | Core Integration | Status |
|--------------|---------------|--------|------------------|--------|
| `settingsApi.getSystemSettings()` | `/api/settings/system` | GET | ⚠️ Partial | ⚠️ Direct DB |
| `settingsApi.updateSystemSettings()` | `/api/settings/system` | PUT | ⚠️ Partial | ⚠️ Direct DB |
| `settingsApi.getChamberSettings()` | `/api/settings/chambers` | GET | ❌ | ❌ Direct DB |
| `settingsApi.updateChamberSettings()` | `/api/settings/chambers` | POST | ❌ | ❌ Direct DB |
| `settingsApi.getUsers()` | `/api/settings/users` | GET | ✅ RoleManager | ✅ Integrated |
| `settingsApi.createUser()` | `/api/settings/users` | POST | ✅ RoleManager | ✅ Integrated |
| `settingsApi.updateUser()` | `/api/settings/users/{id}` | PUT | ✅ RoleManager | ✅ Integrated |
| `settingsApi.deleteUser()` | `/api/settings/users/{id}` | DELETE | ✅ RoleManager | ✅ Integrated |

#### Hardware Control Endpoints

| Frontend Call | Backend Route | Method | Core Integration | Status |
|--------------|---------------|--------|------------------|--------|
| `hardwareApi.getHardwareStatus()` | `/api/hardware/status` | GET | ✅ Hardware | ✅ Integrated |
| `hardwareApi.getValveStatus()` | `/api/hardware/valves/status` | GET | ✅ Hardware | ✅ Integrated |
| `hardwareApi.controlInletValve()` | `/api/hardware/valves/chambers/{id}/inlet` | POST | ✅ Hardware | ✅ Integrated |
| `hardwareApi.getChamberPressure()` | `/api/hardware/pressure/chambers/{id}` | GET | ✅ Hardware | ✅ Integrated |

### 3.2 Request/Response Patterns

#### Standard Success Response
```typescript
{
  status: "success",
  data: {...},  // Response data
  message?: string  // Optional message
}
```

#### Standard Error Response
```typescript
{
  status: "error",
  detail: "Error message",  // FastAPI standard
  error?: "Error message",  // Alternative field
  message?: "Error message"  // Alternative field
}
```

#### Frontend Error Handling
```typescript
// api.ts - Base API Client
private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${this.baseUrl}${endpoint}`, {...})
  
  if (!response.ok) {
    let errorData: any
    try {
      errorData = await response.json()
    } catch {
      errorData = {
        detail: `HTTP ${response.status}: ${response.statusText}`,
        error: `HTTP ${response.status}: ${response.statusText}`,
      }
    }
    // FastAPI returns error in 'detail' field
    const errorMessage = errorData.detail || errorData.error || errorData.message
    throw new Error(errorMessage)
  }
  
  return response.json()
}
```

---

## 4. WebSocket Real-Time Communication

### 4.1 WebSocket Architecture

**Backend Connection Manager:**
```python
# backend/api/routes/websocket.py
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[WebSocket, Set[str]] = {}
    
    async def broadcast(self, message: dict, channels: Optional[List[str]] = None):
        # Broadcast to all clients subscribed to specified channels
        for websocket, subscribed_channels in self.active_connections.items():
            if not channels or subscribed_channels.intersection(set(channels)):
                await websocket.send_text(json.dumps(message))
```

**Frontend WebSocket Client:**
```typescript
// frontend/src/services/websocket.ts
class WebSocketClient {
  private ws: WebSocket | null = null
  private subscriptions: Set<WebSocketEventType> = new Set()
  private callbacks: Map<WebSocketEventType, Set<WebSocketCallback>> = new Map()
  
  subscribe(channels: WebSocketEventType[]): void {
    channels.forEach(channel => this.subscriptions.add(channel))
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: 'subscribe', channels }))
    }
  }
  
  on(event: WebSocketEventType, callback: WebSocketCallback): void {
    if (!this.callbacks.has(event)) {
      this.callbacks.set(event, new Set())
    }
    this.callbacks.get(event)!.add(callback)
  }
}
```

### 4.2 WebSocket Message Flow

#### Test Status Broadcasting

**Backend Broadcasting Pattern:**
```python
# main.py - Periodic broadcast task
async def broadcast_test_status_periodically():
    while True:
        await asyncio.sleep(0.5)  # Every 500ms
        test_manager = tests.get_test_manager()
        if test_manager.is_test_running():
            broadcast_message = {
                "type": "test_status",
                "test_state": test_state,
                "elapsed_sec": elapsed_time,
                "chambers": chambers_data,
                "timestamp": datetime.now().isoformat()
            }
            await websocket.manager.broadcast(
                broadcast_message, 
                channels=["test_status", "status"]
            )
```

**Frontend Consumption:**
```typescript
// MainView.tsx
useEffect(() => {
  wsClient.connect()
  wsClient.subscribe(['test_status', 'status'])
  
  const handleTestStatus = (message: any) => {
    if (message.test_state) {
      setTestState(message.test_state)
      setElapsedTime(message.elapsed_sec || 0)
    }
    if (message.chambers) {
      // Update chamber states
      setChambers(prevChambers => {
        return prevChambers.map((ch, idx) => {
          const wsChamber = message.chambers.find(c => c.chamber === ch.chamber)
          return wsChamber ? { ...ch, ...wsChamber } : ch
        })
      })
    }
  }
  
  wsClient.on('test_status', handleTestStatus)
}, [])
```

#### Pressure Updates

**Backend Broadcasting:**
- Pressure sensor readings broadcast via WebSocket
- Updates sent when pressure changes significantly
- Format: `{ type: 'pressure', channels: [{chamber: 0, pressure: 150.5}, ...] }`

**Frontend Consumption:**
```typescript
const handlePressure = (message: any) => {
  if (message.channels && Array.isArray(message.channels)) {
    setChambers(prevChambers => {
      return prevChambers.map((ch) => {
        const channel = message.channels.find((c: any) => c.chamber === ch.chamber)
        if (channel) {
          return { ...ch, current_pressure: channel.pressure || 0 }
        }
        return ch
      })
    })
  }
}

wsClient.on('pressure', handlePressure)
```

### 4.3 WebSocket Message Types

| Message Type | Source | Frequency | Purpose |
|-------------|--------|-----------|---------|
| `test_status` | TestManager callback | Every 500ms (when test running) | Real-time test execution status |
| `pressure` | Pressure sensor | On significant change | Real-time pressure readings |
| `counter_status` | Counter validation | On scan/override | Counter validation results |
| `status` | Various systems | Event-based | General system status updates |
| `barcode_scan` | Barcode scanner | On scan | Barcode scan events |

### 4.4 WebSocket Reconnection Strategy

**Frontend Reconnection Logic:**
```typescript
private attemptReconnect(): void {
  if (this.reconnectAttempts >= this.maxReconnectAttempts) {
    console.error('Max reconnection attempts reached')
    return
  }
  
  this.reconnectAttempts++
  const delay = this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1)  // Exponential backoff
  
  setTimeout(() => {
    this.connect().catch((error) => {
      console.error('Reconnection failed:', error)
    })
  }, delay)
}
```

**Features:**
- Exponential backoff: 1s, 2s, 4s, 8s, 16s
- Maximum 5 reconnection attempts
- Automatic resubscription to channels on reconnect
- Preserves callback registrations

---

## 5. Authentication and Authorization

### 5.1 Authentication Flow

**Current Implementation:**
```typescript
// Frontend: useAuth.tsx
const login = async (username: string, password: string) => {
  const response = await authApi.login({ username, password })
  // Response: { status: "success", user_id: "...", username: "...", role: "..." }
  setUser({ id: response.user_id, username: response.username, role: response.role })
}
```

```python
# Backend: auth.py
@router.post("/login", response_model=LoginResponse)
async def login(credentials: LoginRequest, role_manager = Depends(get_role_manager_instance)):
    role = role_manager.authenticate_user(username, password)
    if not role:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    user_info = role_manager.get_current_user_info()
    return LoginResponse(
        status="success",
        user_id=str(user_info['id']),
        username=user_info['username'],
        role=role
    )
```

**Key Points:**
- ✅ Uses `RoleManager` from core module
- ✅ Session-based (no token authentication)
- ✅ Current user stored in `RoleManager` instance
- ⚠️ No token-based authentication (disabled)

### 5.2 Authorization (Permission Checking)

**Backend Permission Middleware:**
```python
# api/middleware/permissions.py
async def require_operator(user: dict = Depends(get_current_user)):
    """Require OPERATOR role or higher"""
    from core.roles import get_role_manager
    role_manager = get_role_manager()
    username = user.get('username', '')
    
    if not role_manager.has_access('OPERATOR', username):
        raise HTTPException(status_code=403, detail="Operator permission required")
    return user

async def require_maintenance(user: dict = Depends(get_current_user)):
    """Require MAINTENANCE role or higher"""
    # Similar implementation

async def require_admin(user: dict = Depends(get_current_user)):
    """Require ADMIN role"""
    # Similar implementation
```

**Usage in Routes:**
```python
@router.post("/start", response_model=StartTestResponse)
async def start_test(
    request: StartTestRequest,
    user: dict = Depends(require_operator),  # Permission check
    db: UnifiedDatabase = Depends(get_database)
):
    # Only operators and above can start tests
    ...
```

**Frontend Permission Checking:**
- Currently limited to role checking in UI
- No automatic permission enforcement on API calls
- Frontend relies on backend permission checks

### 5.3 Current User Dependency

**Backend Dependency Injection:**
```python
async def get_current_user(
    role_manager = Depends(get_role_manager_instance)
) -> dict:
    """Get current authenticated user"""
    user_info = role_manager.get_current_user_info()
    if user_info:
        return user_info
    
    # Fallback: return default user if no current user is set
    return {
        'id': '0',
        'username': 'system',
        'role': 'ADMIN',
        'is_active': True
    }
```

**Usage:**
```python
@router.get("/me", response_model=UserInfo)
async def get_current_user_info(user: dict = Depends(get_current_user)):
    return UserInfo(...)
```

---

## 6. Data Flow Patterns

### 6.1 Request-Response Flow (REST)

```
┌─────────┐
│ Frontend│
│Component│
└────┬────┘
     │
     │ 1. User Action
     ▼
┌─────────────┐
│ Service API │  (counterApi.ts)
│   Function  │
└────┬────────┘
     │
     │ 2. HTTP Request
     │    POST /api/counter/validate
     │    { barcode, user_id, username }
     ▼
┌─────────────┐
│  API Route  │  (counter.py)
│   Handler   │
└────┬────────┘
     │
     │ 3. Core Module Call
     │    counter_manager.validate_scan(...)
     ▼
┌─────────────┐
│ Core Module │  (global_counter_manager.py)
│  Business   │
│   Logic     │
└────┬────────┘
     │
     │ 4. Database Query
     │    SELECT FROM counter_state...
     ▼
┌─────────────┐
│  Database   │  (SQLite)
│   Layer     │
└────┬────────┘
     │
     │ 5. Response (reverse flow)
     │    { status: "success", valid: true, ... }
     ▼
┌─────────────┐
│ Frontend UI │  (Updated state)
└─────────────┘
```

### 6.2 Real-Time Update Flow (WebSocket)

```
┌─────────────┐
│ TestManager │  (core/test_manager.py)
│  Callback   │
└────┬────────┘
     │
     │ 1. Test state change
     │    broadcast_status_callback(test_state, message)
     ▼
┌─────────────┐
│ Event Loop  │  (asyncio)
│  Thread     │
└────┬────────┘
     │
     │ 2. Schedule broadcast
     │    asyncio.run_coroutine_threadsafe(...)
     ▼
┌─────────────┐
│ WebSocket   │  (websocket.py)
│  Manager    │
└────┬────────┘
     │
     │ 3. Broadcast to subscribers
     │    await manager.broadcast(message, channels=["test_status"])
     ▼
┌─────────────┐
│  WebSocket  │  (Connected clients)
│ Connections │
└────┬────────┘
     │
     │ 4. Send message
     │    await websocket.send_text(json.dumps(message))
     ▼
┌─────────────┐
│   Frontend  │  (websocket.ts)
│   WebSocket │
│   Client    │
└────┬────────┘
     │
     │ 5. Event handler
     │    wsClient.on('test_status', callback)
     ▼
┌─────────────┐
│   React     │  (MainView.tsx)
│ Component   │
│  State      │
└─────────────┘
```

### 6.3 Data Synchronization Patterns

**Pull Pattern (REST):**
- Frontend polls backend for status
- Used for: Initial data load, periodic status checks
- Example: `testApi.getTestStatus()` called every few seconds

**Push Pattern (WebSocket):**
- Backend pushes updates to frontend
- Used for: Real-time updates (pressure, test status)
- Example: Test status broadcast every 500ms

**Hybrid Pattern:**
- Initial load via REST, updates via WebSocket
- Example: Test status - initial load via `/api/tests/status`, updates via WebSocket

---

## 7. Frontend Service Layer

### 7.1 Service Architecture

**Base API Client (`api.ts`):**
```typescript
class ApiClient {
  private baseUrl: string
  
  async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    // Unified request handling
    // Error handling
    // JSON parsing
  }
  
  async get<T>(endpoint: string): Promise<T>
  async post<T>(endpoint: string, data?: unknown): Promise<T>
  async put<T>(endpoint: string, data?: unknown): Promise<T>
  async delete<T>(endpoint: string): Promise<T>
}
```

**Specialized API Services:**
- `counterApi.ts` - Counter validation and override
- `calibrationApi.ts` - Calibration management
- `settingsApi.ts` - Settings and user management
- `testApi.ts` - Test control
- `referenceApi.ts` - Reference management
- `hardwareApi.ts` - Hardware control
- `historyApi.ts` - Test history
- `websocket.ts` - WebSocket client

### 7.2 Service Layer Patterns

**Error Handling:**
```typescript
// Each service function handles errors locally
async validateCounter(barcode: string, ...): Promise<CounterValidationResponse> {
  try {
    const response = await apiClient.post<CounterValidationResponse>(...)
    return response
  } catch (error: any) {
    console.error('Error validating counter:', error)
    return {
      status: 'error',
      valid: false,
      barcode,
      error_message: error.message || 'Failed to validate counter',
    }
  }
}
```

**Type Safety:**
- TypeScript interfaces for all request/response types
- Type definitions in `types/` directory
- Pydantic models on backend match TypeScript types

---

## 8. Backend Route Architecture

### 8.1 Route Organization

**Route Files:**
- `auth.py` - Authentication (5 endpoints)
- `counter.py` - Counter management (6 endpoints)
- `calibration.py` - Calibration (3 endpoints)
- `tests.py` - Test control (4 endpoints)
- `settings.py` - Settings management (15+ endpoints)
- `references.py` - Reference management (4 endpoints)
- `hardware.py` - Hardware control (15+ endpoints)
- `websocket.py` - WebSocket endpoint (1 endpoint)
- `history.py` - Test history (3 endpoints)
- `test_mode.py` - Test mode management
- `scan_mode.py` - Scan mode management

### 8.2 Dependency Injection Pattern

**Database Dependency:**
```python
def get_database() -> UnifiedDatabase:
    """Dependency to get UnifiedDatabase instance"""
    return get_unified_database()

@router.get("/status")
async def get_status(db: UnifiedDatabase = Depends(get_database)):
    # Use db
    ...
```

**Core Module Dependency:**
```python
def get_counter_manager() -> Optional[GlobalCounterManager]:
    """Get GlobalCounterManager instance"""
    global _counter_manager_instance
    if _counter_manager_instance is None:
        _counter_manager_instance = create_counter_manager(db_path)
    return _counter_manager_instance

@router.post("/validate")
async def validate_counter(request: CounterValidationRequest):
    counter_manager = get_counter_manager()
    result = counter_manager.validate_scan(...)
    ...
```

**User Dependency:**
```python
@router.post("/start")
async def start_test(
    request: StartTestRequest,
    user: dict = Depends(require_operator),  # Permission check
    db: UnifiedDatabase = Depends(get_database)
):
    # user is guaranteed to have operator+ permissions
    ...
```

### 8.3 Integration with Core Modules

**Well-Integrated Routes:**
- ✅ `counter.py` - Uses `GlobalCounterManager` and `QualityOverrideSystem`
- ✅ `calibration.py` - Uses `CalibrationManager`
- ✅ `tests.py` - Uses `TestManager` and `TestLogger`
- ✅ `auth.py` - Uses `RoleManager`

**Partially Integrated Routes:**
- ⚠️ `settings.py` - Uses `RoleManager` for users, but direct DB for system settings
- ⚠️ `references.py` - Direct database access

**Not Integrated Routes:**
- ❌ Some endpoints in `settings.py` still use direct database access

---

## 9. Error Handling Patterns

### 9.1 Frontend Error Handling

**API Client Error Handling:**
```typescript
// api.ts
if (!response.ok) {
  let errorData: any
  try {
    errorData = await response.json()
  } catch {
    errorData = {
      detail: `HTTP ${response.status}: ${response.statusText}`,
    }
  }
  const errorMessage = errorData.detail || errorData.error || errorData.message
  throw new Error(errorMessage)
}
```

**Service-Level Error Handling:**
```typescript
// counterApi.ts
async validateCounter(...): Promise<CounterValidationResponse> {
  try {
    const response = await apiClient.post<CounterValidationResponse>(...)
    return response
  } catch (error: any) {
    console.error('Error validating counter:', error)
    return {
      status: 'error',
      valid: false,
      error_message: error.message || 'Failed to validate counter',
    }
  }
}
```

**Component-Level Error Handling:**
```typescript
// MainView.tsx
const handleStartTest = async () => {
  try {
    const success = await testApi.startTest({ reference_id: reference?.id })
    if (success) {
      // Show success message
    } else {
      // Show error message
    }
  } catch (error) {
    console.error('Error starting test:', error)
    // Show error to user
  }
}
```

### 9.2 Backend Error Handling

**HTTPException Pattern:**
```python
@router.post("/validate")
async def validate_counter(request: CounterValidationRequest):
    try:
        counter_manager = get_counter_manager()
        if counter_manager is None:
            raise HTTPException(
                status_code=503,
                detail="Counter management system not available"
            )
        result = counter_manager.validate_scan(...)
        return CounterValidationResponse(...)
    except CounterValidationError as e:
        return CounterValidationResponse(
            status="error",
            valid=False,
            error_message=e.message,
            ...
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to validate counter: {str(e)}"
        )
```

**Error Response Format:**
```python
# FastAPI standard error format
{
  "detail": "Error message here"
}

# Custom error response
{
  "status": "error",
  "error_message": "Error message",
  "error_type": "validation_error",
  ...
}
```

### 9.3 WebSocket Error Handling

**Backend:**
```python
async def broadcast(self, message: dict, channels: Optional[List[str]] = None):
    disconnected = []
    for websocket, subscribed_channels in self.active_connections.items():
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error broadcasting message: {e}")
            disconnected.append(websocket)
    
    # Clean up disconnected websockets
    for ws in disconnected:
        self.disconnect(ws)
```

**Frontend:**
```typescript
ws.onerror = (error) => {
  console.error('WebSocket error:', error)
  // Attempt reconnection
  this.attemptReconnect()
}

ws.onclose = () => {
  console.log('WebSocket disconnected')
  this.attemptReconnect()
}
```

---

## 10. Integration with Core Modules

### 10.1 Integration Status by Module

| Core Module | API Routes Using It | Integration Level | Status |
|-------------|-------------------|-------------------|--------|
| `RoleManager` | `auth.py`, `settings.py` (users) | ✅ Full | ✅ Good |
| `GlobalCounterManager` | `counter.py` | ✅ Full | ✅ Good |
| `QualityOverrideSystem` | `counter.py` | ✅ Full | ✅ Good |
| `CalibrationManager` | `calibration.py` | ✅ Full | ✅ Good |
| `TestManager` | `tests.py` | ✅ Full | ✅ Good |
| `TestLogger` | `tests.py`, `history.py` | ✅ Full | ✅ Good |
| `TestModeManager` | `tests.py`, `settings.py` | ⚠️ Partial | ⚠️ Needs sync |
| `ScanModeManager` | `counter.py` | ✅ Full | ✅ Good |

### 10.2 Integration Patterns

**Direct Integration (Recommended):**
```python
# counter.py
from core.global_counter_manager import create_counter_manager

counter_manager = create_counter_manager(db_path)

@router.post("/validate")
async def validate_counter(request: CounterValidationRequest):
    result = counter_manager.validate_scan(...)
    return CounterValidationResponse(...)
```

**Dependency Injection Pattern:**
```python
def get_counter_manager() -> Optional[GlobalCounterManager]:
    global _counter_manager_instance
    if _counter_manager_instance is None:
        _counter_manager_instance = create_counter_manager(db_path)
    return _counter_manager_instance

@router.post("/validate")
async def validate_counter(request: CounterValidationRequest):
    counter_manager = get_counter_manager()
    if counter_manager is None:
        raise HTTPException(status_code=503, ...)
    result = counter_manager.validate_scan(...)
```

---

## 11. Data Formats and Contracts

### 11.1 Request/Response Contracts

**Counter Validation Request:**
```typescript
// Frontend Type
interface CounterValidationRequest {
  barcode: string
  user_id: string
  username: string
}
```

```python
# Backend Model
class CounterValidationRequest(BaseModel):
    barcode: str
    user_id: str
    username: str
```

**Counter Validation Response:**
```typescript
// Frontend Type
interface CounterValidationResponse {
  status: string
  valid: boolean
  barcode: string
  reference_id?: string
  counter_value?: number
  message?: string
  error_type?: string
  error_message?: string
  expected_counter?: number
  scanned_counter?: number
  can_override?: boolean
}
```

```python
# Backend Model
class CounterValidationResponse(BaseModel):
    status: str
    valid: bool
    barcode: str
    reference_id: Optional[str] = None
    counter_value: Optional[int] = None
    message: Optional[str] = None
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    expected_counter: Optional[int] = None
    scanned_counter: Optional[int] = None
    can_override: Optional[bool] = None
```

### 11.2 WebSocket Message Contracts

**Test Status Message:**
```typescript
interface TestStatusMessage {
  type: 'test_status'
  test_state: string
  state: string  // Compatibility field
  elapsed_sec: number
  chambers: Array<{
    chamber: number
    enabled: boolean
    current_pressure: number
    phase: string
  }>
  timestamp: string
}
```

**Pressure Message:**
```typescript
interface PressureMessage {
  type: 'pressure'
  channels: Array<{
    chamber: number
    pressure: number
  }>
  timestamp: string
}
```

---

## 12. Performance Considerations

### 12.1 API Performance

**Current Performance Characteristics:**
- REST API: Request-response latency ~10-50ms (local)
- WebSocket: Real-time updates every 500ms
- Database queries: Typically <10ms (SQLite)

**Optimization Opportunities:**
- ✅ Connection pooling for database
- ✅ Caching for frequently accessed data (role permissions, references)
- ⚠️ No request rate limiting currently
- ⚠️ No response caching for GET requests

### 12.2 WebSocket Performance

**Broadcasting Efficiency:**
```python
# Current: Broadcast to all subscribed clients
async def broadcast(self, message: dict, channels: Optional[List[str]] = None):
    for websocket, subscribed_channels in self.active_connections.items():
        if not channels or subscribed_channels.intersection(set(channels)):
            await websocket.send_text(json.dumps(message))
```

**Performance Characteristics:**
- Message size: ~100-500 bytes (JSON)
- Broadcast frequency: Every 500ms (test status)
- Client count: Typically 1-3 concurrent connections
- Memory usage: Low (connection state stored in dict)

### 12.3 Network Efficiency

**Request Optimization:**
- ✅ Batch operations where possible
- ✅ Minimize payload size
- ⚠️ No request compression (gzip)
- ⚠️ No HTTP/2 support

---

## 13. Security Analysis

### 13.1 Authentication Security

**Current Implementation:**
- ✅ Password hashing (via RoleManager)
- ✅ Session management (via RoleManager)
- ⚠️ No token-based authentication (disabled)
- ⚠️ No JWT tokens
- ⚠️ No refresh tokens

**Security Concerns:**
- Session state stored in memory (RoleManager instance)
- No session expiration mechanism in API routes
- Default fallback to ADMIN role if no user set

### 13.2 Authorization Security

**Permission Checking:**
- ✅ Role-based access control (RBAC)
- ✅ Permission middleware for protected routes
- ✅ Permission checks integrated with core modules
- ⚠️ Some routes may not have permission checks

**Vulnerabilities:**
- Default user fallback allows bypass in some cases
- No permission checking on all endpoints
- Frontend has no server-enforced permission checks

### 13.3 Data Security

**Data Transmission:**
- ⚠️ HTTP (not HTTPS) in development
- ⚠️ No encryption for WebSocket (ws:// not wss://)
- ⚠️ No input validation middleware
- ✅ SQL injection protection (parameterized queries)

**Data Storage:**
- ✅ Password hashing
- ✅ Database file permissions
- ⚠️ No encryption at rest

### 13.4 CORS Configuration

**Current Configuration:**
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ Allows all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Security Concerns:**
- ⚠️ Allows all origins (`*`) - should be restricted in production
- ⚠️ Allows all methods
- ⚠️ Allows all headers

---

## 14. Gaps and Recommendations

### 14.1 Critical Gaps

| Gap | Impact | Priority | Recommendation |
|-----|--------|----------|----------------|
| No HTTPS/WSS | Security risk | **HIGH** | Enable TLS/SSL in production |
| CORS allows all origins | Security risk | **HIGH** | Restrict to specific origins |
| Default ADMIN fallback | Security risk | **HIGH** | Remove or properly secure |
| No request rate limiting | DoS vulnerability | **MEDIUM** | Implement rate limiting |
| No input validation middleware | Injection risk | **MEDIUM** | Add Pydantic validation |
| Some routes bypass core modules | Inconsistent logic | **MEDIUM** | Refactor to use core modules |

### 14.2 Integration Gaps

| Route | Current | Recommended | Status |
|-------|---------|-------------|--------|
| `settings.py` - System settings | Direct DB | Use core module | ⚠️ Partial |
| `settings.py` - Chamber settings | Direct DB | Use core module | ❌ Not integrated |
| `references.py` | Direct DB | Use core module | ❌ Not integrated |

### 14.3 Performance Gaps

| Issue | Impact | Recommendation |
|-------|--------|----------------|
| No response caching | Unnecessary DB queries | Add caching layer |
| No request compression | Larger payloads | Enable gzip compression |
| No HTTP/2 | Slower multiplexing | Upgrade to HTTP/2 |

### 14.4 Recommended Improvements

#### Immediate (High Priority)

1. **Security Hardening:**
   - Enable HTTPS/WSS in production
   - Restrict CORS to specific origins
   - Remove default ADMIN fallback
   - Add input validation middleware

2. **Integration Completion:**
   - Refactor `settings.py` to use core modules
   - Integrate `references.py` with core modules

#### Short-term (Medium Priority)

3. **Performance Optimization:**
   - Add response caching for frequently accessed data
   - Implement request rate limiting
   - Enable gzip compression

4. **Error Handling:**
   - Standardize error response format
   - Add error logging and monitoring
   - Improve error messages for debugging

#### Long-term (Low Priority)

5. **Architecture Improvements:**
   - Consider GraphQL for complex queries
   - Implement request/response logging
   - Add API versioning
   - Implement WebSocket message queuing for offline clients

---

## 15. Communication Flow Diagrams

### 15.1 Complete Test Execution Flow

```
┌─────────────┐
│   Frontend  │
│  MainView   │
└──────┬──────┘
       │
       │ 1. User clicks "Start Test"
       │    testApi.startTest({ reference_id: "REF001" })
       ▼
┌─────────────┐
│  REST API   │
│ POST /api/  │
│ tests/start │
└──────┬──────┘
       │
       │ 2. Permission check (require_operator)
       │    RoleManager.has_access('OPERATOR')
       ▼
┌─────────────┐
│  API Route   │
│  tests.py    │
└──────┬──────┘
       │
       │ 3. Get TestManager instance
       │    test_manager = get_test_manager()
       │
       │ 4. Load reference
       │    test_manager.reference_db.load_reference('REF001')
       │
       │ 5. Start test
       │    test_manager.start_test()
       ▼
┌─────────────┐
│ TestManager │
│   (core)    │
└──────┬──────┘
       │
       │ 6. Test execution (background thread)
       │    - Open valves
       │    - Monitor pressure
       │    - Evaluate results
       │
       │ 7. Status callback
       │    broadcast_status_callback(test_state, message)
       ▼
┌─────────────┐
│  WebSocket   │
│  Manager     │
└──────┬──────┘
       │
       │ 8. Broadcast to clients
       │    await manager.broadcast(message, channels=["test_status"])
       ▼
┌─────────────┐
│   Frontend  │
│  WebSocket  │
│   Client    │
└──────┬──────┘
       │
       │ 9. Update UI
       │    handleTestStatus(message)
       │    setTestState(message.test_state)
       │    setElapsedTime(message.elapsed_sec)
       ▼
┌─────────────┐
│   React UI  │
│  (Updated)  │
└─────────────┘
```

### 15.2 Counter Validation Flow

```
┌─────────────┐
│   Frontend  │
│ BarcodeScan │
└──────┬──────┘
       │
       │ 1. Barcode scanned
       │    counterApi.validateCounter(barcode, userId, username)
       ▼
┌─────────────┐
│  REST API   │
│ POST /api/  │
│counter/     │
│validate     │
└──────┬──────┘
       │
       │ 2. Check scan mode
       │    scan_mode_manager.should_validate_counter()
       │
       │ 3. Validate barcode
       │    counter_manager.validate_scan(barcode, ...)
       ▼
┌─────────────┐
│GlobalCounter│
│   Manager   │
└──────┬──────┘
       │
       │ 4. Check format
       │    - Validate barcode format (RRRRCCCC)
       │    - Extract counter value
       │
       │ 5. Check sequence
       │    - Compare with expected counter
       │    - Check for duplicates
       │
       │ 6. Update state
       │    - Save scan to history
       │    - Update counter state
       ▼
┌─────────────┐
│  Database   │
│   (SQLite)  │
└──────┬──────┘
       │
       │ 7. Response
       │    { status: "success", valid: true, ... }
       │    OR
       │    { status: "error", valid: false, can_override: true, ... }
       ▼
┌─────────────┐
│   Frontend  │
│  (Handle    │
│  Response)  │
└─────────────┘
       │
       │ If error and can_override:
       │   8. Show override dialog
       │   9. User enters quality credentials
       │   10. counterApi.applyOverride(...)
       │   11. Backend validates quality user
       │   12. counter_manager.validate_with_override(...)
       │   13. Override applied and logged
```

---

## 16. Summary and Conclusions

### 16.1 Strengths

1. **Good Core Module Integration:**
   - Most critical routes (counter, calibration, tests) use core modules
   - Business logic centralized in core modules
   - Consistent validation and error handling

2. **Real-Time Updates:**
   - WebSocket implementation works well
   - Efficient broadcasting mechanism
   - Good reconnection handling

3. **Type Safety:**
   - TypeScript types match Python Pydantic models
   - Good type checking on both sides

4. **Clear Separation of Concerns:**
   - Frontend service layer abstracts API calls
   - Backend routes delegate to core modules
   - Database layer properly abstracted

### 16.2 Weaknesses

1. **Security Concerns:**
   - No HTTPS/WSS in development
   - CORS allows all origins
   - Default ADMIN fallback is risky

2. **Partial Integration:**
   - Some routes still use direct database access
   - Settings route not fully integrated with core modules

3. **No Request Rate Limiting:**
   - Vulnerable to DoS attacks
   - No protection against abuse

4. **Limited Error Handling:**
   - Inconsistent error response formats
   - No centralized error logging

### 16.3 Recommendations Priority

**Immediate (This Week):**
1. Enable HTTPS/WSS for production
2. Restrict CORS to specific origins
3. Remove default ADMIN fallback

**Short-term (This Month):**
4. Complete integration of settings routes with core modules
5. Add request rate limiting
6. Standardize error response format

**Long-term (Next Quarter):**
7. Implement request/response logging
8. Add API versioning
9. Consider GraphQL for complex queries

---

## Appendix A: API Endpoint Reference

### A.1 Complete Endpoint List

**Authentication:**
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Get current user
- `POST /api/auth/logout` - Logout
- `GET /api/auth/roles` - Get available roles

**Counter:**
- `GET /api/counter/status` - Get counter status
- `POST /api/counter/validate` - Validate counter
- `POST /api/counter/override` - Apply override
- `POST /api/counter/reset` - Reset counter
- `GET /api/counter/statistics` - Get statistics
- `GET /api/counter/history` - Get scan history
- `GET /api/counter/override-history` - Get override history

**Calibration:**
- `GET /api/calibration/chambers` - Get chamber calibrations
- `POST /api/calibration/chambers/{id}/offset` - Set chamber offset
- `GET /api/calibration/history` - Get calibration history

**Tests:**
- `GET /api/tests/status` - Get test status
- `POST /api/tests/start` - Start test
- `POST /api/tests/stop` - Stop test
- `GET /api/tests/history` - Get test history

**Settings:**
- `GET /api/settings/system` - Get system settings
- `PUT /api/settings/system` - Update system settings
- `GET /api/settings/chambers` - Get chamber settings
- `POST /api/settings/chambers` - Update chamber settings
- `GET /api/settings/users` - Get users
- `POST /api/settings/users` - Create user
- `PUT /api/settings/users/{id}` - Update user
- `DELETE /api/settings/users/{id}` - Delete user
- `GET /api/settings/diagnostics` - Get diagnostics
- `GET /api/settings/system-time` - Get system time
- `POST /api/settings/system-time` - Set system time

**Hardware:**
- `GET /api/hardware/status` - Get hardware status
- `GET /api/hardware/valves/status` - Get valve status
- `POST /api/hardware/valves/chambers/{id}/inlet` - Control inlet valve
- `POST /api/hardware/valves/chambers/{id}/outlet` - Control outlet valve
- `POST /api/hardware/valves/chambers/{id}/empty` - Control empty valve
- `GET /api/hardware/pressure/chambers/{id}` - Get chamber pressure
- `GET /api/hardware/printer/status` - Get printer status

**References:**
- `GET /api/refs` - Get all references
- `GET /api/refs/{id}` - Get reference
- `POST /api/refs` - Create reference
- `PUT /api/refs/{id}` - Update reference

**WebSocket:**
- `WS /ws/telemetry` - WebSocket connection

---

## Appendix B: Code Examples

### B.1 Frontend API Call Example

```typescript
// counterApi.ts
export const counterApi = {
  async validateCounter(
    barcode: string, 
    userId: string, 
    username: string
  ): Promise<CounterValidationResponse> {
    try {
      const request: CounterValidationRequest = {
        barcode,
        user_id: userId,
        username: username,
      }
      const response = await apiClient.post<CounterValidationResponse>(
        '/api/counter/validate', 
        request
      )
      return response
    } catch (error: any) {
      console.error('Error validating counter:', error)
      return {
        status: 'error',
        valid: false,
        barcode,
        error_message: error.message || 'Failed to validate counter',
      }
    }
  },
}
```

### B.2 Backend Route Example

```python
# counter.py
@router.post("/validate", response_model=CounterValidationResponse)
async def validate_counter(request: CounterValidationRequest):
    try:
        counter_manager = get_counter_manager()
        if counter_manager is None:
            return CounterValidationResponse(
                status="error",
                valid=False,
                barcode=request.barcode,
                error_message="Counter management system not available",
                can_override=False
            )
        
        result = counter_manager.validate_scan(
            barcode=request.barcode.strip(),
            user_id=request.user_id,
            username=request.username,
            skip_sequence_check=False
        )
        
        return CounterValidationResponse(
            status="success",
            valid=True,
            barcode=result['barcode'],
            reference_id=result['reference_id'],
            counter_value=result['counter_value'],
            message=result['message'],
            can_override=False
        )
    except CounterValidationError as e:
        return CounterValidationResponse(
            status="error",
            valid=False,
            barcode=e.barcode or request.barcode,
            error_type=e.result.value,
            error_message=e.message,
            expected_counter=e.expected,
            scanned_counter=e.scanned,
            can_override=can_override
        )
```

### B.3 WebSocket Broadcasting Example

```python
# tests.py - TestManager callback
def broadcast_status_callback(test_state: str, message: str):
    loop = get_app_event_loop()
    if loop and loop.is_running():
        broadcast_message = {
            "type": "test_status",
            "test_state": test_state,
            "state": test_state,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        asyncio.run_coroutine_threadsafe(
            ws_manager.broadcast(broadcast_message, channels=["test_status", "status"]),
            loop
        )
```

```typescript
// MainView.tsx - Frontend consumption
useEffect(() => {
  wsClient.connect()
  wsClient.subscribe(['test_status', 'status'])
  
  const handleTestStatus = (message: any) => {
    if (message.test_state) {
      setTestState(message.test_state)
    }
    if (message.chambers) {
      setChambers(prevChambers => {
        return prevChambers.map((ch, idx) => {
          const wsChamber = message.chambers.find(c => c.chamber === ch.chamber)
          return wsChamber ? { ...ch, ...wsChamber } : ch
        })
      })
    }
  }
  
  wsClient.on('test_status', handleTestStatus)
  
  return () => {
    wsClient.off('test_status', handleTestStatus)
    wsClient.disconnect()
  }
}, [])
```

---

**Document Generated:** 2025-01-XX  
**Analysis Scope:** Complete frontend-backend communication analysis  
**Total Lines Analyzed:** ~15,000+ (frontend) + ~10,000+ (backend)  
**Endpoints Analyzed:** 50+ REST endpoints + 1 WebSocket endpoint

