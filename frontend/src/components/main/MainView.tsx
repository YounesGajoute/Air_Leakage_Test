import { useState, useEffect, useRef } from 'react'
import { ChamberGauge } from './ChamberGauge'
import { BarcodeScanner } from './BarcodeScanner'
import { StatusControl } from './StatusControl'
import { colors } from '../../lib/colors'
import type { Reference } from '../../types/reference.types'
import type { TestMode, TestState, ChamberState } from '../../types/test.types'
import type { SystemSettings } from '../../types/settings.types'
import { testApi } from '../../services/testApi'
import { referenceApi } from '../../services/referenceApi'
import { counterApi } from '../../services/counterApi'
import { settingsApi } from '../../services/settingsApi'
import type { CounterState } from '../../types/counter.types'
import wsClient from '../../services/websocket'
import { useAuth } from '../../hooks/useAuth'
import { mapStateToTestState } from '../../lib/testState'
import { getStatusColors } from '../../lib/statusColors'

export default function MainView() {
  const { user } = useAuth()
  const [testMode, setTestMode] = useState<TestMode>('reference')
  const [reference, setReference] = useState<Reference | null>(null)
  const [currentReferenceId, setCurrentReferenceId] = useState<string | null>(null)
  const [chambers, setChambers] = useState<ChamberState[]>([])
  const [systemSettings, setSystemSettings] = useState<SystemSettings | null>(null)
  const [manualChamberConfigs, setManualChamberConfigs] = useState<ChamberState[] | null>(null)
  const [statusMessage, setStatusMessage] = useState('System Ready - Press Start to begin test')
  const [isRunning, setIsRunning] = useState(false)
  const [testState, setTestState] = useState<TestState>('IDLE')
  const [elapsedTime, setElapsedTime] = useState(0)
  const [counterState, setCounterState] = useState<CounterState | null>(null)
  const testStartTimeRef = useRef<number | null>(null)
  const currentBarcodeRef = useRef<string | null>(null)
  const currentCounterRef = useRef<number | null>(null)
  const lastUpdateRef = useRef<number>(0) // Track last update to prevent race conditions


  const loadTestStatus = async () => {
    const status = await testApi.getTestStatus()
    if (status) {
      setIsRunning(status.test_running || false)
      // Use test_state directly from TestManager (API response)
      // Map it to ensure it's a valid TestState type
      const mappedState = status.test_state ? mapStateToTestState(status.test_state) : 'IDLE'
      setTestState(mappedState)
      
      const currentTestMode = status.test_mode || testMode
      if (status.test_mode) {
        setTestMode(status.test_mode)
      }
      
      if (status.current_reference) {
        setCurrentReferenceId(status.current_reference)
        // Load full reference details
        const ref = await referenceApi.getReference(status.current_reference)
        if (ref) {
          setReference(ref)
        }
      }
      
      // In manual mode, ALWAYS load and use database chamber configs AND system settings
      if (currentTestMode === 'manual') {
        // Force reload system settings (including test_duration) from database
        try {
          const sysSettings = await settingsApi.getSystemSettings()
          if (sysSettings) {
            console.log('Manual mode: Loaded system settings including test_duration:', sysSettings.test_duration)
            setSystemSettings(sysSettings)
          }
        } catch (error) {
          console.error('Error loading system settings in manual mode:', error)
        }
        
        // Force reload chamber configs from database to ensure we have latest
        try {
          console.log('Manual mode detected - loading chamber settings from database in loadTestStatus')
          const chamberConfigs = await settingsApi.getChamberSettings()
          if (chamberConfigs && chamberConfigs.length > 0) {
            const manualConfigs = chamberConfigs.map((config) => ({
              chamber: config.chamber,
              enabled: config.enabled,
              pressure_target: config.pressure_target,
              pressure_threshold: config.pressure_threshold,
              pressure_tolerance: config.pressure_tolerance,
              current_pressure: 0,
              phase: 'IDLE' as const,
              result: null,
            }))
            setManualChamberConfigs(manualConfigs)
            console.log('Loaded chamber settings from database for manual mode:', manualConfigs)
            
            // Apply database configs, merging with test status runtime data if available
            // Ensure we have all 3 chambers in correct order (0, 1, 2)
            const finalChambers: ChamberState[] = []
            for (let idx = 0; idx < 3; idx++) {
              const manualConfig = manualConfigs.find(c => c.chamber === idx)
              if (manualConfig) {
                // Find matching status chamber if available
                const statusChamber = status.chambers?.find((sc: ChamberState) => sc.chamber === idx)
                finalChambers.push({
                  ...manualConfig,
                  current_pressure: statusChamber?.current_pressure || 0,
                  phase: (statusChamber?.phase || 'IDLE') as any,
                  result: statusChamber?.result || null,
                })
              } else {
                // Fallback if database doesn't have this chamber
                const statusChamber = status.chambers?.find((sc: ChamberState) => sc.chamber === idx)
                finalChambers.push({
                  chamber: idx,
                  enabled: idx < 2,
                  pressure_target: 300,
                  pressure_threshold: 280,
                  pressure_tolerance: 20,
                  current_pressure: statusChamber?.current_pressure || 0,
                  phase: (statusChamber?.phase || 'IDLE') as any,
                  result: statusChamber?.result || null,
                })
              }
            }
            console.log('Final chambers array for manual mode:', finalChambers.map(c => ({
              chamber: c.chamber,
              target: c.pressure_target,
              threshold: c.pressure_threshold,
              tolerance: c.pressure_tolerance
            })))
            setChambers(finalChambers)
          } else {
            console.warn('No chamber configurations found in database for manual mode')
          }
        } catch (error) {
          console.error('Error loading chamber settings from database in loadTestStatus:', error)
        }
      } else {
        // For reference/sequential modes, use chambers from test status
        if (status.chambers && Array.isArray(status.chambers)) {
          setChambers(status.chambers)
        } else {
          // Fallback to defaults
          setChambers([
            { chamber: 0, enabled: true, pressure_target: 300, pressure_threshold: 280, pressure_tolerance: 20, current_pressure: 0, phase: 'IDLE', result: null },
            { chamber: 1, enabled: true, pressure_target: 300, pressure_threshold: 280, pressure_tolerance: 20, current_pressure: 0, phase: 'IDLE', result: null },
            { chamber: 2, enabled: false, pressure_target: 300, pressure_threshold: 280, pressure_tolerance: 20, current_pressure: 0, phase: 'IDLE', result: null },
          ])
        }
      }
      
      
      // Prefer backend elapsed_time if available, otherwise calculate from time_remaining
      if (status.test_running) {
        if (status.elapsed_time !== undefined && status.elapsed_time !== null) {
          // Use backend elapsed time (most accurate)
          console.log(`[MainView] Backend elapsed_time: ${status.elapsed_time}s, testState: ${status.test_state}`)
          setElapsedTime(status.elapsed_time)
          lastUpdateRef.current = Date.now() // Track when we got backend update
        } else if (status.time_remaining !== undefined && reference) {
          // Calculate from backend time_remaining (fallback)
          // Use same priority as getTargetTime(): reference.test_duration > reference.parameters.inspection_time > chamber-level
          let totalTimeSeconds = 0
          if (reference.test_duration !== undefined && reference.test_duration !== null) {
            totalTimeSeconds = reference.test_duration // Already in seconds
          } else if (reference.parameters?.inspection_time) {
            totalTimeSeconds = reference.parameters.inspection_time * 60 // Convert minutes to seconds
          } else if (reference.chambers) {
            const chamber = reference.chambers.find(c => c.enabled) || reference.chambers[0]
            if (chamber?.test_duration) {
              totalTimeSeconds = chamber.test_duration
            } else if (chamber?.inspection_time) {
              totalTimeSeconds = chamber.inspection_time * 60
            } else {
              totalTimeSeconds = 15 * 60 // Default 15 minutes
            }
          } else {
            totalTimeSeconds = 15 * 60 // Default 15 minutes
          }
          setElapsedTime(Math.max(0, totalTimeSeconds - status.time_remaining))
          lastUpdateRef.current = Date.now() // Track when we got backend update
        }
        
        // Initialize test start time reference if not set (for client-side fallback)
        if (testStartTimeRef.current === null) {
          testStartTimeRef.current = Date.now()
        }
      } else {
        // Test not running - reset time tracking
        testStartTimeRef.current = null
        setElapsedTime(0)
        lastUpdateRef.current = 0
      }
      
      const statusMsg = status.statusMessage || status.test_state 
        ? `Test ${(status.test_state || 'IDLE').toLowerCase()}`
        : status.test_running 
          ? 'Test running' 
          : 'System Ready'
      setStatusMessage(statusMsg)
    }
  }

  // Load system settings for manual mode (including test_duration)
  useEffect(() => {
    const loadSettings = async () => {
      try {
        const settings = await settingsApi.getSystemSettings()
        console.log('Loaded system settings:', settings)
        setSystemSettings(settings)
        if (testMode === 'manual' && settings.test_duration) {
          console.log(`Manual mode: Test duration loaded from database: ${settings.test_duration} seconds (${settings.test_duration / 60} minutes)`)
        }
      } catch (error) {
        console.error('Error loading system settings:', error)
      }
    }
    loadSettings()
    
    // Also reload when page becomes visible (user might have updated settings)
    const handleVisibilityChange = () => {
      if (!document.hidden) {
        console.log('Page visible - reloading system settings')
        loadSettings()
      }
    }
    
    document.addEventListener('visibilitychange', handleVisibilityChange)
    
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [testMode]) // Reload when test mode changes

  // Load chamber settings from database for manual mode configuration
  // This MUST load from database whenever we're in manual mode or when switching to manual mode
  useEffect(() => {
    const loadChamberSettingsFromDatabase = async () => {
      try {
        // Always load from database to get latest settings
        const chamberConfigs = await settingsApi.getChamberSettings()
        if (chamberConfigs && chamberConfigs.length > 0) {
          console.log('Loaded chamber settings from database:', chamberConfigs)
          
          // Convert chamber configurations from database to ChamberState format
          const updatedChambers = chamberConfigs.map((config) => ({
            chamber: config.chamber,
            enabled: config.enabled,
            pressure_target: config.pressure_target,
            pressure_threshold: config.pressure_threshold,
            pressure_tolerance: config.pressure_tolerance,
            current_pressure: 0, // Will be updated from test status or WebSocket
            phase: 'IDLE' as const,
            result: null,
          }))
          
          // Always store manual chamber configs for use in manual mode
          setManualChamberConfigs(updatedChambers)
          
          // If in manual mode, apply the loaded configurations immediately
          if (testMode === 'manual') {
            console.log('Applying manual mode chamber configurations from database immediately')
            // Ensure we have all 3 chambers in correct order (0, 1, 2)
            setChambers((prevChambers) => {
              const finalChambers: ChamberState[] = []
              for (let idx = 0; idx < 3; idx++) {
                const config = updatedChambers.find(c => c.chamber === idx)
                const prevChamber = prevChambers?.find(c => c.chamber === idx)
                if (config) {
                  finalChambers.push({
                    ...config,
                    current_pressure: prevChamber?.current_pressure || 0,
                    phase: (prevChamber?.phase || 'IDLE') as any,
                    result: prevChamber?.result || null,
                  })
                } else if (prevChamber) {
                  // Keep existing if no config found
                  finalChambers.push(prevChamber)
                } else {
                  // Fallback default
                  finalChambers.push({
                    chamber: idx,
                    enabled: idx < 2,
                    pressure_target: 300,
                    pressure_threshold: 280,
                    pressure_tolerance: 20,
                    current_pressure: 0,
                    phase: 'IDLE' as const,
                    result: null,
                  })
                }
              }
              console.log('Applied chamber configs from database:', finalChambers.map(c => ({
                chamber: c.chamber,
                target: c.pressure_target,
                threshold: c.pressure_threshold,
                tolerance: c.pressure_tolerance
              })))
              return finalChambers
            })
          }
        } else {
          console.warn('No chamber configurations found in database')
        }
      } catch (error) {
        console.error('Error loading chamber settings from database:', error)
      }
    }
    
    // Load chamber settings from database:
    // - On component mount (to always have latest settings)
    // - When test mode changes (especially when switching to manual mode)
    loadChamberSettingsFromDatabase()
    
    // Also reload when page becomes visible (user might have saved settings in another tab)
    const handleVisibilityChange = () => {
      if (!document.hidden && testMode === 'manual') {
        console.log('Page visible and in manual mode - reloading chamber settings')
        loadChamberSettingsFromDatabase()
      }
    }
    
    document.addEventListener('visibilitychange', handleVisibilityChange)
    
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [testMode])

  // Load reference from localStorage on mount
  useEffect(() => {
    const loadStoredReference = async () => {
      const storedReferenceId = localStorage.getItem('lastReferenceId')
      if (storedReferenceId && !reference) {
        try {
          const ref = await referenceApi.getReference(storedReferenceId)
          if (ref) {
            setReference(ref)
            setCurrentReferenceId(storedReferenceId)
            setStatusMessage(`Reference "${storedReferenceId}" loaded`)
          }
        } catch (error) {
          console.error('Error loading stored reference:', error)
          // Clear invalid reference ID
          localStorage.removeItem('lastReferenceId')
        }
      }
    }
    loadStoredReference()
  }, [])

  useEffect(() => {
    loadTestStatus()

    // Connect WebSocket
    wsClient.connect().catch(console.error)
    
    // Subscribe to WebSocket events
    wsClient.subscribe(['pressure', 'time', 'status', 'test_status', 'counter_status'])
    
    const handlePressure = (message: any) => {
      if (message.channels && Array.isArray(message.channels)) {
        // Update individual chamber pressures - preserve all other chamber properties
        setChambers(prevChambers => {
          return prevChambers.map((ch) => {
            // Find channel by chamber number, not array index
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

    const handleTime = (message: any) => {
      if (isRunning && testStartTimeRef.current !== null && reference) {
        const chamber = reference.chambers?.find(c => c.enabled)
        const totalTimeSeconds = chamber?.test_duration || (chamber?.inspection_time ? chamber.inspection_time * 60 : 900) // Default 15 min = 900s
        const remaining = message.value || 0
        setElapsedTime(Math.max(0, totalTimeSeconds - remaining))
      }
    }

    const handleStatus = (message: any) => {
      setStatusMessage(message.message || '')
      if (message.isRunning !== undefined) {
        setIsRunning(message.isRunning)
      }
      // Handle test_state from TestManager (primary source)
      if (message.test_state) {
        const mappedState = mapStateToTestState(message.test_state)
        setTestState(mappedState)
        // Update isRunning based on state
        if (mappedState !== 'IDLE' && mappedState !== 'COMPLETE' && mappedState !== 'ERROR') {
          setIsRunning(true)
        } else if (mappedState === 'COMPLETE' || mappedState === 'ERROR') {
          setIsRunning(false)
        }
      }
      // Also handle 'state' field as fallback
      if (message.state && !message.test_state) {
        const mappedState = mapStateToTestState(message.state)
        setTestState(mappedState)
        // Also update isRunning based on state
        if (mappedState !== 'IDLE' && mappedState !== 'COMPLETE' && mappedState !== 'ERROR') {
          setIsRunning(true)
        } else if (mappedState === 'COMPLETE' || mappedState === 'ERROR') {
          setIsRunning(false)
        }
      }
    }

    const handleTestStatus = (message: any) => {
      // Handle test_state from TestManager (primary source)
      if (message.test_state) {
        const mappedState = mapStateToTestState(message.test_state)
        setTestState(mappedState)
        // Update isRunning based on state
        if (mappedState !== 'IDLE' && mappedState !== 'COMPLETE' && mappedState !== 'ERROR') {
          setIsRunning(true)
        } else if (mappedState === 'COMPLETE' || mappedState === 'ERROR') {
          setIsRunning(false)
        }
      }
      // Also handle 'state' field as fallback
      if (message.state && !message.test_state) {
        const mappedState = mapStateToTestState(message.state)
        setTestState(mappedState)
        // Update isRunning based on state
        if (mappedState !== 'IDLE' && mappedState !== 'COMPLETE' && mappedState !== 'ERROR') {
          setIsRunning(true)
        } else if (mappedState === 'COMPLETE' || mappedState === 'ERROR') {
          setIsRunning(false)
        }
      }
      if (message.elapsed_sec !== undefined) {
        // Use backend elapsed time (most accurate)
        setElapsedTime(message.elapsed_sec)
        lastUpdateRef.current = Date.now() // Track when we got backend update
        // Update test start time reference if not set (for client-side fallback)
        if (testStartTimeRef.current === null) {
          const now = Date.now()
          testStartTimeRef.current = now - (message.elapsed_sec * 1000)
        }
      }
      if (message.progress !== undefined && reference) {
        // Progress information handled by elapsed_sec
      }
      if (message.chambers && Array.isArray(message.chambers)) {
        // In manual mode, merge with database configs to preserve manual mode settings
        if (testMode === 'manual' && manualChamberConfigs && manualChamberConfigs.length > 0) {
          // Ensure all 3 chambers in correct order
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
            } else if (wsChamber) {
              mergedChambers.push(wsChamber)
            } else {
              // Fallback
              mergedChambers.push({
                chamber: idx,
                enabled: idx < 2,
                pressure_target: 300,
                pressure_threshold: 280,
                pressure_tolerance: 20,
                current_pressure: 0,
                phase: 'IDLE' as const,
                result: null,
              })
            }
          }
          console.log('WebSocket merged chambers for manual mode:', mergedChambers.map(c => ({
            chamber: c.chamber,
            target: c.pressure_target,
            threshold: c.pressure_threshold
          })))
          setChambers(mergedChambers)
        } else {
          // For reference/sequential modes, use chambers from WebSocket directly
          setChambers(message.chambers)
        }
      }
      if (message.test_mode) {
        setTestMode(message.test_mode)
      }
    }

    const handleCounterStatus = (message: any) => {
      if (message.current_counter !== undefined) {
        setCounterState({
          current_counter: message.current_counter,
          last_barcode: message.last_barcode || null,
          last_reference_id: message.last_reference_id || null,
          last_scan_time: null,
          scans_today: message.scans_today || 0,
          reset_count: 0,
          expected_next: message.expected_next || message.current_counter + 1,
        })
      }
    }

    wsClient.on('pressure', handlePressure)
    wsClient.on('time', handleTime)
    wsClient.on('status', handleStatus)
    wsClient.on('test_status', handleTestStatus)
    wsClient.on('counter_status', handleCounterStatus)

    const handleVisibilityChange = () => {
      if (!document.hidden) {
        loadTestStatus()
      }
    }

    document.addEventListener('visibilitychange', handleVisibilityChange)

    return () => {
      wsClient.off('pressure', handlePressure)
      wsClient.off('time', handleTime)
      wsClient.off('status', handleStatus)
      wsClient.off('test_status', handleTestStatus)
      wsClient.off('counter_status', handleCounterStatus)
      document.removeEventListener('visibilitychange', handleVisibilityChange)
    }
  }, [reference]) // Removed isRunning to prevent race condition when starting test

  // Load counter status when in sequential mode
  useEffect(() => {
    if (testMode === 'sequential') {
      const loadCounter = async () => {
        try {
          const status = await counterApi.getCounterStatus()
          if (status) {
            setCounterState(status)
          }
        } catch (error) {
          console.error('Error loading counter status:', error)
        }
      }
      
      loadCounter()
      const interval = setInterval(loadCounter, 5000) // Refresh every 5 seconds
      return () => clearInterval(interval)
    } else {
      setCounterState(null)
    }
  }, [testMode])

  // Poll test status when test is running - WebSocket provides real-time updates, polling is fallback
  useEffect(() => {
    if (isRunning) {
      // Use a longer polling interval since WebSocket broadcasts test_status updates every 500ms
      // This polling is just a fallback in case WebSocket fails or misses updates
      // Reduced from 100ms/1000ms to 5000ms to minimize server load
      const pollInterval = 5000 // Poll every 5 seconds as fallback
      
      const interval = setInterval(() => {
        loadTestStatus()
      }, pollInterval)

      return () => clearInterval(interval)
    }
  }, [isRunning, testState]) // Re-create interval when testState changes

  // Update elapsed time when test is running during TESTING phase
  // This is a client-side fallback when backend time is not available
  // Prefer backend elapsed_time from polling/WebSocket over client-side calculation
  useEffect(() => {
    if (isRunning && testState === 'TESTING') {
      // Initialize testStartTimeRef if not set (when entering TESTING phase)
      if (testStartTimeRef.current === null) {
        // Calculate start time based on current elapsedTime (if available from backend)
        // Otherwise use current time
        if (elapsedTime > 0) {
          testStartTimeRef.current = Date.now() - (elapsedTime * 1000)
          console.log(`[MainView] Initialized testStartTimeRef with elapsedTime offset: ${elapsedTime}s`)
        } else {
          testStartTimeRef.current = Date.now()
          console.log(`[MainView] Initialized testStartTimeRef from current time`)
        }
      }
      
      const interval = setInterval(() => {
        // Only update if we don't have recent backend updates
        // Backend updates should take precedence
        const now = Date.now()
        const timeSinceLastUpdate = now - lastUpdateRef.current
        // If backend hasn't updated in 1 second, use client-side calculation
        if (timeSinceLastUpdate > 1000 && testStartTimeRef.current !== null) {
          const elapsed = (now - testStartTimeRef.current) / 1000
          console.log(`[MainView] Client-side elapsedTime update: ${elapsed.toFixed(1)}s (backend last update: ${timeSinceLastUpdate}ms ago)`)
          setElapsedTime(elapsed)
        }
      }, 100) // Update every 100ms for smooth progress bar animation

      return () => clearInterval(interval)
    } else if (testState !== 'TESTING' && testStartTimeRef.current !== null) {
      // Clear testStartTimeRef when exiting TESTING phase
      console.log(`[MainView] Clearing testStartTimeRef (testState changed to ${testState})`)
      testStartTimeRef.current = null
    }
  }, [isRunning, testState, elapsedTime])

  const handleBarcodeScanned = async (barcode: string, referenceId: string | null, counterValue: number | null) => {
    currentBarcodeRef.current = barcode
    currentCounterRef.current = counterValue
    
    if (referenceId) {
      setCurrentReferenceId(referenceId)
      const ref = await referenceApi.getReference(referenceId)
      if (ref) {
        setReference(ref)
        setStatusMessage(`Reference "${referenceId}" loaded successfully`)
        localStorage.setItem('lastReferenceId', referenceId)
      } else {
        setStatusMessage(`Error: Reference "${referenceId}" not found`)
      }
    } else if (testMode === 'reference') {
      // In reference mode, use full barcode as reference ID
      setCurrentReferenceId(barcode)
      const ref = await referenceApi.getReference(barcode)
      if (ref) {
        setReference(ref)
        setStatusMessage(`Reference "${barcode}" loaded successfully`)
        localStorage.setItem('lastReferenceId', barcode)
      } else {
        setStatusMessage(`Error: Reference "${barcode}" not found`)
      }
    }
  }

  const handleStart = async () => {
    // Mode-specific validation
    if (testMode === 'reference' || testMode === 'sequential') {
      if (!currentReferenceId) {
        setStatusMessage('Error: Please scan a barcode before starting the test')
        return
      }
      
      if (testMode === 'sequential' && !currentBarcodeRef.current) {
        setStatusMessage('Error: Please scan a valid barcode with counter validation')
        return
      }
    }

    const systemStatus = await testApi.getSystemStatus()
    if (!systemStatus || !systemStatus.safe) {
      setStatusMessage('Error: System safety checks failed')
      return
    }

    const success = await testApi.startTest({
      mode: testMode,
      barcode: currentBarcodeRef.current || undefined,
      reference_id: currentReferenceId || undefined,
      counter: currentCounterRef.current || undefined,
      operator_id: user?.id || 'current_user',
      operator_username: user?.username || 'operator',
    })

    if (success) {
      setIsRunning(true)
      setStatusMessage('Test started successfully')
      testStartTimeRef.current = Date.now()
      setElapsedTime(0)
      
      // Reload test status immediately to get the actual state from TestManager
      // Don't set testState manually - let TestManager control it
      await loadTestStatus()
      
      // Continue polling to get state updates from TestManager
      setTimeout(() => {
        loadTestStatus()
      }, 500)
    } else {
      setStatusMessage('Error: Failed to start test')
      setTestState('ERROR')
    }
  }

  const handleStop = async () => {
    const success = await testApi.stopTest()
    if (success) {
      setIsRunning(false)
      setStatusMessage('Test stopped by user')
      setTestState('IDLE')
      testStartTimeRef.current = null
      setElapsedTime(0)
    } else {
      setStatusMessage('Error: Failed to stop test')
      setTestState('ERROR')
    }
  }

  // Get chamber parameters - support both new format (chambers) and legacy format (parameters)
  // Also supports manual mode using chamberState and system settings
  // Returns inspection_time in SECONDS (for consistency with test_duration)
  const getChamberConfig = (index: number, chamberState?: ChamberState) => {
    // CRITICAL: In manual mode, ALWAYS use chamberState values directly (skip reference logic)
    // Manual mode values are already in mbar from database, no conversion needed
    if (testMode === 'manual' && chamberState) {
      // Use test_duration directly in seconds (no conversion)
      const testDurationSeconds = systemSettings?.test_duration || 900 // Default 15 minutes = 900 seconds
      
      // In manual mode, use chamberState values directly from database (already in mbar)
      const target = chamberState.pressure_target || 300
      const threshold = chamberState.pressure_threshold || 280
      const tolerance = chamberState.pressure_tolerance || 20
      
      console.log(`getChamberConfig for chamber ${index} (MANUAL MODE): target=${target}, threshold=${threshold}, tolerance=${tolerance}`)
      
      return {
        target: target,
        threshold: threshold,
        tolerance: tolerance,
        enabled: chamberState.enabled,
        inspection_time: testDurationSeconds, // Now in seconds
      }
    }
    
    // Priority 1: Reference chambers (for reference/sequential modes only)
    // Reference values are already in mbar from backend API - NO conversion needed
    if (reference?.chambers) {
      const chamber = reference.chambers.find(c => c.chamber === index) || reference.chambers.find(c => c.chamber === index + 1) || reference.chambers[index]
      if (chamber) {
        // Use test_duration directly from reference (already in seconds)
        // If reference has root-level test_duration, use that; otherwise use chamber-level or default
        const testDurationSeconds = reference.test_duration || chamber.test_duration || 900 // Default 15 min = 900s
        return {
          target: chamber.target_pressure, // Already in mbar - NO conversion
          threshold: chamber.pressure_threshold || (chamber.target_pressure - 20), // Already in mbar - NO conversion
          tolerance: chamber.pressure_tolerance || 20, // Already in mbar - NO conversion
          enabled: chamber.enabled,
          inspection_time: testDurationSeconds, // Now in seconds
        }
      }
    }
    
    // Priority 2: Reference parameters (legacy format)
    // Legacy format values are also in mbar from backend API - NO conversion needed
    if (reference?.parameters) {
      // Legacy format: inspection_time is in minutes, convert to seconds
      const testDurationSeconds = reference.test_duration || (reference.parameters.inspection_time ? reference.parameters.inspection_time * 60 : 900)
      return {
        target: reference.parameters.target_pressure, // Already in mbar - NO conversion
        threshold: reference.parameters.target_pressure - 20, // Already in mbar - NO conversion
        tolerance: 20,
        enabled: true,
        inspection_time: testDurationSeconds, // Now in seconds
      }
    }
    
    // Priority 3: ChamberState values (when no reference and not manual mode)
    if (chamberState && !reference) {
      // Use test_duration directly in seconds (no conversion)
      const testDurationSeconds = systemSettings?.test_duration || 900 // Default 15 minutes = 900 seconds
      
      return {
        target: chamberState.pressure_target || 300,
        threshold: chamberState.pressure_threshold || 280,
        tolerance: chamberState.pressure_tolerance || 20,
        enabled: chamberState.enabled,
        inspection_time: testDurationSeconds, // Now in seconds
      }
    }
    
    // Priority 4: Default values
    const testDurationSeconds = systemSettings?.test_duration || 900 // Default 15 minutes = 900 seconds
    
    return {
      target: 300,
      threshold: 280,
      tolerance: 20,
      enabled: index < 2, // First 2 enabled by default
      inspection_time: testDurationSeconds, // Now in seconds
    }
  }

  // Get status colors using centralized utility
  const statusColors = getStatusColors(testState)
  
  // Get target time in SECONDS for progress bar calculation
  const getTargetTimeSeconds = (): number => {
    // For reference/sequential modes: use reference data
    // Priority: reference.test_duration (root level, in seconds) > reference.parameters.inspection_time > chamber-level values
    if (reference) {
      // Check root-level test_duration first (new format - already in seconds)
      if (reference.test_duration !== undefined && reference.test_duration !== null) {
        return reference.test_duration // Already in seconds
      }
      
      // Check legacy parameters format (inspection_time is in minutes)
      if (reference.parameters?.inspection_time) {
        return reference.parameters.inspection_time * 60 // Convert minutes to seconds
      }
      
      // Check chamber-level values (legacy format)
      if (reference.chambers) {
        const chamber = reference.chambers.find(c => c.enabled) || reference.chambers[0]
        if (chamber?.test_duration) return chamber.test_duration // Already in seconds
        if (chamber?.inspection_time) return chamber.inspection_time * 60 // Convert minutes to seconds
      }
    }
    
    // For manual mode: use system settings or first enabled chamber config
    if (testMode === 'manual') {
      if (systemSettings?.test_duration) {
        return systemSettings.test_duration // Already in seconds
      }
      // Use first enabled chamber's config (now returns inspection_time in seconds)
      const enabledChamber = chambers.find(c => c.enabled) || chambers[0]
      if (enabledChamber) {
        const config = getChamberConfig(enabledChamber.chamber, enabledChamber)
        return config.inspection_time // Already in seconds (no conversion needed)
      }
    }
    
    // Default fallback (15 minutes = 900 seconds)
    return 15 * 60
  }
  
  const targetTimeSeconds = getTargetTimeSeconds()
  
  // Debug logging for targetTime calculation
  useEffect(() => {
    if (testState === 'TESTING') {
      console.log(`[MainView] targetTimeSeconds: ${targetTimeSeconds}s, reference.test_duration: ${reference?.test_duration}, testMode: ${testMode}`)
    }
  }, [testState, targetTimeSeconds, reference, testMode])

  // Mode display names
  const modeNames: Record<TestMode, string> = {
    manual: 'Manual',
    reference: 'Reference',
    sequential: 'Sequential',
  }
  
  // Mode descriptions
  const modeDescriptions: Record<TestMode, string> = {
    manual: 'Manual test with parameters from system settings',
    reference: 'Reference-based test with barcode scanning',
    sequential: 'Sequential test with counter validation',
  }

  return (
    <div style={{ minHeight: '100vh', height: '100vh', backgroundColor: colors.background, overflow: 'hidden' }}>
      <div style={{ padding: '20px', display: 'flex', flexDirection: 'column', gap: '20px', height: 'calc(100vh - 120px)', overflow: 'hidden' }}>
        {/* Mode and Reference Section */}
        <div
          style={{
            backgroundColor: colors.white,
            border: `2px solid ${colors.border}`,
            borderRadius: '10px',
            padding: '20px',
          }}
        >
          <div style={{ marginBottom: '15px' }}>
            <div style={{ fontSize: '14px', color: colors.textSecondary, marginBottom: '5px' }}>
              Test Mode
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '20px', flexWrap: 'wrap' }}>
              <div style={{ fontSize: '16px', fontWeight: 'bold', color: colors.text }}>
                {modeNames[testMode]}
              </div>
              <div style={{ fontSize: '12px', color: colors.textSecondary, fontStyle: 'italic' }}>
                {modeDescriptions[testMode]}
              </div>
            </div>
            
            {/* Mode-specific information */}
            <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {testMode === 'sequential' && counterState && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '15px', flexWrap: 'wrap' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                    <span style={{ fontSize: '14px', color: colors.textSecondary }}>Current Counter:</span>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.primary }}>
                      {counterState.current_counter.toString().padStart(5, '0')}
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                    <span style={{ fontSize: '14px', color: colors.textSecondary }}>Expected Next:</span>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.success }}>
                      {counterState.expected_next.toString().padStart(5, '0')}
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                    <span style={{ fontSize: '14px', color: colors.textSecondary }}>Scans Today:</span>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.text }}>
                      {counterState.scans_today}
                    </span>
                  </div>
                </div>
              )}
              
              {testMode === 'reference' && currentReferenceId && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                  <span style={{ fontSize: '14px', color: colors.textSecondary }}>Reference ID:</span>
                  <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.primary }}>
                    {currentReferenceId}
                  </span>
                </div>
              )}
              
              {testMode === 'manual' && systemSettings && (
                <div style={{ display: 'flex', alignItems: 'center', gap: '15px', flexWrap: 'wrap' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                    <span style={{ fontSize: '14px', color: colors.textSecondary }}>Test Duration:</span>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.text }}>
                      {systemSettings.test_duration ? `${Math.floor(systemSettings.test_duration / 60)} min` : 'N/A'}
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
                    <span style={{ fontSize: '14px', color: colors.textSecondary }}>Calibration Method:</span>
                    <span style={{ fontSize: '14px', fontWeight: 'bold', color: colors.text }}>
                      {systemSettings.calibration_method || 'N/A'}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>
          
          {testMode !== 'manual' && (
            <BarcodeScanner
              testMode={testMode}
              onBarcodeScanned={handleBarcodeScanned}
              onError={(msg) => setStatusMessage(`Error: ${msg}`)}
              currentReferenceId={currentReferenceId}
            />
          )}
        </div>

        {/* Chamber Gauges Section */}
        <div
          style={{
            backgroundColor: colors.white,
            border: `2px solid ${colors.border}`,
            borderRadius: '10px',
            padding: '20px',
            flex: 1,
            minHeight: 0,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(3, 1fr)',
              gap: '20px',
              height: '100%',
            }}
          >
            {[0, 1, 2].map((index) => {
              // Find chamber by index, not array position (chambers might not be in order)
              const chamberState = chambers.find(c => c.chamber === index) || {
                chamber: index,
                enabled: index < 2,
                pressure_target: 300,
                pressure_threshold: 280,
                pressure_tolerance: 20,
                current_pressure: 0,
                phase: 'IDLE',
                result: null,
              }
              
              // Debug logging for manual mode
              if (testMode === 'manual' && index === 0) {
                console.log('Rendering chambers - current chambers array:', chambers.map(c => ({
                  chamber: c.chamber,
                  target: c.pressure_target,
                  threshold: c.pressure_threshold
                })))
              }
              
              // Pass chamberState to getChamberConfig so it can use values in manual mode
              const config = getChamberConfig(index, chamberState)
              
              // Debug logging for manual mode
              if (testMode === 'manual') {
                console.log(`Chamber ${index} config: target=${config.target}, threshold=${config.threshold}, tolerance=${config.tolerance}, from chamberState: target=${chamberState.pressure_target}`)
              }
              
              const failed = chamberState.result === false
              
              // Use chamber-specific values from config (which prioritizes reference, then chamberState, then defaults)
              const chamberTargetPressure = config.target
              const chamberThresholdPressure = config.threshold
              
              // inspection_time is now in seconds (from getChamberConfig)
              const testDurationSeconds = config.inspection_time // Already in seconds
              
              // ChamberGauge expects currentTime, targetTime, maxTime in minutes (for backward compatibility)
              // But testDuration in seconds (preferred)
              const currentTimeMinutes = elapsedTime / 60 // Convert to minutes for gauge display
              const chamberTargetTimeMinutes = testDurationSeconds / 60 // Convert to minutes for gauge display
              const chamberMaxTimeMinutes = testDurationSeconds / 60 // Convert to minutes for gauge display
              
              return (
                <div key={index} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                  <ChamberGauge
                    chamberIndex={index}
                    currentPressure={chamberState.current_pressure}
                    targetPressure={chamberTargetPressure}
                    thresholdPressure={chamberThresholdPressure}
                    tolerance={config.tolerance}
                    enabled={chamberState.enabled}
                    failed={failed}
                    currentTime={currentTimeMinutes}
                    targetTime={chamberTargetTimeMinutes}
                    maxTime={chamberMaxTimeMinutes}
                    testDuration={testDurationSeconds}
                    showWarnings={true}
                  />
                </div>
              )
            })}
          </div>
        </div>

        {/* Status Control Section */}
        <StatusControl
          statusMessage={statusMessage}
          isRunning={isRunning}
          onStart={handleStart}
          onStop={handleStop}
          statusBgColor={statusColors.bg}
          statusBorderColor={statusColors.border}
          statusTextColor={statusColors.text}
          testState={testState}
          elapsedTime={elapsedTime}
          totalTime={targetTimeSeconds}
        />
        {/* Debug logging */}
        {testState === 'TESTING' && (
          <div style={{ position: 'fixed', bottom: 10, right: 10, backgroundColor: 'rgba(0,0,0,0.7)', color: 'white', padding: '10px', borderRadius: '5px', fontSize: '12px', zIndex: 9999 }}>
            <div>testState: {testState}</div>
            <div>elapsedTime: {elapsedTime.toFixed(1)}s</div>
            <div>targetTimeSeconds: {targetTimeSeconds}s</div>
            <div>progress: {targetTimeSeconds > 0 ? ((elapsedTime / targetTimeSeconds) * 100).toFixed(1) : 0}%</div>
            <div>reference.test_duration: {reference?.test_duration || 'N/A'}</div>
          </div>
        )}
      </div>
    </div>
  )
}
