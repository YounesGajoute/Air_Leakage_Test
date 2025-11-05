import { useState, useEffect, useRef } from 'react'
import { settingsApi } from '../../../services/settingsApi'
import { hardwareApi } from '../../../services/hardwareApi'
import { colors } from '../../../lib/colors'

// GPIO Pin definitions (from constants.py)
const GPIO_PINS = {
  START_BTN: 25,
  STOP_BTN: 16,
  STATUS_LED_GREEN: 4,
  STATUS_LED_RED: 23,
  STATUS_LED_YELLOW: 18,
}

interface ValveStates {
  inlet: boolean[]
  outlet: boolean[]
  empty: boolean[]
}

export default function DiagnosticsSection() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [diagnostics, setDiagnostics] = useState<any>(null)

  // Valve Control State
  const [valveStates, setValveStates] = useState<ValveStates>({
    inlet: [false, false, false],
    outlet: [false, false, false],
    empty: [false, false, false],
  })
  const [valveLoading, setValveLoading] = useState<Record<string, boolean>>({})

  // LED State
  const [ledStates, setLedStates] = useState({
    start: false,
    stop: false,
    status: false,
  })
  const [ledLoading, setLedLoading] = useState<Record<string, boolean>>({})

  // Pressure State
  const [pressures, setPressures] = useState<number[]>([0, 0, 0])
  const [pressureStatus, setPressureStatus] = useState<string>('Idle')

  // Printer State
  const [printerStatus, setPrinterStatus] = useState<{
    available: boolean
    connected: boolean
    device_path: string | null
  }>({
    available: false,
    connected: false,
    device_path: null,
  })
  const [printerLoading, setPrinterLoading] = useState(false)

  // Button State
  const [buttonStates, setButtonStates] = useState({
    start: false,
    stop: false,
  })
  const [buttonMonitoring, setButtonMonitoring] = useState(false)

  // Refs for intervals
  const pressureIntervalRef = useRef<NodeJS.Timeout | null>(null)
  const valveStatusIntervalRef = useRef<NodeJS.Timeout | null>(null)
  const buttonMonitoringIntervalRef = useRef<NodeJS.Timeout | null>(null)

  useEffect(() => {
    loadDiagnostics()
    loadValveStatus()
    loadPrinterStatus()
    return () => {
      // Cleanup intervals
      if (pressureIntervalRef.current) clearInterval(pressureIntervalRef.current)
      if (valveStatusIntervalRef.current) clearInterval(valveStatusIntervalRef.current)
      if (buttonMonitoringIntervalRef.current) clearInterval(buttonMonitoringIntervalRef.current)
    }
  }, [])

  const loadDiagnostics = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await settingsApi.getDiagnostics()
      setDiagnostics(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load diagnostics')
    } finally {
      setLoading(false)
    }
  }

  // ==================== Valve Control Functions ====================

  const loadValveStatus = async () => {
    try {
      const response = await hardwareApi.getValveStatus()
      setValveStates(response.valves)
    } catch (err: any) {
      // Silently handle 503 (hardware unavailable) - this is expected in development
      const errorMsg = err?.message || ''
      if (
        errorMsg.includes('503') ||
        errorMsg.includes('Service Unavailable') ||
        errorMsg.includes('not available')
      ) {
        return
      }
      // Only log unexpected errors
      if (!errorMsg.includes('503')) {
        console.error('Failed to load valve status:', err)
      }
    }
  }

  const startValveStatusMonitoring = () => {
    if (valveStatusIntervalRef.current) return
    valveStatusIntervalRef.current = setInterval(() => {
      loadValveStatus()
    }, 1000) // Update every second
  }

  const stopValveStatusMonitoring = () => {
    if (valveStatusIntervalRef.current) {
      clearInterval(valveStatusIntervalRef.current)
      valveStatusIntervalRef.current = null
    }
  }

  const testValve = async (
    chamber: number,
    valveType: 'inlet' | 'outlet'
  ) => {
    const key = `${chamber}-${valveType}`
    try {
      setValveLoading((prev) => ({ ...prev, [key]: true }))
      setError(null)

      // Open the valve
      if (valveType === 'inlet') {
        await hardwareApi.controlInletValve(chamber, true)
      } else {
        await hardwareApi.controlOutletValve(chamber, true)
      }

      // Update local state to show valve is open
      setValveStates((prev) => ({
        ...prev,
        [valveType]: prev[valveType].map((v, i) => (i === chamber ? true : v)),
      }))

      // Wait 300ms
      await new Promise((resolve) => setTimeout(resolve, 300))

      // Close the valve
      if (valveType === 'inlet') {
        await hardwareApi.controlInletValve(chamber, false)
      } else {
        await hardwareApi.controlOutletValve(chamber, false)
      }

      // Update local state to show valve is closed
      setValveStates((prev) => ({
        ...prev,
        [valveType]: prev[valveType].map((v, i) => (i === chamber ? false : v)),
      }))

      // Reload valve status to ensure sync
      await loadValveStatus()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to test valve')
      // Try to close valve on error
      try {
        if (valveType === 'inlet') {
          await hardwareApi.controlInletValve(chamber, false)
        } else {
          await hardwareApi.controlOutletValve(chamber, false)
        }
      } catch (closeErr) {
        console.error('Failed to close valve after error:', closeErr)
      }
      // Reload valve status on error
      loadValveStatus()
    } finally {
      setValveLoading((prev) => ({ ...prev, [key]: false }))
    }
  }

  const closeAllValves = async () => {
    try {
      setError(null)
      await hardwareApi.closeAllValves()
      // Reload valve status
      await loadValveStatus()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to close all valves')
    }
  }

  // ==================== LED Control Functions ====================

  const controlLED = async (ledType: 'start' | 'stop' | 'status', state: boolean) => {
    try {
      setLedLoading((prev) => ({ ...prev, [ledType]: true }))
      setError(null)

      let pin: number
      if (ledType === 'start') {
        pin = GPIO_PINS.STATUS_LED_GREEN
      } else if (ledType === 'stop') {
        pin = GPIO_PINS.STATUS_LED_RED
      } else {
        pin = GPIO_PINS.STATUS_LED_YELLOW
      }

      await hardwareApi.setGPIOPin(pin, state)
      setLedStates((prev) => ({ ...prev, [ledType]: state }))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to control LED')
    } finally {
      setLedLoading((prev) => ({ ...prev, [ledType]: false }))
    }
  }

  // ==================== Pressure Functions ====================

  const loadPressures = async () => {
    try {
      setPressureStatus('Reading...')
      const readings = await Promise.all([
        hardwareApi.getChamberPressure(0),
        hardwareApi.getChamberPressure(1),
        hardwareApi.getChamberPressure(2),
      ])
      setPressures(readings.map((r) => r.pressure))
      setPressureStatus('Connected')
    } catch (err: any) {
      // Handle 503 (hardware unavailable) gracefully
      const errorMsg = err?.message || ''
      if (
        errorMsg.includes('503') ||
        errorMsg.includes('Service Unavailable') ||
        errorMsg.includes('not available')
      ) {
        setPressureStatus('Hardware Unavailable')
        return
      }
      setPressureStatus('Error')
      // Only log unexpected errors
      if (!errorMsg.includes('503')) {
        console.error('Failed to load pressures:', err)
      }
    }
  }

  const startPressureMonitoring = () => {
    if (pressureIntervalRef.current) return
    loadPressures() // Load immediately
    pressureIntervalRef.current = setInterval(() => {
      loadPressures()
    }, 500) // Update every 500ms
  }

  const stopPressureMonitoring = () => {
    if (pressureIntervalRef.current) {
      clearInterval(pressureIntervalRef.current)
      pressureIntervalRef.current = null
      setPressureStatus('Idle')
    }
  }

  // ==================== Printer Functions ====================

  const loadPrinterStatus = async () => {
    try {
      const response = await hardwareApi.getPrinterStatus()
      setPrinterStatus({
        available: response.available,
        connected: response.connected,
        device_path: response.device_path,
      })
    } catch (err) {
      console.error('Failed to load printer status:', err)
      setPrinterStatus({
        available: false,
        connected: false,
        device_path: null,
      })
    }
  }

  const testPrinter = async () => {
    try {
      setPrinterLoading(true)
      setError(null)
      await hardwareApi.printTestPage()
      // Reload printer status
      await loadPrinterStatus()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to print test page')
    } finally {
      setPrinterLoading(false)
    }
  }

  // ==================== Button Monitoring Functions ====================

  const startButtonMonitoring = async () => {
    try {
      setButtonMonitoring(true)
      setError(null)

      // Read initial states
      const startResponse = await hardwareApi.readGPIOPin(GPIO_PINS.START_BTN)
      const stopResponse = await hardwareApi.readGPIOPin(GPIO_PINS.STOP_BTN)

      setButtonStates({
        start: startResponse.value,
        stop: stopResponse.value,
      })

      // Start monitoring loop
      if (buttonMonitoringIntervalRef.current) {
        clearInterval(buttonMonitoringIntervalRef.current)
      }

      buttonMonitoringIntervalRef.current = setInterval(async () => {
        try {
          const startRes = await hardwareApi.readGPIOPin(GPIO_PINS.START_BTN)
          const stopRes = await hardwareApi.readGPIOPin(GPIO_PINS.STOP_BTN)

          setButtonStates({
            start: startRes.value,
            stop: stopRes.value,
          })
        } catch (err) {
          console.error('Error monitoring buttons:', err)
        }
      }, 200) // Check every 200ms
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start button monitoring')
      setButtonMonitoring(false)
    }
  }

  const stopButtonMonitoring = () => {
    if (buttonMonitoringIntervalRef.current) {
      clearInterval(buttonMonitoringIntervalRef.current)
      buttonMonitoringIntervalRef.current = null
    }
    setButtonMonitoring(false)
  }

  // Check hardware availability on mount, but don't auto-start monitoring
  useEffect(() => {
    // Try to load initial status once
    loadValveStatus().catch(() => {
      // Silently handle hardware unavailable
    })
    loadPressures().catch(() => {
      // Silently handle hardware unavailable
    })
    loadPrinterStatus()

    return () => {
      stopValveStatusMonitoring()
      stopPressureMonitoring()
      stopButtonMonitoring()
    }
  }, [])

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <h2
          style={{
            fontSize: '24px',
            fontWeight: 'bold',
            color: colors.text,
            fontFamily: 'Arial, sans-serif',
            margin: 0,
          }}
        >
          System Diagnostics
        </h2>
        <button
          onClick={loadDiagnostics}
          disabled={loading}
          style={{
            padding: '10px 20px',
            backgroundColor: colors.primary,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: loading ? 'not-allowed' : 'pointer',
            fontSize: '14px',
            fontWeight: 'bold',
            opacity: loading ? 0.6 : 1,
          }}
        >
          {loading ? 'Refreshing...' : '🔄 Refresh'}
        </button>
      </div>

      {error && (
        <div
          style={{
            backgroundColor: '#F2DEDE',
            color: colors.error,
            padding: '12px',
            borderRadius: '6px',
            marginBottom: '20px',
            border: `1px solid ${colors.error}`,
          }}
        >
          {error}
        </div>
      )}

      {/* 1. Valve Testing */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <h3
          style={{
            fontSize: '18px',
            fontWeight: 'bold',
            marginBottom: '15px',
            color: colors.text,
          }}
        >
          1. Valve
        </h3>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={startValveStatusMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.primary,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              Start Monitoring
            </button>
            <button
              onClick={stopValveStatusMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              Stop Monitoring
            </button>
          </div>
          <button
            onClick={closeAllValves}
            style={{
              padding: '8px 16px',
              backgroundColor: colors.error,
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: 'bold',
            }}
          >
            Close All Valves
          </button>
        </div>

        {[0, 1, 2].map((chamber) => (
          <div
            key={chamber}
            style={{
              marginBottom: '20px',
              padding: '15px',
              backgroundColor: colors.grey,
              borderRadius: '6px',
            }}
          >
            <h4 style={{ marginBottom: '10px', color: colors.text, fontSize: '16px' }}>
              Chamber {chamber + 1}
            </h4>

            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '15px' }}>
              {(['inlet', 'outlet'] as const).map((valveType) => {
                const state = valveStates[valveType][chamber]
                const key = `${chamber}-${valveType}`
                const isLoading = valveLoading[key]

                return (
                  <div key={valveType} style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <span
                        style={{
                          width: '12px',
                          height: '12px',
                          borderRadius: '50%',
                          backgroundColor: state ? colors.success : '#ccc',
                          border: `2px solid ${state ? colors.successDark : '#999'}`,
                        }}
                      />
                      <label style={{ color: colors.text, fontSize: '14px', fontWeight: 'bold' }}>
                        {valveType.charAt(0).toUpperCase() + valveType.slice(1)} Valve
                      </label>
                    </div>
                    <button
                      onClick={() => testValve(chamber, valveType)}
                      disabled={isLoading}
                      style={{
                        width: '100%',
                        padding: '10px',
                        backgroundColor: isLoading ? colors.grey : colors.primary,
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: isLoading ? 'not-allowed' : 'pointer',
                        fontSize: '14px',
                        fontWeight: 'bold',
                        opacity: isLoading ? 0.6 : 1,
                      }}
                    >
                      {isLoading ? 'Testing...' : 'Test (300ms)'}
                    </button>
                  </div>
                )
              })}
            </div>
          </div>
        ))}
      </div>

      {/* 2. LED */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <h3
          style={{
            fontSize: '18px',
            fontWeight: 'bold',
            marginBottom: '15px',
            color: colors.text,
          }}
        >
          2. LED
        </h3>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '15px' }}>
          {(['start', 'stop'] as const).map((ledType) => {
            const state = ledStates[ledType]
            const isLoading = ledLoading[ledType]
            const ledColors = {
              start: colors.success,
              stop: colors.error,
              status: '#FFC107',
            }

            return (
              <div
                key={ledType}
                style={{
                  padding: '15px',
                  backgroundColor: colors.grey,
                  borderRadius: '6px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '10px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span
                    style={{
                      width: '16px',
                      height: '16px',
                      borderRadius: '50%',
                      backgroundColor: state ? ledColors[ledType] : '#ccc',
                      border: `2px solid ${state ? ledColors[ledType] : '#999'}`,
                    }}
                  />
                  <label style={{ color: colors.text, fontSize: '14px', fontWeight: 'bold' }}>
                    {ledType.charAt(0).toUpperCase() + ledType.slice(1)} LED
                  </label>
                </div>
                <button
                  onClick={() => controlLED(ledType, !state)}
                  disabled={isLoading}
                  style={{
                    padding: '10px',
                    backgroundColor: state ? ledColors[ledType] : colors.grey,
                    color: state ? 'white' : colors.text,
                    border: `1px solid ${colors.border}`,
                    borderRadius: '4px',
                    cursor: isLoading ? 'not-allowed' : 'pointer',
                    fontSize: '14px',
                    fontWeight: 'bold',
                    opacity: isLoading ? 0.6 : 1,
                  }}
                >
                  {isLoading ? '...' : state ? 'Turn Off' : 'Turn On'}
                </button>
              </div>
            )
          })}
        </div>
      </div>

      {/* 3. Pressure Sensor */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <h3
          style={{
            fontSize: '18px',
            fontWeight: 'bold',
            marginBottom: '15px',
            color: colors.text,
          }}
        >
          3. Pressure Sensor
        </h3>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={startPressureMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.primary,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              Start Monitoring
            </button>
            <button
              onClick={stopPressureMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              Stop Monitoring
            </button>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                width: '10px',
                height: '10px',
                borderRadius: '50%',
                backgroundColor:
                  pressureStatus === 'Connected'
                    ? colors.success
                    : pressureStatus === 'Error'
                      ? colors.error
                      : '#ccc',
              }}
            />
            <span style={{ color: colors.textSecondary, fontSize: '14px' }}>{pressureStatus}</span>
          </div>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '15px' }}>
          {pressures.map((pressure, index) => (
            <div
              key={index}
              style={{
                padding: '20px',
                backgroundColor: colors.grey,
                borderRadius: '6px',
                textAlign: 'center',
              }}
            >
              <label style={{ color: colors.textSecondary, fontSize: '14px', display: 'block', marginBottom: '8px' }}>
                Chamber {index + 1}
              </label>
              <div
                style={{
                  fontSize: '32px',
                  fontWeight: 'bold',
                  color: colors.text,
                  fontFamily: 'monospace',
                }}
              >
                {pressure.toFixed(1)}
              </div>
              <span style={{ color: colors.textSecondary, fontSize: '12px' }}>mbar</span>
            </div>
          ))}
        </div>
      </div>

      {/* 4. Printer */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <h3
          style={{
            fontSize: '18px',
            fontWeight: 'bold',
            marginBottom: '15px',
            color: colors.text,
          }}
        >
          4. Printer
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span
              style={{
                width: '12px',
                height: '12px',
                borderRadius: '50%',
                backgroundColor: printerStatus.connected ? colors.success : colors.error,
                border: `2px solid ${printerStatus.connected ? colors.successDark : colors.errorDark}`,
              }}
            />
            <span style={{ color: colors.text, fontSize: '14px', fontWeight: 'bold' }}>
              Status: {printerStatus.connected ? 'Connected' : 'Disconnected'}
            </span>
            {printerStatus.device_path && (
              <span style={{ color: colors.textSecondary, fontSize: '12px', marginLeft: '10px' }}>
                ({printerStatus.device_path})
              </span>
            )}
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={loadPrinterStatus}
              disabled={printerLoading}
              style={{
                padding: '10px 20px',
                backgroundColor: colors.primary,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: printerLoading ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                opacity: printerLoading ? 0.6 : 1,
              }}
            >
              Check Status
            </button>
            <button
              onClick={testPrinter}
              disabled={printerLoading || !printerStatus.available}
              style={{
                padding: '10px 20px',
                backgroundColor: printerStatus.available ? colors.success : colors.grey,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: printerLoading || !printerStatus.available ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                opacity: printerLoading || !printerStatus.available ? 0.6 : 1,
              }}
            >
              {printerLoading ? 'Printing...' : 'Test Print'}
            </button>
          </div>

        </div>
      </div>

      {/* 5. Buttons */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <h3
          style={{
            fontSize: '18px',
            fontWeight: 'bold',
            marginBottom: '15px',
            color: colors.text,
          }}
        >
          5. Buttons
        </h3>

        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '15px' }}>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={startButtonMonitoring}
              disabled={buttonMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.primary,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: buttonMonitoring ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                opacity: buttonMonitoring ? 0.6 : 1,
              }}
            >
              Start Monitoring
            </button>
            <button
              onClick={stopButtonMonitoring}
              disabled={!buttonMonitoring}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: !buttonMonitoring ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                opacity: !buttonMonitoring ? 0.6 : 1,
              }}
            >
              Stop Monitoring
            </button>
          </div>
          {buttonMonitoring && (
            <span
              style={{
                padding: '6px 12px',
                backgroundColor: colors.success,
                color: 'white',
                borderRadius: '4px',
                fontSize: '12px',
                fontWeight: 'bold',
              }}
            >
              Monitoring Active
            </span>
          )}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '15px' }}>
          {(['start', 'stop'] as const).map((buttonType) => {
            const state = buttonStates[buttonType]
            const buttonColors = {
              start: colors.success,
              stop: colors.error,
            }

            return (
              <div
                key={buttonType}
                style={{
                  padding: '20px',
                  backgroundColor: colors.grey,
                  borderRadius: '6px',
                  textAlign: 'center',
                }}
              >
                <label style={{ color: colors.text, fontSize: '14px', fontWeight: 'bold', display: 'block', marginBottom: '10px' }}>
                  {buttonType.charAt(0).toUpperCase() + buttonType.slice(1)} Button
                </label>
                <div
                  style={{
                    width: '80px',
                    height: '80px',
                    borderRadius: '50%',
                    backgroundColor: state ? buttonColors[buttonType] : '#ccc',
                    border: `4px solid ${state ? buttonColors[buttonType] : '#999'}`,
                    margin: '0 auto',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: '24px',
                    fontWeight: 'bold',
                    color: 'white',
                  }}
                >
                  {state ? '●' : '○'}
                </div>
                <div style={{ marginTop: '10px', color: colors.textSecondary, fontSize: '12px' }}>
                  {state ? 'Pressed' : 'Released'}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
