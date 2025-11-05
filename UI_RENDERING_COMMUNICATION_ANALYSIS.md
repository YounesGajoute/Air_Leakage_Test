# Deep Analysis: Frontend-Backend Communication Related to UI Rendering

## Executive Summary

This document provides a comprehensive analysis of how frontend-backend communication drives UI rendering in the Air Leakage Test System. It covers React component state management, real-time updates via WebSocket, API-triggered renders, loading states, error handling, and the complete data flow from backend to visual representation.

---

## Table of Contents

1. [UI Rendering Architecture Overview](#1-ui-rendering-architecture-overview)
2. [State Management Patterns](#2-state-management-patterns)
3. [API-Driven Rendering](#3-api-driven-rendering)
4. [WebSocket Real-Time Rendering](#4-websocket-real-time-rendering)
5. [Component Rendering Flows](#5-component-rendering-flows)
6. [Loading and Error States](#6-loading-and-error-states)
7. [Data Synchronization](#7-data-synchronization)
8. [Performance Optimization](#8-performance-optimization)
9. [Visual Feedback Patterns](#9-visual-feedback-patterns)
10. [Rendering Lifecycle](#10-rendering-lifecycle)

---

## 1. UI Rendering Architecture Overview

### 1.1 Rendering Pipeline

```
┌─────────────────────────────────────────────────────────────────┐
│                    Backend Data Sources                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ REST API     │  │ WebSocket    │  │ Polling      │        │
│  │ Endpoints    │  │ Messages     │  │ Intervals    │        │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
│         │                 │                 │                 │
└─────────┼─────────────────┼─────────────────┼─────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│              Frontend Service Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ API Services │  │ WebSocket    │  │ State Hooks │        │
│  │ (TypeScript) │  │ Client       │  │ (useAuth)   │        │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
└─────────┼─────────────────┼─────────────────┼─────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│              React Component State                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ useState()   │  │ useEffect()  │  │ useRef()     │        │
│  │ State Vars   │  │ Side Effects │  │ Refs         │        │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
└─────────┼─────────────────┼─────────────────┼─────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                   UI Rendering                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ Components   │  │ SVG Graphics │  │ Dynamic UI   │        │
│  │ (React)      │  │ (Gauges)     │  │ Updates      │        │
│  └──────────────┘  └──────────────┘  └──────────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

### 1.2 Key Rendering Components

| Component | Primary Data Source | Update Frequency | Rendering Trigger |
|-----------|-------------------|------------------|-------------------|
| `MainView` | REST + WebSocket | 500ms (WebSocket) / 5s (polling) | State changes |
| `ChamberGauge` | Props (from MainView) | Real-time (WebSocket) | Pressure/time props |
| `StatusControl` | Props (from MainView) | Event-based | Test state changes |
| `BarcodeScanner` | User input + API | On scan | API response |
| `CounterStatus` | REST API | 5s polling | API response |
| `CalibrationView` | REST API | On action | User interaction |

---

## 2. State Management Patterns

### 2.1 MainView State Structure

```typescript
// MainView.tsx - Core state variables
const [testMode, setTestMode] = useState<TestMode>('reference')
const [reference, setReference] = useState<Reference | null>(null)
const [currentReferenceId, setCurrentReferenceId] = useState<string | null>(null)
const [chambers, setChambers] = useState<ChamberState[]>([])
const [systemSettings, setSystemSettings] = useState<SystemSettings | null>(null)
const [statusMessage, setStatusMessage] = useState('System Ready - Press Start to begin test')
const [isRunning, setIsRunning] = useState(false)
const [testState, setTestState] = useState<TestState>('IDLE')
const [elapsedTime, setElapsedTime] = useState(0)
const [counterState, setCounterState] = useState<CounterState | null>(null)
```

**State Categories:**
1. **Configuration State**: `testMode`, `reference`, `systemSettings`
2. **Runtime State**: `isRunning`, `testState`, `elapsedTime`
3. **Chamber State**: `chambers` (array of chamber configurations)
4. **UI State**: `statusMessage`, `counterState`

### 2.2 State Update Patterns

#### Pattern 1: Direct API Response → State Update
```typescript
// Initial load from REST API
const loadTestStatus = async () => {
  const status = await testApi.getTestStatus()
  if (status) {
    setIsRunning(status.test_running || false)
    setTestState(mapStateToTestState(status.test_state))
    setChambers(status.chambers || [])
  }
}
```

#### Pattern 2: WebSocket Message → State Update
```typescript
// Real-time update from WebSocket
const handleTestStatus = (message: any) => {
  if (message.test_state) {
    const mappedState = mapStateToTestState(message.test_state)
    setTestState(mappedState)
    setIsRunning(mappedState !== 'IDLE' && mappedState !== 'COMPLETE')
  }
  if (message.elapsed_sec !== undefined) {
    setElapsedTime(message.elapsed_sec)
  }
  if (message.chambers) {
    setChambers(message.chambers)
  }
}
```

#### Pattern 3: Functional State Update (Preserve Previous State)
```typescript
// Update individual chamber pressure while preserving other properties
const handlePressure = (message: any) => {
  if (message.channels && Array.isArray(message.channels)) {
    setChambers(prevChambers => {
      return prevChambers.map((ch) => {
        const channel = message.channels.find((c: any) => c.chamber === ch.chamber)
        if (channel) {
          // Only update current_pressure, preserve all other properties
          return { ...ch, current_pressure: channel.pressure || 0 }
        }
        return ch
      })
    })
  }
}
```

### 2.3 State Synchronization Challenges

**Challenge 1: Manual Mode vs Reference Mode**
- Manual mode: Uses database chamber configs
- Reference mode: Uses reference data
- Solution: Conditional state merging based on `testMode`

```typescript
// Manual mode: Merge database configs with runtime state
if (testMode === 'manual' && manualChamberConfigs && manualChamberConfigs.length > 0) {
  const mergedChambers: ChamberState[] = []
  for (let idx = 0; idx < 3; idx++) {
    const manualConfig = manualChamberConfigs.find(c => c.chamber === idx)
    const wsChamber = message.chambers.find((c: ChamberState) => c.chamber === idx)
    if (manualConfig) {
      // Use database config for pressure settings, but keep runtime state from WebSocket
      mergedChambers.push({
        ...manualConfig,
        current_pressure: wsChamber?.current_pressure || 0,
        phase: (wsChamber?.phase || 'IDLE') as any,
        result: wsChamber?.result || null,
      })
    }
  }
  setChambers(mergedChambers)
}
```

**Challenge 2: Elapsed Time Calculation**
- Backend provides `elapsed_sec` via WebSocket
- Frontend has client-side fallback calculation
- Solution: Prefer backend time, use client-side as fallback

```typescript
// Client-side fallback for elapsed time
useEffect(() => {
  if (isRunning && testState === 'TESTING') {
    const interval = setInterval(() => {
      const now = Date.now()
      const timeSinceLastUpdate = now - lastUpdateRef.current
      // If backend hasn't updated in 1 second, use client-side calculation
      if (timeSinceLastUpdate > 1000 && testStartTimeRef.current !== null) {
        const elapsed = (now - testStartTimeRef.current) / 1000
        setElapsedTime(elapsed)
      }
    }, 100) // Update every 100ms for smooth progress bar animation
    return () => clearInterval(interval)
  }
}, [isRunning, testState, elapsedTime])
```

---

## 3. API-Driven Rendering

### 3.1 Initial Load Pattern

**Component Mount → API Call → State Update → Render**

```typescript
// MainView.tsx - Component mount effect
useEffect(() => {
  loadTestStatus()  // Initial load
  
  // Connect WebSocket
  wsClient.connect().catch(console.error)
  wsClient.subscribe(['pressure', 'time', 'status', 'test_status', 'counter_status'])
  
  // Set up WebSocket handlers
  wsClient.on('pressure', handlePressure)
  wsClient.on('test_status', handleTestStatus)
  // ...
  
  return () => {
    // Cleanup: Remove handlers
    wsClient.off('pressure', handlePressure)
    wsClient.off('test_status', handleTestStatus)
  }
}, [reference])
```

**Rendering Flow:**
1. Component mounts → `useEffect` runs
2. `loadTestStatus()` called → REST API request
3. API response received → State updated (`setIsRunning`, `setTestState`, `setChambers`)
4. React re-renders → UI updates with new state

### 3.2 User Action → API Call → UI Update

**Example: Starting a Test**

```typescript
const handleStart = async () => {
  // 1. Validation (client-side)
  if (testMode === 'reference' && !currentReferenceId) {
    setStatusMessage('Error: Please scan a barcode before starting the test')
    return
  }
  
  // 2. Safety check (API call)
  const systemStatus = await testApi.getSystemStatus()
  if (!systemStatus || !systemStatus.safe) {
    setStatusMessage('Error: System safety checks failed')
    return
  }
  
  // 3. Start test (API call)
  const success = await testApi.startTest({
    mode: testMode,
    reference_id: currentReferenceId || undefined,
    // ...
  })
  
  // 4. Update UI based on response
  if (success) {
    setIsRunning(true)
    setStatusMessage('Test started successfully')
    setElapsedTime(0)
    await loadTestStatus()  // Reload to get actual state from backend
  } else {
    setStatusMessage('Error: Failed to start test')
    setTestState('ERROR')
  }
}
```

**Rendering Sequence:**
1. User clicks "START" button
2. `handleStart()` called
3. API calls executed (`getSystemStatus`, `startTest`)
4. State updated based on API response
5. UI re-renders:
   - Button disabled (`isRunning` = true)
   - Status message updated
   - Progress bar appears (if `testState` = 'TESTING')
   - Chamber gauges update

### 3.3 Barcode Scanning Flow

```typescript
// BarcodeScanner.tsx
const handleBarcodeScan = async () => {
  setIsProcessing(true)  // UI: Show loading state
  
  try {
    if (testMode === 'sequential') {
      // API call: Validate barcode
      const result = await barcodeApi.validateBarcode(
        scannedBarcode, 
        testMode, 
        user?.id, 
        user?.username
      )
      
      if (result.valid) {
        // Success: Update parent component state
        onBarcodeScanned(
          scannedBarcode,
          result.reference_id || null,
          result.counter_value || null
        )
        setBarcode('')  // Clear input field
      } else {
        // Error: Show error message
        onError(result.error_message || 'Barcode validation failed')
        // Don't clear barcode so user can see what was scanned
      }
    }
  } catch (error: any) {
    onError(error.message || 'Failed to process barcode')
  } finally {
    setIsProcessing(false)  // UI: Hide loading state
  }
}
```

**Parent Component (MainView) Updates:**
```typescript
const handleBarcodeScanned = async (barcode: string, referenceId: string | null, counterValue: number | null) => {
  currentBarcodeRef.current = barcode
  currentCounterRef.current = counterValue
  
  if (referenceId) {
    setCurrentReferenceId(referenceId)
    // Load full reference details
    const ref = await referenceApi.getReference(referenceId)
    if (ref) {
      setReference(ref)  // Triggers UI update showing reference details
      setStatusMessage(`Reference "${referenceId}" loaded successfully`)
      localStorage.setItem('lastReferenceId', referenceId)
    }
  }
}
```

---

## 4. WebSocket Real-Time Rendering

### 4.1 WebSocket Connection Setup

```typescript
// MainView.tsx - WebSocket initialization
useEffect(() => {
  // Connect WebSocket
  wsClient.connect().catch(console.error)
  
  // Subscribe to channels
  wsClient.subscribe(['pressure', 'time', 'status', 'test_status', 'counter_status'])
  
  // Register event handlers
  wsClient.on('pressure', handlePressure)
  wsClient.on('time', handleTime)
  wsClient.on('status', handleStatus)
  wsClient.on('test_status', handleTestStatus)
  wsClient.on('counter_status', handleCounterStatus)
  
  return () => {
    // Cleanup on unmount
    wsClient.off('pressure', handlePressure)
    wsClient.off('time', handleTime)
    wsClient.off('status', handleStatus)
    wsClient.off('test_status', handleTestStatus)
    wsClient.off('counter_status', handleCounterStatus)
  }
}, [reference])
```

### 4.2 Real-Time Pressure Updates

**Backend Broadcasting:**
```python
# backend/main.py - Periodic broadcast
async def broadcast_test_status_periodically():
    while True:
        await asyncio.sleep(0.5)  # Every 500ms
        test_manager = tests.get_test_manager()
        if test_manager.is_test_running():
            broadcast_message = {
                "type": "test_status",
                "chambers": [
                    {
                        "chamber": 0,
                        "current_pressure": 150.5,
                        "phase": "TESTING",
                        # ...
                    },
                    # ...
                ]
            }
            await websocket.manager.broadcast(broadcast_message, channels=["test_status"])
```

**Frontend Rendering:**
```typescript
// MainView.tsx - Pressure update handler
const handlePressure = (message: any) => {
  if (message.channels && Array.isArray(message.channels)) {
    // Update individual chamber pressures - preserve all other chamber properties
    setChambers(prevChambers => {
      return prevChambers.map((ch) => {
        const channel = message.channels.find((c: any) => c.chamber === ch.chamber)
        if (channel) {
          // Only update current_pressure, preserve all other properties
          return { ...ch, current_pressure: channel.pressure || 0 }
        }
        return ch
      })
    })
  }
}
```

**ChamberGauge Rendering:**
```typescript
// ChamberGauge.tsx - Receives pressure as prop
export function ChamberGauge({
  currentPressure,  // Updated via WebSocket → MainView → Props
  targetPressure,
  // ...
}: ChamberGaugeProps) {
  // Calculate progress based on current pressure
  const pressurePercentage = config.maxPressure > 0
    ? Math.min(1, Math.max(0, currentPressure / config.maxPressure))
    : 0
  
  const pressureAngle = config.startAngle + (config.sweepAngle * pressurePercentage)
  
  // Render SVG arc with updated angle
  return (
    <path
      d={arcPaths.pressureArcProgress}  // Recalculated when currentPressure changes
      stroke={`url(#pressureGradient-${chamberIndex})`}
      strokeWidth={Math.max(8, config.innerRadius * 0.15)}
      style={{ 
        transition: `d ${animationDuration}ms ease-in-out`  // Smooth animation
      }}
    />
  )
}
```

**Rendering Flow:**
1. Backend broadcasts pressure update (every 500ms)
2. WebSocket client receives message
3. `handlePressure` called → `setChambers` with updated pressure
4. React re-renders `MainView` with new `chambers` state
5. `ChamberGauge` components receive new `currentPressure` prop
6. SVG arc recalculates → Smooth animation (300ms transition)

### 4.3 Test Status Updates

**Test State Changes:**
```typescript
const handleTestStatus = (message: any) => {
  // Update test state
  if (message.test_state) {
    const mappedState = mapStateToTestState(message.test_state)
    setTestState(mappedState)
    
    // Update isRunning based on state
    if (mappedState !== 'IDLE' && mappedState !== 'COMPLETE' && mappedState !== 'ERROR') {
      setIsRunning(true)
    } else {
      setIsRunning(false)
    }
  }
  
  // Update elapsed time
  if (message.elapsed_sec !== undefined) {
    setElapsedTime(message.elapsed_sec)
    lastUpdateRef.current = Date.now()  // Track backend update time
  }
  
  // Update chamber states
  if (message.chambers && Array.isArray(message.chambers)) {
    setChambers(message.chambers)
  }
}
```

**StatusControl Rendering:**
```typescript
// StatusControl.tsx - Receives test state as prop
export function StatusControl({ 
  testState,  // Updated via WebSocket
  elapsedTime,  // Updated via WebSocket
  totalTime,
  // ...
}: StatusControlProps) {
  // Calculate progress for TESTING phase
  const progress = testState === 'TESTING' && totalTime > 0 
    ? Math.min(1.0, elapsedTime / totalTime) 
    : testState === 'COMPLETE' 
      ? 1.0 
      : 0
  
  // Get phase display name
  const phaseDisplay = getPhaseDisplayName(testState, statusMessage)
  
  // Get colors based on state
  const finalBgColor = getStatusBackgroundColor(testState, statusBgColor)
  const finalBorderColor = getStatusBorderColor(testState, statusBorderColor)
  
  return (
    <div style={{ backgroundColor: finalBgColor, border: `2px solid ${finalBorderColor}` }}>
      {/* Progress bar overlay for TESTING phase */}
      {testState === 'TESTING' && (
        <div
          style={{
            width: `${progress * 100}%`,
            backgroundColor: colors.success,
            transition: 'width 0.1s linear',  // Smooth progress bar animation
          }}
        />
      )}
      <span>{phaseDisplay}</span>
      {testState === 'TESTING' && (
        <span>{Math.round(progress * 100)}%</span>
      )}
    </div>
  )
}
```

**Visual Updates:**
- Background color changes based on `testState`
- Progress bar animates smoothly (0.1s linear transition)
- Phase display text updates
- Percentage updates in real-time

---

## 5. Component Rendering Flows

### 5.1 ChamberGauge Rendering Flow

**Data Flow:**
```
Backend TestManager
  ↓ (WebSocket broadcast every 500ms)
WebSocket Client
  ↓ (handleTestStatus)
MainView State (chambers array)
  ↓ (Props)
ChamberGauge Component
  ↓ (useMemo calculations)
SVG Rendering
```

**Rendering Process:**
```typescript
// ChamberGauge.tsx
export function ChamberGauge({
  currentPressure,  // From props (updated via WebSocket)
  targetPressure,
  currentTime,  // From props (calculated from elapsedTime)
  testDuration,  // From props (from system settings or reference)
  // ...
}: ChamberGaugeProps) {
  // 1. Calculate progress values (useMemo for performance)
  const progressData = useMemo(() => {
    const currentTimeSeconds = currentTime * 60
    const timePercentage = config.maxTimeSeconds > 0 
      ? Math.min(1, Math.max(0, currentTimeSeconds / config.maxTimeSeconds))
      : 0
    
    const pressurePercentage = config.maxPressure > 0
      ? Math.min(1, Math.max(0, currentPressure / config.maxPressure))
      : 0
    
    const timeAngle = config.startAngle + (config.sweepAngle * timePercentage)
    const pressureAngle = config.startAngle + (config.sweepAngle * pressurePercentage)
    
    return {
      timePercentage,
      pressurePercentage,
      timeAngle,
      pressureAngle,
      // ... indicator positions
    }
  }, [currentTime, currentPressure, targetTime, targetPressure, config])
  
  // 2. Generate SVG arcs (useMemo for performance)
  const arcPaths = useMemo(() => ({
    timeArcProgress: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.radius,
      config.startAngle,
      progressData.timeAngle  // Updated angle
    ),
    pressureArcProgress: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.innerRadius,
      config.startAngle,
      progressData.pressureAngle  // Updated angle
    )
  }), [config, helpers, progressData.timeAngle, progressData.pressureAngle])
  
  // 3. Render SVG
  return (
    <svg>
      {/* Progress arcs with gradients */}
      <path
        d={arcPaths.timeArcProgress}
        stroke={`url(#timeGradient-${chamberIndex})`}
        style={{ 
          transition: `d ${animationDuration}ms ease-in-out`  // Smooth animation
        }}
      />
      <path
        d={arcPaths.pressureArcProgress}
        stroke={`url(#pressureGradient-${chamberIndex})`}
        style={{ 
          transition: `d ${animationDuration}ms ease-in-out`  // Smooth animation
        }}
      />
      
      {/* Moving indicators */}
      <circle
        cx={progressData.timeIndicatorPos.x}
        cy={progressData.timeIndicatorPos.y}
        r={6 * scaleFactor}
        fill={timeColor}
      />
      
      {/* Central display panel */}
      <text x={config.centerX} y={config.centerY - 8}>
        {currentTime.toFixed(1)}
      </text>
      <text x={config.centerX} y={config.centerY + 16}>
        {Math.round(currentPressure)}
      </text>
    </svg>
  )
}
```

**Rendering Optimizations:**
- `useMemo` for expensive calculations (progress data, arc paths)
- Smooth CSS transitions (300ms) for arc animations
- Conditional rendering based on `enabled` state
- Warning states trigger visual changes (color, animation)

### 5.2 StatusControl Rendering Flow

```typescript
// StatusControl.tsx
export function StatusControl({ 
  statusMessage,
  isRunning,
  testState,
  elapsedTime,
  totalTime,
  // ...
}: StatusControlProps) {
  // Calculate progress
  const progress = testState === 'TESTING' && totalTime > 0 
    ? Math.min(1.0, elapsedTime / totalTime) 
    : testState === 'COMPLETE' 
      ? 1.0 
      : 0
  
  // Get colors based on state
  const finalBgColor = getStatusBackgroundColor(testState, statusBgColor)
  const finalBorderColor = getStatusBorderColor(testState, statusBorderColor)
  
  return (
    <div>
      {/* Status panel with progress bar */}
      <div style={{ backgroundColor: finalBgColor, border: `2px solid ${finalBorderColor}` }}>
        {/* Progress bar overlay */}
        {testState === 'TESTING' && (
          <div
            style={{
              width: `${progress * 100}%`,
              backgroundColor: colors.success,
              transition: 'width 0.1s linear',  // Smooth progress animation
            }}
          />
        )}
        
        {/* Content overlay */}
        <div style={{ position: 'relative', zIndex: 2 }}>
          <span>{getPhaseDisplayName(testState, statusMessage)}</span>
          {testState === 'TESTING' && (
            <span>{Math.round(progress * 100)}%</span>
          )}
        </div>
      </div>
      
      {/* Control buttons */}
      <button
        onClick={onStart}
        disabled={isRunning}  // Disabled when test is running
        style={{
          backgroundColor: isRunning ? '#cccccc' : colors.success,
          cursor: isRunning ? 'not-allowed' : 'pointer',
        }}
      >
        START
      </button>
      <button
        onClick={onStop}
        disabled={!isRunning}  // Disabled when test is not running
        style={{
          backgroundColor: !isRunning ? '#cccccc' : colors.error,
          cursor: !isRunning ? 'not-allowed' : 'pointer',
        }}
      >
        STOP
      </button>
    </div>
  )
}
```

**Visual State Changes:**
- **IDLE**: Gray background, "START" enabled, "STOP" disabled
- **TESTING**: Green background with progress bar, both buttons enabled
- **COMPLETE**: Green background (100% progress), "START" enabled, "STOP" disabled
- **ERROR**: Red background, "START" enabled, "STOP" disabled

---

## 6. Loading and Error States

### 6.1 Loading State Patterns

**Pattern 1: Initial Load**
```typescript
// CalibrationView.tsx
const [loading, setLoading] = useState(true)

useEffect(() => {
  loadCalibrations()
}, [])

const loadCalibrations = async () => {
  try {
    setLoading(true)
    setError(null)
    const data = await calibrationApi.getChambers()
    setChamberOffsets(data.map((c) => c.offset))
  } catch (err) {
    setError(err instanceof Error ? err.message : 'Failed to load calibrations')
  } finally {
    setLoading(false)
  }
}

// Rendering
if (loading && chamberOffsets.every((o) => o === 0)) {
  return (
    <div style={{ textAlign: 'center', padding: '40px' }}>
      <p style={{ color: colors.textSecondary }}>Loading calibration data...</p>
    </div>
  )
}
```

**Pattern 2: Action Loading (Button Disabled)**
```typescript
// CalibrationView.tsx
const [saving, setSaving] = useState(false)

const applyOffset = async () => {
  try {
    setSaving(true)
    setError(null)
    await calibrationApi.setChamberOffset(currentChamber, offset)
    setSuccess(`Offset of ${offset.toFixed(1)} mbar saved`)
    await loadCalibrations()
  } catch (err) {
    setError(err instanceof Error ? err.message : 'Failed to apply offset')
  } finally {
    setSaving(false)
  }
}

// Rendering
<button
  onClick={applyOffset}
  disabled={saving}  // Disable button during save
  style={{
    backgroundColor: saving ? '#cccccc' : colors.primary,
    cursor: saving ? 'not-allowed' : 'pointer',
  }}
>
  {saving ? 'Saving...' : 'Apply Offset'}
</button>
```

**Pattern 3: Processing State (Barcode Scanner)**
```typescript
// BarcodeScanner.tsx
const [isProcessing, setIsProcessing] = useState(false)

const handleBarcodeScan = async () => {
  setIsProcessing(true)  // Show processing state
  
  try {
    const result = await barcodeApi.validateBarcode(scannedBarcode, ...)
    // Handle result
  } catch (error: any) {
    onError(error.message || 'Failed to process barcode')
  } finally {
    setIsProcessing(false)  // Hide processing state
  }
}

// Rendering
<input
  value={barcode}
  onChange={(e) => setBarcode(e.target.value)}
  disabled={isProcessing}  // Disable input during processing
  placeholder={testMode === 'sequential' ? 'EB3400150' : 'Reference ID'}
/>
```

### 6.2 Error State Patterns

**Pattern 1: Error Message Display**
```typescript
// CalibrationView.tsx
const [error, setError] = useState<string | null>(null)
const [success, setSuccess] = useState<string | null>(null)

const applyOffset = async () => {
  try {
    setError(null)  // Clear previous error
    setSuccess(null)  // Clear previous success
    await calibrationApi.setChamberOffset(currentChamber, offset)
    setSuccess(`Offset of ${offset.toFixed(1)} mbar saved`)
    setTimeout(() => setSuccess(null), 3000)  // Auto-hide after 3 seconds
  } catch (err) {
    setError(err instanceof Error ? err.message : 'Failed to apply offset')
  }
}

// Rendering
{error && (
  <div style={{
    padding: '12px',
    backgroundColor: '#FFEBEE',
    border: `2px solid ${colors.error}`,
    borderRadius: '6px',
    color: colors.error,
    marginBottom: '10px',
  }}>
    {error}
  </div>
)}

{success && (
  <div style={{
    padding: '12px',
    backgroundColor: '#E8F5E9',
    border: `2px solid ${colors.success}`,
    borderRadius: '6px',
    color: colors.success,
    marginBottom: '10px',
  }}>
    {success}
  </div>
)}
```

**Pattern 2: Status Message Error**
```typescript
// MainView.tsx
const [statusMessage, setStatusMessage] = useState('System Ready - Press Start to begin test')

const handleStart = async () => {
  // Validation errors
  if (testMode === 'reference' && !currentReferenceId) {
    setStatusMessage('Error: Please scan a barcode before starting the test')
    return
  }
  
  // API errors
  const systemStatus = await testApi.getSystemStatus()
  if (!systemStatus || !systemStatus.safe) {
    setStatusMessage('Error: System safety checks failed')
    return
  }
  
  const success = await testApi.startTest({...})
  if (!success) {
    setStatusMessage('Error: Failed to start test')
    setTestState('ERROR')
  }
}

// Rendering
<StatusControl
  statusMessage={statusMessage}  // Displays error messages
  statusBgColor={testState === 'ERROR' ? colors.error : colors.statusBg}
  // ...
/>
```

**Pattern 3: Silent Error Handling**
```typescript
// DiagnosticsSection.tsx
const loadValveStatus = async () => {
  try {
    const response = await hardwareApi.getValveStatus()
    setValveStates(response.valves)
  } catch (err: any) {
    // Silently handle 503 (hardware unavailable) - this is expected in development
    const errorMsg = err?.message || ''
    if (errorMsg.includes('503') || errorMsg.includes('Service Unavailable')) {
      return  // Don't show error for expected unavailability
    }
    // Only log unexpected errors
    if (!errorMsg.includes('503')) {
      console.error('Failed to load valve status:', err)
    }
  }
}
```

---

## 7. Data Synchronization

### 7.1 Multi-Source Data Merging

**Challenge: Manual Mode Chamber Configuration**

Manual mode requires merging:
- Database chamber configs (pressure targets, thresholds, tolerances)
- Runtime state from WebSocket (current pressure, phase, result)

**Solution:**
```typescript
// MainView.tsx
if (testMode === 'manual' && manualChamberConfigs && manualChamberConfigs.length > 0) {
  const mergedChambers: ChamberState[] = []
  for (let idx = 0; idx < 3; idx++) {
    const manualConfig = manualChamberConfigs.find(c => c.chamber === idx)
    const wsChamber = message.chambers.find((c: ChamberState) => c.chamber === idx)
    
    if (manualConfig) {
      // Use database config for pressure settings, but keep runtime state from WebSocket
      mergedChambers.push({
        ...manualConfig,  // Database config (target, threshold, tolerance, enabled)
        current_pressure: wsChamber?.current_pressure || 0,  // Runtime state
        phase: (wsChamber?.phase || 'IDLE') as any,  // Runtime state
        result: wsChamber?.result || null,  // Runtime state
      })
    }
  }
  setChambers(mergedChambers)
}
```

### 7.2 Time Synchronization

**Backend Time (Primary) vs Client-Side Time (Fallback)**

```typescript
// MainView.tsx
const lastUpdateRef = useRef<number>(0)  // Track last backend update

// WebSocket handler - Backend time (primary)
const handleTestStatus = (message: any) => {
  if (message.elapsed_sec !== undefined) {
    setElapsedTime(message.elapsed_sec)  // Use backend time
    lastUpdateRef.current = Date.now()  // Track when we got backend update
  }
}

// Client-side fallback - Only if backend hasn't updated recently
useEffect(() => {
  if (isRunning && testState === 'TESTING') {
    const interval = setInterval(() => {
      const now = Date.now()
      const timeSinceLastUpdate = now - lastUpdateRef.current
      
      // If backend hasn't updated in 1 second, use client-side calculation
      if (timeSinceLastUpdate > 1000 && testStartTimeRef.current !== null) {
        const elapsed = (now - testStartTimeRef.current) / 1000
        setElapsedTime(elapsed)
      }
    }, 100)  // Update every 100ms for smooth progress bar animation
    
    return () => clearInterval(interval)
  }
}, [isRunning, testState, elapsedTime])
```

### 7.3 Polling vs WebSocket Synchronization

**Hybrid Approach:**
- **Initial Load**: REST API (`loadTestStatus()`)
- **Real-Time Updates**: WebSocket (every 500ms)
- **Fallback Polling**: REST API every 5 seconds (if test running)

```typescript
// MainView.tsx
// Initial load on mount
useEffect(() => {
  loadTestStatus()  // REST API
}, [])

// WebSocket for real-time updates
useEffect(() => {
  wsClient.on('test_status', handleTestStatus)  // WebSocket (500ms)
}, [])

// Fallback polling when test is running
useEffect(() => {
  if (isRunning) {
    const pollInterval = 5000  // Poll every 5 seconds as fallback
    const interval = setInterval(() => {
      loadTestStatus()  // REST API fallback
    }, pollInterval)
    return () => clearInterval(interval)
  }
}, [isRunning, testState])
```

---

## 8. Performance Optimization

### 8.1 React Performance Optimizations

**useMemo for Expensive Calculations:**
```typescript
// ChamberGauge.tsx
const progressData = useMemo(() => {
  // Expensive calculations (polar to cartesian, angle calculations)
  const timePercentage = config.maxTimeSeconds > 0 
    ? Math.min(1, Math.max(0, currentTimeSeconds / config.maxTimeSeconds))
    : 0
  
  const pressurePercentage = config.maxPressure > 0
    ? Math.min(1, Math.max(0, currentPressure / config.maxPressure))
    : 0
  
  const timeAngle = config.startAngle + (config.sweepAngle * timePercentage)
  const pressureAngle = config.startAngle + (config.sweepAngle * pressurePercentage)
  
  return {
    timePercentage,
    pressurePercentage,
    timeAngle,
    pressureAngle,
    // ... indicator positions
  }
}, [currentTime, currentPressure, targetTime, targetPressure, thresholdPressure, config])
```

**useMemo for SVG Path Generation:**
```typescript
const arcPaths = useMemo(() => ({
  timeArcProgress: helpers.describeArc(
    config.centerX,
    config.centerY,
    config.radius,
    config.startAngle,
    progressData.timeAngle
  ),
  pressureArcProgress: helpers.describeArc(
    config.centerX,
    config.centerY,
    config.innerRadius,
    config.startAngle,
    progressData.pressureAngle
  )
}), [config, helpers, progressData.timeAngle, progressData.pressureAngle])
```

### 8.2 Rendering Frequency Optimization

**WebSocket Update Throttling:**
- Backend broadcasts every 500ms
- Frontend updates state immediately (no throttling)
- React batches state updates automatically

**Polling Interval Optimization:**
- Initial load: On mount
- During test: Every 5 seconds (fallback)
- Counter status: Every 5 seconds (sequential mode only)
- Valve status: Every 1 second (diagnostics only)

**CSS Transitions for Smooth Animation:**
```typescript
// ChamberGauge.tsx
<path
  d={arcPaths.pressureArcProgress}
  style={{ 
    transition: `d ${animationDuration}ms ease-in-out`  // Smooth 300ms transition
  }}
/>

// StatusControl.tsx
<div
  style={{
    width: `${progress * 100}%`,
    transition: 'width 0.1s linear',  // Smooth progress bar animation
  }}
/>
```

---

## 9. Visual Feedback Patterns

### 9.1 Color-Coded States

**Status Colors:**
```typescript
// lib/statusColors.ts
export function getStatusBackgroundColor(testState: TestState, defaultColor?: string): string {
  switch (testState) {
    case 'IDLE':
      return defaultColor || colors.statusBg
    case 'TESTING':
      return colors.success  // Green
    case 'COMPLETE':
      return colors.success  // Green
    case 'ERROR':
      return colors.error  // Red
    default:
      return defaultColor || colors.statusBg
  }
}
```

**Chamber Gauge Colors:**
```typescript
// ChamberGauge.tsx
const timeColor = timeWarning ? "#FF9800" : "#4CAF50"  // Orange warning, green normal
const pressureColor = failed 
  ? colors.error  // Red
  : criticalPressure 
    ? "#F44336"  // Dark red
    : pressureWarning 
      ? "#FF9800"  // Orange
      : "#2196F3"  // Blue
```

### 9.2 Progress Indicators

**Progress Bar (StatusControl):**
```typescript
{testState === 'TESTING' && (
  <div
    style={{
      width: `${progress * 100}%`,
      backgroundColor: colors.success,
      transition: 'width 0.1s linear',  // Smooth animation
    }}
  />
)}
```

**Circular Progress (ChamberGauge):**
- Time arc: Outer ring (green)
- Pressure arc: Inner ring (blue)
- Target markers: Dashed circles
- Threshold marker: Red circle
- Moving indicators: Glowing dots

### 9.3 Warning States

**Time Warning:**
```typescript
const timeWarning = currentTime > targetTime * 0.95  // 95% of target time
```

**Pressure Warning:**
```typescript
const pressureWarning = currentPressure > targetPressure * 1.1  // 10% over target
const criticalPressure = currentPressure > MAX_PRESSURE * 0.95  // 95% of max pressure
```

**Visual Feedback:**
- Warning icons (⚠) appear in gauge center
- Color changes (orange for warning, red for critical)
- Pulsing animation on indicators
- Warning messages below gauge

---

## 10. Rendering Lifecycle

### 10.1 Component Mount Lifecycle

```
1. Component Mounts
   ↓
2. useEffect Hooks Execute
   - loadTestStatus() → REST API call
   - wsClient.connect() → WebSocket connection
   - wsClient.subscribe() → Subscribe to channels
   ↓
3. API Response Received
   - setState() calls → State updated
   ↓
4. React Re-renders
   - Props passed to child components
   - Conditional rendering based on state
   ↓
5. Initial UI Rendered
   - Loading states hidden
   - Data displayed
```

### 10.2 Update Lifecycle

```
1. WebSocket Message Received
   ↓
2. Event Handler Called
   - handleTestStatus(), handlePressure(), etc.
   ↓
3. State Updated
   - setChambers(), setTestState(), setElapsedTime()
   ↓
4. React Re-renders
   - useMemo recalculates (if dependencies changed)
   - Child components receive new props
   ↓
5. UI Updates
   - CSS transitions animate changes
   - Visual feedback (colors, progress bars)
```

### 10.3 Cleanup Lifecycle

```
1. Component Unmounts
   ↓
2. useEffect Cleanup Functions Execute
   - wsClient.off() → Remove event handlers
   - clearInterval() → Stop polling
   - wsClient.disconnect() → Close WebSocket
   ↓
3. State Preserved (if needed)
   - localStorage.setItem() → Save reference ID
   - Refs cleared
```

---

## Summary

### Key Findings

1. **Dual Update Mechanism:**
   - REST API for initial load and fallback
   - WebSocket for real-time updates (500ms intervals)

2. **State Management:**
   - React hooks (`useState`, `useEffect`, `useMemo`)
   - Functional state updates to preserve previous state
   - Conditional merging for manual mode

3. **Performance:**
   - `useMemo` for expensive calculations
   - CSS transitions for smooth animations
   - Optimized polling intervals

4. **Error Handling:**
   - Try-catch blocks in async functions
   - Error state variables
   - User-friendly error messages
   - Silent error handling for expected failures

5. **Visual Feedback:**
   - Color-coded states
   - Progress indicators
   - Warning states
   - Loading states

### Recommendations

1. **Consider React Query:**
   - Automatic caching
   - Background refetching
   - Better error handling

2. **Optimize Re-renders:**
   - `React.memo` for child components
   - `useCallback` for event handlers

3. **Improve Loading States:**
   - Skeleton screens instead of text
   - Progress indicators for long operations

4. **Error Recovery:**
   - Retry mechanisms
   - Offline state handling
   - Better error boundaries

---

**Document Generated:** 2025-01-XX  
**Analysis Scope:** UI rendering and frontend-backend communication  
**Components Analyzed:** MainView, ChamberGauge, StatusControl, BarcodeScanner, CalibrationView, CounterStatus

