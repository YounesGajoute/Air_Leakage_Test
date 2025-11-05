import { useState, useEffect } from 'react'
import { usbService, type USBDevice, type ExportFilters } from '../../../services/usbService'
import { colors } from '../../../lib/colors'

export default function ExportSection() {
  const [loading, setLoading] = useState(false)
  const [checkingUSB, setCheckingUSB] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [usbConnected, setUsbConnected] = useState(false)
  const [usbDevices, setUsbDevices] = useState<USBDevice[]>([])
  const [selectedUSBPath, setSelectedUSBPath] = useState<string | null>(null)
  const [dateRange, setDateRange] = useState({
    start: '',
    end: '',
  })

  useEffect(() => {
    // Initialize USB service and start monitoring
    usbService.initialize()
    usbService.startMonitoring(5000) // Check every 5 seconds
    
    // Subscribe to USB status changes
    const unsubscribe = usbService.onStatusChange((status) => {
      setUsbConnected(status.usb_connected)
      setUsbDevices(status.devices || [])
      
      // Auto-select first writable device
      if (status.devices && status.devices.length > 0) {
        const writableDevice = status.devices.find(d => d.writable && d.available)
        if (writableDevice) {
          setSelectedUSBPath(writableDevice.path)
        } else if (status.devices.length > 0) {
          setSelectedUSBPath(status.devices[0].path)
        }
      } else {
        setSelectedUSBPath(null)
      }
    })
    
    // Initial check
    checkUSBStatus()
    
    return () => {
      unsubscribe()
      usbService.stopMonitoring()
    }
  }, [])

  const checkUSBStatus = async () => {
    try {
      setCheckingUSB(true)
      const response = await usbService.checkStatus()
      setUsbConnected(response.usb_connected)
      setUsbDevices(response.devices || [])
      
      // Auto-select first writable device
      if (response.devices && response.devices.length > 0) {
        const writableDevice = response.devices.find(d => d.writable && d.available)
        if (writableDevice) {
          setSelectedUSBPath(writableDevice.path)
        } else if (response.devices.length > 0) {
          setSelectedUSBPath(response.devices[0].path)
        }
      } else {
        setSelectedUSBPath(null)
      }
    } catch (err) {
      console.error('Error checking USB status:', err)
      setUsbConnected(false)
      setUsbDevices([])
    } finally {
      setCheckingUSB(false)
    }
  }

  const handleExport = async () => {
    if (!usbConnected || !selectedUSBPath) {
      setError('No USB device detected. Please insert a USB drive and wait for it to be detected.')
      return
    }

    try {
      setLoading(true)
      setError(null)
      setSuccess(null)

      const filters: ExportFilters = {}
      
      if (dateRange.start) {
        filters.start_date = new Date(dateRange.start).toISOString()
      }
      if (dateRange.end) {
        filters.end_date = new Date(dateRange.end).toISOString()
      }

      const response = await usbService.exportTestHistory(filters, selectedUSBPath)
      
      if (response.success) {
        setSuccess(response.message || `Data exported successfully to ${selectedUSBPath}`)
        // Refresh USB status after export
        setTimeout(() => checkUSBStatus(), 1000)
      } else {
        setError(response.message || 'Failed to export data to USB device')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to export data to USB device')
    } finally {
      setLoading(false)
    }
  }

  const handleExportAll = async () => {
    if (!usbConnected || !selectedUSBPath) {
      setError('No USB device detected. Please insert a USB drive and wait for it to be detected.')
      return
    }

    try {
      setLoading(true)
      setError(null)
      setSuccess(null)

      const response = await usbService.exportAllData(selectedUSBPath)
      
      if (response.success) {
        setSuccess(response.message || `All data exported successfully to ${selectedUSBPath}`)
        // Refresh USB status after export
        setTimeout(() => checkUSBStatus(), 1000)
      } else {
        setError(response.message || 'Failed to export all data to USB device')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to export all data to USB device')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h2
        style={{
          fontSize: '24px',
          fontWeight: 'bold',
          marginBottom: '20px',
          color: colors.text,
          fontFamily: 'Arial, sans-serif',
        }}
      >
        Data Export to USB
      </h2>

      {/* Feedback Messages */}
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

      {success && (
        <div
          style={{
            backgroundColor: '#DFF0D8',
            color: colors.success,
            padding: '12px',
            borderRadius: '6px',
            marginBottom: '20px',
            border: `1px solid ${colors.success}`,
          }}
        >
          {success}
        </div>
      )}

      {/* USB Status Card */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '15px' }}>
          <h3
            style={{
              fontSize: '18px',
              fontWeight: 'bold',
              color: colors.text,
            }}
          >
            USB Device Status
          </h3>
          <button
            onClick={checkUSBStatus}
            disabled={checkingUSB}
            style={{
              padding: '6px 12px',
              backgroundColor: colors.primary,
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: checkingUSB ? 'not-allowed' : 'pointer',
              fontSize: '12px',
              fontWeight: 'bold',
              opacity: checkingUSB ? 0.6 : 1,
            }}
          >
            {checkingUSB ? 'Checking...' : 'Refresh'}
          </button>
        </div>

        {checkingUSB ? (
          <p style={{ color: colors.textSecondary }}>Checking for USB devices...</p>
        ) : usbConnected ? (
          <div>
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                marginBottom: '15px',
                padding: '10px',
                backgroundColor: '#DFF0D8',
                borderRadius: '6px',
                border: `1px solid ${colors.success}`,
              }}
            >
              <div
                style={{
                  width: '12px',
                  height: '12px',
                  borderRadius: '50%',
                  backgroundColor: colors.success || '#28a745',
                }}
              />
              <span style={{ color: colors.text, fontWeight: 'bold' }}>
                USB device detected
              </span>
            </div>

            {usbDevices.length > 0 && (
              <div>
                <label style={{ display: 'block', marginBottom: '8px', color: colors.text, fontWeight: 'bold' }}>
                  Select USB Device:
                </label>
                <select
                  value={selectedUSBPath || ''}
                  onChange={(e) => setSelectedUSBPath(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '14px',
                  }}
                >
                  {usbDevices.map((device) => (
                    <option key={device.path} value={device.path}>
                      {device.label || device.path}
                      {device.filesystem && ` (${device.filesystem})`}
                      {!device.writable && ' [Read-only]'}
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
        ) : (
          <div
            style={{
              padding: '15px',
              backgroundColor: '#FFF3CD',
              borderRadius: '6px',
              border: `1px solid ${colors.warning || '#FFC107'}`,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '10px' }}>
              <div
                style={{
                  width: '12px',
                  height: '12px',
                  borderRadius: '50%',
                  backgroundColor: colors.warning || '#FFC107',
                }}
              />
              <span style={{ color: colors.text, fontWeight: 'bold' }}>
                No USB device detected
              </span>
            </div>
            <p style={{ color: colors.textSecondary, fontSize: '14px', margin: 0 }}>
              Please insert a USB drive and click Refresh to check again.
            </p>
          </div>
        )}
      </div>

      {/* Export Options */}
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
          Export Options
        </h3>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
              Date Range (Optional)
            </label>
            <p style={{ color: colors.textSecondary, fontSize: '12px', marginBottom: '10px' }}>
              Leave empty to export all data
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
              <div>
                <label style={{ display: 'block', marginBottom: '5px', color: colors.textSecondary, fontSize: '12px' }}>
                  Start Date
                </label>
                <input
                  type="date"
                  value={dateRange.start}
                  onChange={(e) => setDateRange({ ...dateRange, start: e.target.value })}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '14px',
                  }}
                />
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '5px', color: colors.textSecondary, fontSize: '12px' }}>
                  End Date
                </label>
                <input
                  type="date"
                  value={dateRange.end}
                  onChange={(e) => setDateRange({ ...dateRange, end: e.target.value })}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '14px',
                  }}
                />
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', marginTop: '10px' }}>
            <button
              onClick={handleExport}
              disabled={loading || !usbConnected || !selectedUSBPath}
              style={{
                padding: '10px 20px',
                backgroundColor: usbConnected && selectedUSBPath && !loading ? colors.primary : colors.grey,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: usbConnected && selectedUSBPath && !loading ? 'pointer' : 'not-allowed',
                fontSize: '14px',
                fontWeight: 'bold',
                opacity: usbConnected && selectedUSBPath && !loading ? 1 : 0.6,
              }}
            >
              {loading ? 'Exporting...' : 'Export to USB'}
            </button>
            <button
              onClick={handleExportAll}
              disabled={loading || !usbConnected || !selectedUSBPath}
              style={{
                padding: '10px 20px',
                backgroundColor: usbConnected && selectedUSBPath && !loading ? colors.grey : colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: usbConnected && selectedUSBPath && !loading ? 'pointer' : 'not-allowed',
                fontSize: '14px',
                fontWeight: 'bold',
                opacity: usbConnected && selectedUSBPath && !loading ? 1 : 0.6,
              }}
            >
              Export All Data
            </button>
          </div>
        </div>
      </div>

      {/* Export Information */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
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
          Export Information
        </h3>
        <div style={{ color: colors.textSecondary, fontSize: '14px', lineHeight: '1.6' }}>
          <p style={{ marginBottom: '10px' }}>
            <strong>USB Export Only:</strong> Data is exported directly to USB devices only. 
            Files are saved in CSV format and can be opened in Excel or other spreadsheet applications.
          </p>
          <p style={{ marginBottom: '10px' }}>
            <strong>Format:</strong> CSV (Comma Separated Values) - Compatible with Excel, Google Sheets, and other spreadsheet applications.
          </p>
          <p>
            <strong>Date Range:</strong> Leave date range empty to export all available data. 
            Specify dates to export data within a specific time period.
          </p>
        </div>
      </div>
    </div>
  )
}
