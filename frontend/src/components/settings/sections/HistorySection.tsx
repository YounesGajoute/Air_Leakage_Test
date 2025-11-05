import { useState, useEffect } from 'react'
import { historyApi, type TestRecord, type HistoryFilters } from '../../../services/historyApi'
import { colors } from '../../../lib/colors'
import { usbService, type USBDevice, type ExportFilters } from '../../../services/usbService'

export default function HistorySection() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [tests, setTests] = useState<TestRecord[]>([])
  const [total, setTotal] = useState(0)
  const [selectedTest, setSelectedTest] = useState<TestRecord | null>(null)
  const [filters, setFilters] = useState<HistoryFilters>({
    limit: 50,
    offset: 0,
  })
  const [dateFilter, setDateFilter] = useState('all')
  const [referenceFilter, setReferenceFilter] = useState('')
  const [operatorFilter, setOperatorFilter] = useState('')
  const [resultFilter, setResultFilter] = useState<string>('')
  const [usbConnected, setUsbConnected] = useState(false)
  const [usbDevices, setUsbDevices] = useState<USBDevice[]>([])
  const [selectedUSBPath, setSelectedUSBPath] = useState<string | null>(null)
  const [exportingUSB, setExportingUSB] = useState(false)
  const [exportSuccess, setExportSuccess] = useState<string | null>(null)

  useEffect(() => {
    loadHistory()
    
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
    
    // Initial USB check
    usbService.checkStatus().catch(console.error)
    
    return () => {
      unsubscribe()
      usbService.stopMonitoring()
    }
  }, [filters])

  const loadHistory = async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await historyApi.getTestHistory(filters)
      setTests(response.tests)
      setTotal(response.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load test history')
    } finally {
      setLoading(false)
    }
  }

  const handleDateFilterChange = (value: string) => {
    setDateFilter(value)
    const now = new Date()
    let startDate: string | undefined

    switch (value) {
      case 'today':
        startDate = new Date(now.setHours(0, 0, 0, 0)).toISOString()
        break
      case 'week':
        startDate = new Date(now.setDate(now.getDate() - 7)).toISOString()
        break
      case 'month':
        startDate = new Date(now.setMonth(now.getMonth() - 1)).toISOString()
        break
      default:
        startDate = undefined
    }

    setFilters({ ...filters, start_date: startDate, offset: 0 })
  }

  const handleApplyFilters = () => {
    setFilters({
      ...filters,
      reference_id: referenceFilter || undefined,
      operator_id: operatorFilter || undefined,
      result: resultFilter || undefined,
      offset: 0,
    })
  }

  const handleClearFilters = () => {
    setReferenceFilter('')
    setOperatorFilter('')
    setResultFilter('')
    setDateFilter('all')
    setFilters({
      limit: 50,
      offset: 0,
    })
  }


  const handleExportToUSB = async () => {
    if (!usbConnected || !selectedUSBPath) {
      setError('No USB device available. Please insert a USB drive.')
      return
    }

    try {
      setExportingUSB(true)
      setError(null)
      setExportSuccess(null)

      const exportFilters: ExportFilters = {
        start_date: filters.start_date,
        end_date: filters.end_date,
        reference_id: filters.reference_id,
        operator_id: filters.operator_id,
        result: filters.result,
      }

      const response = await usbService.exportTestHistory(exportFilters, selectedUSBPath)
      
      setExportSuccess(`Data exported successfully to ${response.file_path || 'USB device'}`)
      setTimeout(() => setExportSuccess(null), 5000)
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to export to USB'
      setError(errorMessage)
    } finally {
      setExportingUSB(false)
    }
  }

  const handleViewDetails = async (testId: number) => {
    try {
      const test = await historyApi.getTestDetails(testId.toString())
      setSelectedTest(test)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load test details')
    }
  }

  return (
    <div>
      <style>{`
        .history-section-table::-webkit-scrollbar {
          width: 20px;
          height: 20px;
        }
        .history-section-table::-webkit-scrollbar-track {
          background: ${colors.grey};
          border-radius: 10px;
        }
        .history-section-table::-webkit-scrollbar-thumb {
          background: ${colors.border};
          border-radius: 10px;
          border: 3px solid ${colors.grey};
        }
        .history-section-table::-webkit-scrollbar-thumb:hover {
          background: ${colors.textSecondary};
        }
        .history-section-table {
          scrollbar-width: thick;
          scrollbar-color: ${colors.border} ${colors.grey};
        }
        .history-section-modal::-webkit-scrollbar {
          width: 20px;
        }
        .history-section-modal::-webkit-scrollbar-track {
          background: ${colors.grey};
          border-radius: 10px;
        }
        .history-section-modal::-webkit-scrollbar-thumb {
          background: ${colors.border};
          border-radius: 10px;
          border: 3px solid ${colors.grey};
        }
        .history-section-modal::-webkit-scrollbar-thumb:hover {
          background: ${colors.textSecondary};
        }
        .history-section-modal {
          scrollbar-width: thick;
          scrollbar-color: ${colors.border} ${colors.grey};
        }
      `}</style>
      <h2
        style={{
          fontSize: '24px',
          fontWeight: 'bold',
          marginBottom: '20px',
          color: colors.text,
          fontFamily: 'Arial, sans-serif',
        }}
      >
        Test History
      </h2>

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

      {exportSuccess && (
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
          {exportSuccess}
        </div>
      )}

      {/* Filters */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <div style={{ display: 'flex', gap: '15px', alignItems: 'center', flexWrap: 'wrap', marginBottom: '15px' }}>
          <label style={{ color: colors.text, fontWeight: 'bold', minWidth: '100px' }}>Date Filter:</label>
          <select
            value={dateFilter}
            onChange={(e) => handleDateFilterChange(e.target.value)}
            style={{
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '14px',
              minWidth: '150px',
            }}
          >
            <option value="all">All Time</option>
            <option value="today">Today</option>
            <option value="week">Last 7 Days</option>
            <option value="month">Last 30 Days</option>
          </select>

          <label style={{ color: colors.text, fontWeight: 'bold', minWidth: '100px' }}>Reference:</label>
          <input
            type="text"
            value={referenceFilter}
            onChange={(e) => setReferenceFilter(e.target.value)}
            placeholder="Filter by reference ID"
            style={{
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '14px',
              minWidth: '150px',
            }}
          />

          <label style={{ color: colors.text, fontWeight: 'bold', minWidth: '100px' }}>Operator:</label>
          <input
            type="text"
            value={operatorFilter}
            onChange={(e) => setOperatorFilter(e.target.value)}
            placeholder="Filter by operator ID"
            style={{
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '14px',
              minWidth: '150px',
            }}
          />

          <label style={{ color: colors.text, fontWeight: 'bold', minWidth: '100px' }}>Result:</label>
          <select
            value={resultFilter}
            onChange={(e) => setResultFilter(e.target.value)}
            style={{
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '14px',
              minWidth: '150px',
            }}
          >
            <option value="">All Results</option>
            <option value="pass">Pass</option>
            <option value="fail">Fail</option>
          </select>
        </div>

        <div style={{ display: 'flex', gap: '10px', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button
              onClick={handleApplyFilters}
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
              Apply Filters
            </button>
            <button
              onClick={handleClearFilters}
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
              Clear Filters
            </button>
          </div>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', flexWrap: 'wrap' }}>
            {/* USB Status */}
            {usbConnected && usbDevices.length > 0 && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginRight: '10px' }}>
                <span style={{ color: colors.success, fontSize: '14px' }}>✓ USB Connected</span>
                {usbDevices.length > 1 && (
                  <select
                    value={selectedUSBPath || ''}
                    onChange={(e) => setSelectedUSBPath(e.target.value)}
                    style={{
                      padding: '6px 10px',
                      border: `1px solid ${colors.border}`,
                      borderRadius: '4px',
                      fontSize: '12px',
                    }}
                  >
                    {usbDevices.map((device) => (
                      <option key={device.path} value={device.path}>
                        {device.label} ({device.path})
                      </option>
                    ))}
                  </select>
                )}
              </div>
            )}
            
            <button
              onClick={handleExportToUSB}
              disabled={!usbConnected || !selectedUSBPath || exportingUSB || loading || tests.length === 0}
              style={{
                padding: '8px 16px',
                backgroundColor: usbConnected && selectedUSBPath ? colors.success : colors.grey,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: !usbConnected || !selectedUSBPath || exportingUSB || loading || tests.length === 0 ? 'not-allowed' : 'pointer',
                fontSize: '14px',
                opacity: !usbConnected || !selectedUSBPath || exportingUSB || loading || tests.length === 0 ? 0.6 : 1,
              }}
            >
              {exportingUSB ? '⏳ Exporting...' : '💾 Export to USB'}
            </button>
          </div>
        </div>
      </div>

      {/* Test Records Table */}
      {loading && tests.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px' }}>
          <p style={{ color: colors.textSecondary }}>Loading test history...</p>
        </div>
      ) : tests.length === 0 ? (
        <div
          style={{
            backgroundColor: colors.white,
            borderRadius: '8px',
            padding: '40px',
            textAlign: 'center',
            border: `1px solid ${colors.border}`,
          }}
        >
          <p style={{ color: colors.textSecondary }}>No test records found</p>
        </div>
      ) : (
        <div
          className="history-section-table"
          style={{
            backgroundColor: colors.white,
            borderRadius: '8px',
            padding: '20px',
            border: `1px solid ${colors.border}`,
            overflowX: 'auto',
          }}
        >
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: '800px' }}>
            <thead>
              <tr style={{ borderBottom: `2px solid ${colors.border}` }}>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Date & Time
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Operator
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Reference
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Barcode
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Duration
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Result
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Chambers
                </th>
                <th style={{ padding: '12px', textAlign: 'right', color: colors.text, fontWeight: 'bold' }}>
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {tests.map((test) => (
                <tr key={test.id} style={{ borderBottom: `1px solid ${colors.border}` }}>
                  <td style={{ padding: '12px', color: colors.text, fontSize: '14px' }}>
                    {new Date(test.timestamp).toLocaleString()}
                  </td>
                  <td style={{ padding: '12px', color: colors.text }}>{test.operator_name}</td>
                  <td style={{ padding: '12px', color: colors.text }}>{test.reference}</td>
                  <td style={{ padding: '12px', color: colors.text, fontSize: '12px' }}>{test.barcode || 'N/A'}</td>
                  <td style={{ padding: '12px', color: colors.text }}>{test.test_duration}s</td>
                  <td style={{ padding: '12px' }}>
                    <span
                      style={{
                        padding: '4px 8px',
                        borderRadius: '4px',
                        fontSize: '12px',
                        fontWeight: 'bold',
                        backgroundColor: test.overall_result ? '#DFF0D8' : '#F2DEDE',
                        color: test.overall_result ? colors.success : colors.error,
                      }}
                    >
                      {test.overall_result ? 'PASS' : 'FAIL'}
                    </span>
                  </td>
                  <td style={{ padding: '12px', color: colors.text }}>
                    {test.chambers.filter((c) => c.enabled).length} active
                  </td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>
                    <button
                      onClick={() => handleViewDetails(test.id)}
                      style={{
                        padding: '6px 12px',
                        backgroundColor: colors.primary,
                        color: 'white',
                        border: 'none',
                        borderRadius: '4px',
                        cursor: 'pointer',
                        fontSize: '12px',
                      }}
                    >
                      View Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {/* Pagination */}
          {total > (filters.limit || 50) && (
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '20px' }}>
              <p style={{ color: colors.textSecondary, fontSize: '14px' }}>
                Showing {(filters.offset || 0) + 1} to {Math.min((filters.offset || 0) + (filters.limit || 50), total)} of {total}
              </p>
              <div style={{ display: 'flex', gap: '10px' }}>
                <button
                  onClick={() => setFilters({ ...filters, offset: Math.max(0, (filters.offset || 0) - (filters.limit || 50)) })}
                  disabled={(filters.offset || 0) === 0}
                  style={{
                    padding: '8px 16px',
                    backgroundColor: colors.grey,
                    color: colors.text,
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    cursor: (filters.offset || 0) === 0 ? 'not-allowed' : 'pointer',
                    opacity: (filters.offset || 0) === 0 ? 0.6 : 1,
                  }}
                >
                  Previous
                </button>
                <button
                  onClick={() => setFilters({ ...filters, offset: (filters.offset || 0) + (filters.limit || 50) })}
                  disabled={(filters.offset || 0) + (filters.limit || 50) >= total}
                  style={{
                    padding: '8px 16px',
                    backgroundColor: colors.primary,
                    color: 'white',
                    border: 'none',
                    borderRadius: '6px',
                    cursor: (filters.offset || 0) + (filters.limit || 50) >= total ? 'not-allowed' : 'pointer',
                    opacity: (filters.offset || 0) + (filters.limit || 50) >= total ? 0.6 : 1,
                  }}
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Test Details Modal */}
      {selectedTest && (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            backgroundColor: 'rgba(0, 0, 0, 0.5)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
          }}
          onClick={() => setSelectedTest(null)}
        >
          <div
            style={{
              backgroundColor: colors.white,
              borderRadius: '10px',
              padding: '30px',
              maxWidth: '900px',
              maxHeight: '90vh',
              overflowY: 'auto',
              width: '90%',
              border: `2px solid ${colors.border}`,
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '25px' }}>
              <h3 style={{ fontSize: '24px', fontWeight: 'bold', color: colors.text }}>Test Details</h3>
              <button
                onClick={() => setSelectedTest(null)}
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
                Close
              </button>
            </div>

            {/* Test Information */}
            <div
              style={{
                backgroundColor: colors.grey,
                borderRadius: '8px',
                padding: '20px',
                marginBottom: '20px',
              }}
            >
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '15px' }}>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Date & Time</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>
                    {new Date(selectedTest.timestamp).toLocaleString()}
                  </p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Test ID</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>#{selectedTest.id}</p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Operator</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>
                    {selectedTest.operator_name || selectedTest.operator_id || 'N/A'}
                  </p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Reference</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>{selectedTest.reference || 'N/A'}</p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Barcode</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>{selectedTest.barcode || 'N/A'}</p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Test Mode</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0, textTransform: 'capitalize' }}>
                    {selectedTest.test_mode || 'N/A'}
                  </p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Duration</strong>
                  <p style={{ color: colors.text, fontSize: '16px', margin: 0 }}>{selectedTest.test_duration}s</p>
                </div>
                <div>
                  <strong style={{ color: colors.textSecondary, fontSize: '12px', display: 'block', marginBottom: '5px' }}>Overall Result</strong>
                  <span
                    style={{
                      padding: '6px 12px',
                      borderRadius: '6px',
                      fontSize: '14px',
                      fontWeight: 'bold',
                      display: 'inline-block',
                      backgroundColor: selectedTest.overall_result ? '#DFF0D8' : '#F2DEDE',
                      color: selectedTest.overall_result ? colors.success : colors.error,
                    }}
                  >
                    {selectedTest.overall_result ? 'PASS' : 'FAIL'}
                  </span>
                </div>
              </div>
            </div>

            {/* Chamber Results */}
            <div>
              <h4
                style={{
                  fontSize: '18px',
                  fontWeight: 'bold',
                  marginBottom: '15px',
                  color: colors.text,
                }}
              >
                Chamber Results
              </h4>
              <div
                style={{
                  backgroundColor: colors.white,
                  border: `2px solid ${colors.border}`,
                  borderRadius: '8px',
                  overflow: 'hidden',
                }}
              >
                <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                  <thead>
                    <tr style={{ backgroundColor: colors.grey }}>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Chamber
                      </th>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Enabled
                      </th>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Target Pressure
                      </th>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Threshold
                      </th>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Final Pressure
                      </th>
                      <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold', borderBottom: `2px solid ${colors.border}` }}>
                        Result
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {selectedTest.chambers.map((chamber, idx) => (
                      <tr key={idx} style={{ borderBottom: idx < selectedTest.chambers.length - 1 ? `1px solid ${colors.border}` : 'none' }}>
                        <td style={{ padding: '12px', color: colors.text, fontWeight: 'bold' }}>
                          Chamber {chamber.chamber + 1}
                        </td>
                        <td style={{ padding: '12px', color: colors.text }}>
                          {chamber.enabled ? (
                            <span
                              style={{
                                padding: '4px 8px',
                                borderRadius: '4px',
                                fontSize: '12px',
                                backgroundColor: colors.success,
                                color: 'white',
                              }}
                            >
                              Yes
                            </span>
                          ) : (
                            <span
                              style={{
                                padding: '4px 8px',
                                borderRadius: '4px',
                                fontSize: '12px',
                                backgroundColor: colors.grey,
                                color: colors.textSecondary,
                              }}
                            >
                              No
                            </span>
                          )}
                        </td>
                        <td style={{ padding: '12px', color: colors.text }}>
                          {chamber.pressure_target ? `${chamber.pressure_target} mbar` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px', color: colors.text }}>
                          {chamber.pressure_threshold ? `${chamber.pressure_threshold} mbar` : 'N/A'}
                        </td>
                        <td style={{ padding: '12px', color: colors.text }}>
                          {chamber.final_pressure !== undefined && chamber.final_pressure !== null
                            ? `${Number(chamber.final_pressure).toFixed(2)} mbar`
                            : 'N/A'}
                        </td>
                        <td style={{ padding: '12px' }}>
                          {chamber.enabled ? (
                            <span
                              style={{
                                padding: '6px 12px',
                                borderRadius: '6px',
                                fontSize: '12px',
                                fontWeight: 'bold',
                                backgroundColor: chamber.result ? '#DFF0D8' : '#F2DEDE',
                                color: chamber.result ? colors.success : colors.error,
                              }}
                            >
                              {chamber.result ? 'PASS' : 'FAIL'}
                            </span>
                          ) : (
                            <span style={{ color: colors.textSecondary }}>N/A</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
