import { useState, useEffect } from 'react'
import { settingsApi } from '../../../services/settingsApi'
import type { ChamberConfiguration, SystemSettings } from '../../../types/settings.types'
import { colors } from '../../../lib/colors'

export default function ChamberSettingsSection() {
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [chambers, setChambers] = useState<ChamberConfiguration[]>([
    { chamber: 0, enabled: true, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
    { chamber: 1, enabled: true, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
    { chamber: 2, enabled: false, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
  ])
  const [expandedChambers, setExpandedChambers] = useState<Set<number>>(new Set([0]))
  const [testDuration, setTestDuration] = useState<number>(30)
  const [hasChanges, setHasChanges] = useState(false)

  useEffect(() => {
    loadSettings()
  }, [])

  const loadSettings = async () => {
    try {
      setLoading(true)
      setError(null)
      const [chamberData, systemData] = await Promise.all([
        settingsApi.getChamberSettings(),
        settingsApi.getSystemSettings()
      ])
      if (chamberData.length > 0) {
        setChambers(chamberData)
      }
      if (systemData.test_duration) {
        setTestDuration(systemData.test_duration)
      }
      setHasChanges(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load manual configuration')
    } finally {
      setLoading(false)
    }
  }

  const updateChamber = (chamberIndex: number, updates: Partial<ChamberConfiguration>) => {
    setChambers((prev) =>
      prev.map((ch) => (ch.chamber === chamberIndex ? { ...ch, ...updates } : ch))
    )
    setHasChanges(true)
    setSuccess(null)
    setError(null)
  }

  const handleTestDurationChange = (value: number) => {
    setTestDuration(value)
    setHasChanges(true)
    setSuccess(null)
    setError(null)
  }

  const toggleExpand = (chamberIndex: number) => {
    setExpandedChambers((prev) => {
      const newSet = new Set(prev)
      if (newSet.has(chamberIndex)) {
        newSet.delete(chamberIndex)
      } else {
        newSet.add(chamberIndex)
      }
      return newSet
    })
  }

  const handleSave = async () => {
    try {
      setSaving(true)
      setError(null)
      await Promise.all([
        settingsApi.updateChamberSettings(chambers),
        settingsApi.updateSystemSettings({ test_duration: testDuration })
      ])
      setSuccess('Manual configuration saved successfully')
      setHasChanges(false)
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save manual configuration')
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    if (window.confirm('Are you sure you want to reset all manual configuration to defaults?')) {
      setChambers([
        { chamber: 0, enabled: true, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
        { chamber: 1, enabled: true, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
        { chamber: 2, enabled: false, pressure_target: 150, pressure_threshold: 5, pressure_tolerance: 2 },
      ])
      setTestDuration(30)
      setHasChanges(true)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '40px' }}>
        <p style={{ color: colors.textSecondary }}>Loading manual configuration...</p>
      </div>
    )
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
        Manual Mode Configuration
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

      {/* Test Duration Card */}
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
            marginBottom: '10px',
            color: colors.text,
          }}
        >
          Test Duration
        </h3>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <input
            type="number"
            min="1"
            max="300"
            value={testDuration}
            onChange={(e) => handleTestDurationChange(parseInt(e.target.value) || 30)}
            style={{
              padding: '8px 12px',
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              fontSize: '16px',
              width: '120px',
            }}
          />
          <span style={{ color: colors.textSecondary }}>seconds</span>
        </div>
      </div>

      {/* Chamber Panels */}
      {chambers.map((chamber) => {
        const isExpanded = expandedChambers.has(chamber.chamber)
        const chamberNum = chamber.chamber + 1 // Display as 1-based

        return (
          <div
            key={chamber.chamber}
            style={{
              backgroundColor: colors.white,
              borderRadius: '8px',
              padding: '15px',
              marginBottom: '15px',
              border: `1px solid ${colors.border}`,
            }}
          >
            {/* Header */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                cursor: 'pointer',
              }}
              onClick={() => toggleExpand(chamber.chamber)}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ fontSize: '18px', fontWeight: 'bold', color: colors.text }}>
                  {isExpanded ? '▼' : '▶'} Chamber {chamberNum}
                </span>
              </div>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={chamber.enabled}
                  onChange={(e) => {
                    e.stopPropagation()
                    updateChamber(chamber.chamber, { enabled: e.target.checked })
                  }}
                />
                <span style={{ color: colors.text }}>Enabled</span>
              </label>
            </div>

            {/* Content (when expanded) */}
            {isExpanded && (
              <div style={{ marginTop: '15px', paddingLeft: '20px' }}>
                {/* Pressure Target */}
                <div style={{ marginBottom: '15px' }}>
                  <label
                    style={{
                      display: 'block',
                      marginBottom: '5px',
                      color: colors.text,
                      fontWeight: 'bold',
                    }}
                  >
                    Target Pressure:
                  </label>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <input
                      type="number"
                      min="0"
                      max="500"
                      value={chamber.pressure_target}
                      onChange={(e) =>
                        updateChamber(chamber.chamber, {
                          pressure_target: parseInt(e.target.value) || 0,
                        })
                      }
                      style={{
                        padding: '8px 12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '6px',
                        fontSize: '16px',
                        width: '120px',
                      }}
                    />
                    <span style={{ color: colors.textSecondary }}>mbar</span>
                  </div>
                  <p style={{ fontSize: '12px', color: colors.textSecondary, marginTop: '5px' }}>
                    The target pressure to reach during testing.
                  </p>
                </div>

                {/* Pressure Threshold */}
                <div style={{ marginBottom: '15px' }}>
                  <label
                    style={{
                      display: 'block',
                      marginBottom: '5px',
                      color: colors.text,
                      fontWeight: 'bold',
                    }}
                  >
                    Threshold Pressure:
                  </label>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <input
                      type="number"
                      min="0"
                      max="500"
                      value={chamber.pressure_threshold}
                      onChange={(e) =>
                        updateChamber(chamber.chamber, {
                          pressure_threshold: parseInt(e.target.value) || 0,
                        })
                      }
                      style={{
                        padding: '8px 12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '6px',
                        fontSize: '16px',
                        width: '120px',
                      }}
                    />
                    <span style={{ color: colors.textSecondary }}>mbar</span>
                  </div>
                  <p style={{ fontSize: '12px', color: colors.textSecondary, marginTop: '5px' }}>
                    Minimum pressure that must be maintained during test.
                  </p>
                </div>

                {/* Pressure Tolerance */}
                <div style={{ marginBottom: '15px' }}>
                  <label
                    style={{
                      display: 'block',
                      marginBottom: '5px',
                      color: colors.text,
                      fontWeight: 'bold',
                    }}
                  >
                    Pressure Tolerance:
                  </label>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      value={chamber.pressure_tolerance}
                      onChange={(e) =>
                        updateChamber(chamber.chamber, {
                          pressure_tolerance: parseInt(e.target.value) || 0,
                        })
                      }
                      style={{
                        padding: '8px 12px',
                        border: `1px solid ${colors.border}`,
                        borderRadius: '6px',
                        fontSize: '16px',
                        width: '120px',
                      }}
                    />
                    <span style={{ color: colors.textSecondary }}>mbar</span>
                  </div>
                  <p style={{ fontSize: '12px', color: colors.textSecondary, marginTop: '5px' }}>
                    Allowed pressure variation around target.
                  </p>
                </div>
              </div>
            )}
          </div>
        )
      })}

      {/* Action Buttons */}
      <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end', marginTop: '20px' }}>
        <button
          onClick={handleReset}
          disabled={saving}
          style={{
            padding: '10px 20px',
            backgroundColor: colors.grey,
            color: colors.text,
            border: `1px solid ${colors.border}`,
            borderRadius: '6px',
            cursor: saving ? 'not-allowed' : 'pointer',
            fontSize: '14px',
            fontWeight: 'bold',
            opacity: saving ? 0.6 : 1,
          }}
        >
          Reset to Defaults
        </button>
        <button
          onClick={handleSave}
          disabled={saving || !hasChanges}
          style={{
            padding: '10px 20px',
            backgroundColor: hasChanges && !saving ? colors.primary : colors.grey,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: hasChanges && !saving ? 'pointer' : 'not-allowed',
            fontSize: '14px',
            fontWeight: 'bold',
            opacity: hasChanges && !saving ? 1 : 0.6,
          }}
        >
          {saving ? 'Saving...' : 'Apply Manual Configuration'}
        </button>
      </div>
    </div>
  )
}

