import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { referenceApi } from '../../services/referenceApi'
import { colors } from '../../lib/colors'
import { NumericKeypad } from '../ui/NumericKeypad'
import type { Reference, ReferenceCreateRequest, ChamberConfig } from '../../types/reference.types'

export default function ReferenceManagementView() {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [references, setReferences] = useState<Reference[]>([])
  const [selectedReference, setSelectedReference] = useState<Reference | null>(null)
  const [showEditDialog, setShowEditDialog] = useState(false)
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [filterText, setFilterText] = useState('')

  useEffect(() => {
    loadReferences()
  }, [])

  const loadReferences = async () => {
    try {
      setLoading(true)
      setError(null)
      const refs = await referenceApi.getAllReferences()
      setReferences(refs)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load references')
    } finally {
      setLoading(false)
    }
  }

  const handleCreate = () => {
    setSelectedReference(null)
    setShowCreateDialog(true)
  }

  const handleEdit = (reference: Reference) => {
    setSelectedReference(reference)
    setShowEditDialog(true)
  }

  const handleLoad = async (reference: Reference) => {
    try {
      // Save reference ID to localStorage for main view to use
      localStorage.setItem('lastReferenceId', reference.id)
      setSuccess(`Reference "${reference.id}" loaded successfully`)
      // Navigate to main view after a short delay
      setTimeout(() => {
        navigate('/')
      }, 1000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load reference')
    }
  }

  const handleDelete = async (referenceId: string) => {
    if (!confirm(`Are you sure you want to delete reference "${referenceId}"?`)) {
      return
    }

    try {
      // TODO: Implement delete API call when backend route is available
      setError('Delete functionality requires backend API route. Please implement DELETE /api/refs/:id')
      // await referenceApi.deleteReference(referenceId)
      // loadReferences()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete reference')
    }
  }

  const handleSave = async (referenceData: ReferenceCreateRequest) => {
    try {
      setError(null)
      setSuccess(null)
      
      if (selectedReference) {
        await referenceApi.updateReference(selectedReference.id, referenceData)
        setSuccess(`Reference "${referenceData.id}" updated successfully`)
      } else {
        await referenceApi.createReference(referenceData)
        setSuccess(`Reference "${referenceData.id}" created successfully`)
      }
      setShowEditDialog(false)
      setShowCreateDialog(false)
      loadReferences()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save reference')
    }
  }

  const filteredReferences = references.filter((ref) =>
    ref.id.toLowerCase().includes(filterText.toLowerCase())
  )

  return (
    <div className="container mx-auto px-4 py-6">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h2
          style={{
            fontSize: '28px',
            fontWeight: 'bold',
            color: colors.text,
            fontFamily: 'Arial, sans-serif',
          }}
        >
          Reference Management
        </h2>
        <button
          onClick={handleCreate}
          style={{
            padding: '10px 20px',
            backgroundColor: colors.primary,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: 'pointer',
            fontSize: '14px',
            fontWeight: 'bold',
          }}
        >
          + Add Reference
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

      {/* Filter */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >
        <div style={{ display: 'flex', gap: '15px', alignItems: 'center' }}>
          <label style={{ color: colors.text, fontWeight: 'bold' }}>Filter:</label>
          <input
            type="text"
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Search by Reference ID..."
            style={{
              flex: 1,
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '14px',
            }}
          />
          <button
            onClick={loadReferences}
            disabled={loading}
            style={{
              padding: '8px 16px',
              backgroundColor: colors.grey,
              color: colors.text,
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              cursor: loading ? 'not-allowed' : 'pointer',
              fontSize: '14px',
            }}
          >
            🔄 Refresh
          </button>
        </div>
      </div>

      {/* References Table */}
      {loading && references.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px' }}>
          <p style={{ color: colors.textSecondary }}>Loading references...</p>
        </div>
      ) : filteredReferences.length === 0 ? (
        <div
          style={{
            backgroundColor: colors.white,
            borderRadius: '8px',
            padding: '40px',
            textAlign: 'center',
            border: `1px solid ${colors.border}`,
          }}
        >
          <p style={{ color: colors.textSecondary }}>
            {filterText ? 'No references match your filter' : 'No references found'}
          </p>
        </div>
      ) : (
        <div
          style={{
            backgroundColor: colors.white,
            borderRadius: '8px',
            padding: '20px',
            border: `1px solid ${colors.border}`,
            overflowX: 'auto',
          }}
        >
          <table style={{ width: '100%', borderCollapse: 'collapse', minWidth: '1000px' }}>
            <thead>
              <tr style={{ borderBottom: `2px solid ${colors.border}` }}>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Reference ID
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Chambers
                </th>
                <th style={{ padding: '12px', textAlign: 'left', color: colors.text, fontWeight: 'bold' }}>
                  Created
                </th>
                <th style={{ padding: '12px', textAlign: 'right', color: colors.text, fontWeight: 'bold' }}>
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {filteredReferences.map((ref) => {
                const enabledChambers = ref.chambers?.filter((c) => c.enabled) || []
                const chamberCount = enabledChambers.length

                return (
                  <tr key={ref.id} style={{ borderBottom: `1px solid ${colors.border}` }}>
                    <td style={{ padding: '12px', color: colors.text, fontWeight: 'bold' }}>{ref.id}</td>
                    <td style={{ padding: '12px', color: colors.text }}>
                      {chamberCount > 0 ? (
                        <span
                          style={{
                            padding: '4px 8px',
                            borderRadius: '4px',
                            fontSize: '12px',
                            backgroundColor: colors.statusBg,
                            color: colors.text,
                          }}
                        >
                          {chamberCount} active
                        </span>
                      ) : (
                        <span style={{ color: colors.textSecondary }}>No active chambers</span>
                      )}
                    </td>
                    <td style={{ padding: '12px', color: colors.text }}>
                      {ref.created_at ? new Date(ref.created_at).toLocaleDateString() : '-'}
                    </td>
                    <td style={{ padding: '12px', textAlign: 'right' }}>
                      <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                        <button
                          onClick={() => handleLoad(ref)}
                          title="Load Reference"
                          style={{
                            padding: '8px',
                            backgroundColor: colors.primary,
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '18px',
                            width: '36px',
                            height: '36px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          ⬇️
                        </button>
                        <button
                          onClick={() => handleEdit(ref)}
                          title="Edit Reference"
                          style={{
                            padding: '8px',
                            backgroundColor: colors.primary,
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '18px',
                            width: '36px',
                            height: '36px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          ✏️
                        </button>
                        <button
                          onClick={() => handleDelete(ref.id)}
                          title="Delete Reference"
                          style={{
                            padding: '8px',
                            backgroundColor: colors.error,
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            cursor: 'pointer',
                            fontSize: '18px',
                            width: '36px',
                            height: '36px',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                          }}
                        >
                          🗑️
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Create/Edit Dialog */}
      {(showCreateDialog || showEditDialog) && (
        <ReferenceEditDialog
          reference={selectedReference}
          onSave={handleSave}
          onClose={() => {
            setShowCreateDialog(false)
            setShowEditDialog(false)
            setSelectedReference(null)
          }}
        />
      )}
    </div>
  )
}

interface ReferenceEditDialogProps {
  reference: Reference | null
  onSave: (data: ReferenceCreateRequest) => void
  onClose: () => void
}

function ReferenceEditDialog({ reference, onSave, onClose }: ReferenceEditDialogProps) {
  const [referenceId, setReferenceId] = useState(reference?.id || '')
  // Initialize test_duration from reference level, or from first chamber for backward compatibility
  const initialTestDuration = reference?.test_duration || 
    (reference?.chambers?.[0]?.test_duration) || 90
  const [testDuration, setTestDuration] = useState(initialTestDuration)
  const [chambers, setChambers] = useState<ChamberConfig[]>(
    reference?.chambers || [
      { chamber: 0, target_pressure: 0, pressure_threshold: 0, pressure_tolerance: 0, enabled: false },
      { chamber: 1, target_pressure: 0, pressure_threshold: 0, pressure_tolerance: 0, enabled: false },
      { chamber: 2, target_pressure: 0, pressure_threshold: 0, pressure_tolerance: 0, enabled: false },
    ]
  )
  const [showKeypad, setShowKeypad] = useState(false)
  const [keypadConfig, setKeypadConfig] = useState<{
    chamberIndex?: number
    field: 'target_pressure' | 'pressure_threshold' | 'pressure_tolerance' | 'test_duration'
    value: number
  } | null>(null)

  const handleSave = () => {
    if (!referenceId.trim()) {
      alert('Reference ID is required')
      return
    }

    const referenceData: ReferenceCreateRequest = {
      id: referenceId.trim(),
      name: '', // Required field but empty
      chambers: chambers,
      test_duration: testDuration,
    }

    onSave(referenceData)
  }

  const openKeypad = (chamberIndex: number | undefined, field: 'target_pressure' | 'pressure_threshold' | 'pressure_tolerance' | 'test_duration') => {
    let displayValue: number
    if (field === 'test_duration') {
      displayValue = testDuration
    } else if (chamberIndex !== undefined) {
      // Values are already in mbar
      displayValue = chambers[chamberIndex][field]
    } else {
      displayValue = 0
    }
    setKeypadConfig({
      chamberIndex,
      field,
      value: displayValue,
    })
    setShowKeypad(true)
  }

  const handleKeypadConfirm = (value: number) => {
    if (keypadConfig) {
      if (keypadConfig.field === 'test_duration') {
        setTestDuration(value)
      } else if (keypadConfig.chamberIndex !== undefined) {
        // Values are already in mbar
        updateChamber(keypadConfig.chamberIndex, { [keypadConfig.field]: value })
      }
    }
    setShowKeypad(false)
    setKeypadConfig(null)
  }

  const updateChamber = (index: number, updates: Partial<ChamberConfig>) => {
    const newChambers = [...chambers]
    newChambers[index] = { ...newChambers[index], ...updates }
    setChambers(newChambers)
  }

  return (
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
      onClick={onClose}
    >
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '24px',
          maxWidth: '800px',
          maxHeight: '90vh',
          overflowY: 'auto',
          width: '90%',
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
          <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: colors.text }}>
            {reference ? 'Edit Reference' : 'Create Reference'}
          </h3>
          <button
            onClick={onClose}
            style={{
              padding: '8px 16px',
              backgroundColor: colors.grey,
              color: colors.text,
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              cursor: 'pointer',
            }}
          >
            Close
          </button>
        </div>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Basic Info */}
          <div>
            <label style={{ display: 'block', marginBottom: '8px', color: colors.text, fontWeight: 'bold' }}>
              Reference ID *
            </label>
            <input
              type="text"
              value={referenceId}
              onChange={(e) => setReferenceId(e.target.value)}
              disabled={!!reference}
              style={{
                width: '100%',
                padding: '8px 12px',
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                fontSize: '14px',
                backgroundColor: reference ? colors.grey : colors.white,
              }}
            />
          </div>

          {/* Test Duration */}
          <div>
            <label style={{ display: 'block', marginBottom: '8px', color: colors.text, fontWeight: 'bold' }}>
              Test Duration (s)
            </label>
            <button
              onClick={() => openKeypad(undefined, 'test_duration')}
              style={{
                width: '100%',
                padding: '12px',
                border: `1px solid ${colors.border}`,
                borderRadius: '4px',
                fontSize: '16px',
                fontWeight: 'bold',
                backgroundColor: colors.white,
                color: colors.text,
                cursor: 'pointer',
                textAlign: 'center',
              }}
            >
              {testDuration.toFixed(0)} s
            </button>
          </div>

          {/* Chamber Settings */}
          <div>
            <h4 style={{ fontSize: '16px', fontWeight: 'bold', marginBottom: '15px', color: colors.text }}>
              Chamber Settings
            </h4>
            {chambers.map((chamber, index) => (
              <div
                key={index}
                style={{
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  padding: '15px',
                  marginBottom: '15px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                  <h5 style={{ fontSize: '14px', fontWeight: 'bold', color: colors.text }}>
                    Chamber {chamber.chamber + 1}
                  </h5>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={chamber.enabled}
                      onChange={(e) => updateChamber(index, { enabled: e.target.checked })}
                    />
                    <span style={{ color: colors.text }}>Enabled</span>
                  </label>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '10px' }}>
                  <div>
                    <label style={{ display: 'block', marginBottom: '4px', fontSize: '12px', color: colors.textSecondary }}>
                      Target Pressure (mbar)
                    </label>
                    <button
                      onClick={() => openKeypad(index, 'target_pressure')}
                      style={{
                        width: '100%',
                        padding: '12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '4px',
                        fontSize: '16px',
                        fontWeight: 'bold',
                        backgroundColor: colors.white,
                        color: colors.text,
                        cursor: 'pointer',
                        textAlign: 'center',
                      }}
                    >
                      {Math.round(chamber.target_pressure).toString().padStart(3, '0')} mbar
                    </button>
                  </div>
                  <div>
                    <label style={{ display: 'block', marginBottom: '4px', fontSize: '12px', color: colors.textSecondary }}>
                      Threshold Pressure (mbar)
                    </label>
                    <button
                      onClick={() => openKeypad(index, 'pressure_threshold')}
                      style={{
                        width: '100%',
                        padding: '12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '4px',
                        fontSize: '16px',
                        fontWeight: 'bold',
                        backgroundColor: colors.white,
                        color: colors.text,
                        cursor: 'pointer',
                        textAlign: 'center',
                      }}
                    >
                      {Math.round(chamber.pressure_threshold).toString().padStart(3, '0')} mbar
                    </button>
                  </div>
                  <div>
                    <label style={{ display: 'block', marginBottom: '4px', fontSize: '12px', color: colors.textSecondary }}>
                      Pressure Tolerance
                    </label>
                    <button
                      onClick={() => openKeypad(index, 'pressure_tolerance')}
                      style={{
                        width: '100%',
                        padding: '12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '4px',
                        fontSize: '16px',
                        fontWeight: 'bold',
                        backgroundColor: colors.white,
                        color: colors.text,
                        cursor: 'pointer',
                        textAlign: 'center',
                      }}
                    >
                      {Math.round(chamber.pressure_tolerance).toString().padStart(3, '0')}
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Action Buttons */}
          <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '20px' }}>
            <button
              onClick={onClose}
              style={{
                padding: '10px 20px',
                backgroundColor: colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
              }}
            >
              Cancel
            </button>
            <button
              onClick={handleSave}
              style={{
                padding: '10px 20px',
                backgroundColor: colors.primary,
                color: 'white',
                border: 'none',
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
                fontWeight: 'bold',
              }}
            >
              Save Reference
            </button>
          </div>
        </div>
      </div>

      {/* Numeric Keypad */}
      {showKeypad && keypadConfig && (
        <NumericKeypad
          value={keypadConfig.value}
          onChange={handleKeypadConfirm}
          onClose={() => {
            setShowKeypad(false)
            setKeypadConfig(null)
          }}
          title={
            keypadConfig.field === 'test_duration' ? 'Test Duration' :
            keypadConfig.chamberIndex !== undefined ? `Chamber ${keypadConfig.chamberIndex + 1} - ${
              keypadConfig.field === 'target_pressure' ? 'Target Pressure' :
              keypadConfig.field === 'pressure_threshold' ? 'Threshold Pressure' :
              'Pressure Tolerance'
            }` : ''
          }
          min={
            keypadConfig.field === 'target_pressure' ? 0 :
            keypadConfig.field === 'pressure_threshold' ? 0 :
            keypadConfig.field === 'pressure_tolerance' ? 0 :
            0
          }
          max={
            keypadConfig.field === 'target_pressure' ? 450 :
            keypadConfig.field === 'pressure_threshold' ? 450 :
            keypadConfig.field === 'pressure_tolerance' ? 100 :
            7200
          }
          step={keypadConfig.field === 'pressure_tolerance' ? 1 : keypadConfig.field === 'test_duration' ? 1 : 1}
          unit={
            keypadConfig.field === 'target_pressure' ? 'mbar' :
            keypadConfig.field === 'pressure_threshold' ? 'mbar' :
            keypadConfig.field === 'pressure_tolerance' ? 'mbar' :
            's'
          }
        />
      )}
    </div>
  )
}
