import { useState, useEffect } from 'react'
import { settingsApi } from '../../../services/settingsApi'
import { counterApi } from '../../../services/counterApi'
import { useAuth } from '../../../hooks/useAuth'
import type { SystemSettings } from '../../../types/settings.types'
import { colors } from '../../../lib/colors'

export default function GeneralSettingsSection() {
  const { logout } = useAuth()
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [settings, setSettings] = useState<SystemSettings>({
    require_login: false,
    session_timeout: 600,
    test_mode: 'sequential',
    test_duration: 30, // Keep for type compatibility but not displayed
    enforce_sequential: true,
  })
  const [hasChanges, setHasChanges] = useState(false)
  const [currentTime, setCurrentTime] = useState<string>('')
  const [resettingCounter, setResettingCounter] = useState(false)
  const [dateTimeInput, setDateTimeInput] = useState<string>('')
  const [showDateTimeDialog, setShowDateTimeDialog] = useState(false)

  useEffect(() => {
    loadSettings()
    loadSystemTime()
    
    // Update current time display every second
    const timeInterval = setInterval(() => {
      updateCurrentTimeDisplay()
    }, 1000)
    
    return () => clearInterval(timeInterval)
  }, [])

  const loadSystemTime = async () => {
    try {
      const response = await settingsApi.getSystemTime()
      if (response.current_time) {
        setCurrentTime(response.current_time)
        // Initialize datetime input with current time
        const dt = new Date(response.current_time)
        const year = dt.getFullYear()
        const month = String(dt.getMonth() + 1).padStart(2, '0')
        const day = String(dt.getDate()).padStart(2, '0')
        const hours = String(dt.getHours()).padStart(2, '0')
        const minutes = String(dt.getMinutes()).padStart(2, '0')
        setDateTimeInput(`${year}-${month}-${day}T${hours}:${minutes}`)
      }
    } catch (err) {
      console.error('Error loading system time:', err)
      updateCurrentTimeDisplay()
    }
  }

  const updateCurrentTimeDisplay = () => {
    const now = new Date()
    setCurrentTime(now.toISOString())
  }

  const handleResetCounter = async () => {
    const reason = window.prompt('Enter reason for resetting counter (required):')
    if (!reason || reason.trim() === '') {
      return
    }

    if (!window.confirm('Are you ABSOLUTELY SURE you want to reset the counter to 0?\n\nThis action cannot be undone and will create a gap in traceability.')) {
      return
    }

    try {
      setResettingCounter(true)
      setError(null)
      await counterApi.resetCounter(reason.trim())
      setSuccess('Counter reset successfully')
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reset counter')
    } finally {
      setResettingCounter(false)
    }
  }

  const handleSetDateTime = async () => {
    if (!dateTimeInput) {
      setError('Please enter a valid date and time')
      return
    }

    try {
      setSaving(true)
      setError(null)
      // Convert to ISO format
      const dt = new Date(dateTimeInput)
      if (isNaN(dt.getTime())) {
        setError('Invalid date and time')
        return
      }
      
      await settingsApi.setSystemTime(dt.toISOString())
      setSuccess('System date and time updated successfully')
      setShowDateTimeDialog(false)
      loadSystemTime()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err: any) {
      // Handle permission errors specifically
      const errorMessage = err instanceof Error ? err.message : String(err)
      
      // Check for authentication errors (401)
      if (errorMessage.includes('401') || 
          errorMessage.toLowerCase().includes('unauthorized')) {
        setError('Session expired. Please log in again.')
        // Auto-logout after a delay (without redirect)
        setTimeout(() => {
          logout()
        }, 2000)
      } else if (errorMessage.includes('403') || 
          errorMessage.toLowerCase().includes('permission') || 
          errorMessage.toLowerCase().includes('insufficient') ||
          errorMessage.toLowerCase().includes('admin')) {
        setError('Admin permission required to set system date and time')
      } else {
        setError(errorMessage || 'Failed to set system date and time')
      }
    } finally {
      setSaving(false)
    }
  }

  const loadSettings = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await settingsApi.getSystemSettings()
      // Ensure enforce_sequential has a default value
      setSettings({
        ...data,
        enforce_sequential: data.enforce_sequential ?? true,
      })
      setHasChanges(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load settings')
    } finally {
      setLoading(false)
    }
  }

  const handleChange = (key: keyof SystemSettings, value: any) => {
    setSettings((prev) => ({ ...prev, [key]: value }))
    setHasChanges(true)
    setSuccess(null)
    setError(null)
  }

  const handleSave = async () => {
    try {
      setSaving(true)
      setError(null)
      await settingsApi.updateSystemSettings(settings)
      setSuccess('Settings saved successfully')
      setHasChanges(false)
      
      // Clear success message after 3 seconds
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    if (window.confirm('Are you sure you want to reset all settings to defaults?')) {
      loadSettings()
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '40px' }}>
        <p style={{ color: colors.textSecondary }}>Loading settings...</p>
      </div>
    )
  }

  const timeoutHours = Math.floor(settings.session_timeout / 3600)
  const timeoutMinutes = Math.floor((settings.session_timeout % 3600) / 60)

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
        General Settings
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

      {/* Test Mode Card */}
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
          Test Mode
        </h3>
        <p style={{ color: colors.textSecondary, marginBottom: '15px', fontSize: '14px' }}>
          Select the test mode for the system
        </p>

        <div style={{ display: 'flex', gap: '20px', marginBottom: '15px' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input
              type="radio"
              name="test_mode"
              value="manual"
              checked={settings.test_mode === 'manual'}
              onChange={(e) => handleChange('test_mode', e.target.value)}
            />
            <span>Manual Mode</span>
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input
              type="radio"
              name="test_mode"
              value="reference"
              checked={settings.test_mode === 'reference'}
              onChange={(e) => handleChange('test_mode', e.target.value)}
            />
            <span>Reference Mode</span>
          </label>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input
              type="radio"
              name="test_mode"
              value="sequential"
              checked={settings.test_mode === 'sequential'}
              onChange={(e) => handleChange('test_mode', e.target.value)}
            />
            <span>Sequential Mode</span>
          </label>
        </div>

        {/* Sequential Mode Configuration */}
        {settings.test_mode === 'sequential' && (
          <div
            style={{
              marginTop: '20px',
              paddingTop: '20px',
              borderTop: `1px solid ${colors.border}`,
            }}
          >
            <h4
              style={{
                fontSize: '16px',
                fontWeight: 'bold',
                marginBottom: '15px',
                color: colors.text,
              }}
            >
              Sequential Mode Configuration
            </h4>

            <div style={{ marginBottom: '15px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={settings.enforce_sequential ?? true}
                  onChange={(e) => handleChange('enforce_sequential', e.target.checked)}
                />
                <span>Enable sequence validation (+1 enforcement)</span>
              </label>
              <p style={{ color: colors.textSecondary, fontSize: '12px', marginTop: '5px', marginLeft: '28px' }}>
                Enforces that barcode counter values must increment by exactly 1
              </p>
            </div>

            <div style={{ marginTop: '20px' }}>
              <button
                onClick={handleResetCounter}
                disabled={resettingCounter}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.error || '#DC3545',
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: resettingCounter ? 'not-allowed' : 'pointer',
                  fontSize: '14px',
                  fontWeight: 'bold',
                  opacity: resettingCounter ? 0.6 : 1,
                }}
              >
                {resettingCounter ? 'Resetting...' : 'Reset Counter'}
              </button>
              <p style={{ color: colors.textSecondary, fontSize: '12px', marginTop: '5px' }}>
                Reset counter to 0 (requires admin permission and reason)
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Login Requirements Card */}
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
          Login Requirements
        </h3>
        <p style={{ color: colors.textSecondary, marginBottom: '15px', fontSize: '14px' }}>
          Authentication and session expiration
        </p>

        <div style={{ marginBottom: '15px' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={settings.require_login}
              onChange={(e) => handleChange('require_login', e.target.checked)}
            />
            <span>Require login</span>
          </label>
        </div>

        {settings.require_login && (
          <div style={{ marginTop: '15px', paddingLeft: '25px' }}>
            <label style={{ display: 'block', marginBottom: '8px', color: colors.text }}>
              Session Timeout:
            </label>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
              <div>
                <label style={{ fontSize: '12px', color: colors.textSecondary }}>Hours</label>
                <input
                  type="number"
                  min="0"
                  max="24"
                  value={timeoutHours}
                  onChange={(e) => {
                    const hours = parseInt(e.target.value) || 0
                    const minutes = timeoutMinutes
                    handleChange('session_timeout', hours * 3600 + minutes * 60)
                  }}
                  style={{
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '16px',
                    width: '80px',
                    marginRight: '10px',
                  }}
                />
              </div>
              <div>
                <label style={{ fontSize: '12px', color: colors.textSecondary }}>Minutes</label>
                <input
                  type="number"
                  min="0"
                  max="59"
                  value={timeoutMinutes}
                  onChange={(e) => {
                    const hours = timeoutHours
                    const minutes = parseInt(e.target.value) || 0
                    handleChange('session_timeout', hours * 3600 + minutes * 60)
                  }}
                  style={{
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '16px',
                    width: '80px',
                  }}
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* System Date and Time Card */}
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
          System Date and Time
        </h3>
        <p style={{ color: colors.textSecondary, marginBottom: '15px', fontSize: '14px' }}>
          View and adjust system date and time settings
        </p>

        <div style={{ display: 'flex', alignItems: 'center', gap: '20px', marginBottom: '15px' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontSize: '14px' }}>
              Current System Time:
            </label>
            <div
              style={{
                fontSize: '18px',
                fontWeight: 'bold',
                color: colors.primary,
                fontFamily: 'monospace',
              }}
            >
              {currentTime ? new Date(currentTime).toLocaleString() : 'Loading...'}
            </div>
          </div>
        </div>

        <button
          onClick={() => setShowDateTimeDialog(true)}
          disabled={saving}
          style={{
            padding: '10px 20px',
            backgroundColor: colors.primary,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: saving ? 'not-allowed' : 'pointer',
            fontSize: '14px',
            fontWeight: 'bold',
            opacity: saving ? 0.6 : 1,
          }}
        >
          Set Date & Time
        </button>

        {/* Date/Time Dialog */}
        {showDateTimeDialog && (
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
            onClick={() => setShowDateTimeDialog(false)}
          >
            <div
              style={{
                backgroundColor: colors.white,
                borderRadius: '8px',
                padding: '30px',
                minWidth: '400px',
                border: `1px solid ${colors.border}`,
              }}
              onClick={(e) => e.stopPropagation()}
            >
              <h3
                style={{
                  fontSize: '18px',
                  fontWeight: 'bold',
                  marginBottom: '20px',
                  color: colors.text,
                }}
              >
                Set System Date and Time
              </h3>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', marginBottom: '8px', color: colors.text }}>
                  Date & Time:
                </label>
                <input
                  type="datetime-local"
                  value={dateTimeInput}
                  onChange={(e) => setDateTimeInput(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    border: `1px solid ${colors.border}`,
                    borderRadius: '6px',
                    fontSize: '16px',
                  }}
                />
              </div>

              <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
                <button
                  onClick={() => setShowDateTimeDialog(false)}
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
                  Cancel
                </button>
                <button
                  onClick={handleSetDateTime}
                  disabled={saving || !dateTimeInput}
                  style={{
                    padding: '10px 20px',
                    backgroundColor: saving || !dateTimeInput ? colors.grey : colors.primary,
                    color: 'white',
                    border: 'none',
                    borderRadius: '6px',
                    cursor: saving || !dateTimeInput ? 'not-allowed' : 'pointer',
                    fontSize: '14px',
                    fontWeight: 'bold',
                    opacity: saving || !dateTimeInput ? 0.6 : 1,
                  }}
                >
                  {saving ? 'Saving...' : 'Set Time'}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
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
          Reset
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
          {saving ? 'Saving...' : 'Save Settings'}
        </button>
      </div>
    </div>
  )
}

