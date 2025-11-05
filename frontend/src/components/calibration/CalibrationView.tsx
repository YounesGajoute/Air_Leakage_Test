import { useState, useEffect } from 'react'
import { calibrationApi, type CalibrationHistoryEntry } from '../../services/calibrationApi'
import { colors } from '../../lib/colors'
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '../ui/dialog'

export default function CalibrationView() {
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [currentChamber, setCurrentChamber] = useState(0) // 0-2
  const [chamberOffsets, setChamberOffsets] = useState<number[]>([0, 0, 0])
  const [calibrationHistory, setCalibrationHistory] = useState<CalibrationHistoryEntry[]>([])
  const [showManualDialog, setShowManualDialog] = useState(false)
  const [manualOffset, setManualOffset] = useState('0.0')

  useEffect(() => {
    loadCalibrations()
  }, [])

  useEffect(() => {
    loadHistory()
  }, [currentChamber])

  const loadCalibrations = async () => {
    try {
      setLoading(true)
      setError(null)
      const data = await calibrationApi.getChambers()
      const offsets = data.map((c) => c.offset)
      setChamberOffsets(offsets.length === 3 ? offsets : [0, 0, 0])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load calibrations')
    } finally {
      setLoading(false)
    }
  }

  const loadHistory = async () => {
    try {
      const history = await calibrationApi.getHistory(10, currentChamber)
      setCalibrationHistory(history)
    } catch (err) {
      console.error('Failed to load calibration history:', err)
    }
  }

  const adjustOffset = (amount: number) => {
    const newOffsets = [...chamberOffsets]
    const currentOffset = newOffsets[currentChamber]
    const newOffset = Math.max(-100, Math.min(100, currentOffset + amount))
    newOffsets[currentChamber] = parseFloat(newOffset.toFixed(1))
    setChamberOffsets(newOffsets)
    setSuccess(null)
    setError(null)
  }

  const handleManualOffset = () => {
    const value = parseFloat(manualOffset)
    if (isNaN(value) || value < -100 || value > 100) {
      setError('Offset must be between -100 and 100 mbar')
      return
    }
    const newOffsets = [...chamberOffsets]
    newOffsets[currentChamber] = parseFloat(value.toFixed(1))
    setChamberOffsets(newOffsets)
    setShowManualDialog(false)
    setManualOffset('0.0')
    setSuccess(null)
    setError(null)
  }

  const resetOffset = () => {
    const newOffsets = [...chamberOffsets]
    newOffsets[currentChamber] = 0.0
    setChamberOffsets(newOffsets)
    setSuccess(null)
    setError(null)
  }

  const applyOffset = async () => {
    try {
      setSaving(true)
      setError(null)
      const offset = chamberOffsets[currentChamber]
      await calibrationApi.setChamberOffset(currentChamber, offset)
      setSuccess(`Offset of ${offset.toFixed(1)} mbar saved for Chamber ${currentChamber + 1}`)
      await loadCalibrations()
      await loadHistory()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to apply offset')
    } finally {
      setSaving(false)
    }
  }

  const saveAllOffsets = async () => {
    try {
      setSaving(true)
      setError(null)
      let successCount = 0

      for (let i = 0; i < 3; i++) {
        try {
          await calibrationApi.setChamberOffset(i, chamberOffsets[i])
          successCount++
        } catch (err) {
          console.error(`Failed to save offset for chamber ${i + 1}:`, err)
        }
      }

      if (successCount === 3) {
        setSuccess('All chamber offsets saved successfully')
        await loadCalibrations()
        await loadHistory()
      } else {
        setError(`Only ${successCount}/3 chamber offsets saved successfully`)
      }
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save all offsets')
    } finally {
      setSaving(false)
    }
  }

  const loadOffsets = async () => {
    try {
      setLoading(true)
      setError(null)
      await loadCalibrations()
      setSuccess('Chamber offsets loaded successfully')
      await loadHistory()
      setTimeout(() => setSuccess(null), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load offsets')
    } finally {
      setLoading(false)
    }
  }

  if (loading && chamberOffsets.every((o) => o === 0)) {
    return (
      <div style={{ textAlign: 'center', padding: '40px' }}>
        <p style={{ color: colors.textSecondary }}>Loading calibration data...</p>
      </div>
    )
  }

  return (
    <div style={{ padding: '20px', maxWidth: '1200px', margin: '0 auto' }}>
      {/* Header */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >

        {/* Chamber Selection */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
          <label style={{ color: colors.text, fontWeight: 'bold' }}>Select Chamber:</label>
          {[0, 1, 2].map((chamber) => (
            <label
              key={chamber}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                cursor: 'pointer',
                padding: '8px 12px',
                borderRadius: '6px',
                backgroundColor: currentChamber === chamber ? colors.primary : 'transparent',
                color: currentChamber === chamber ? 'white' : colors.text,
              }}
            >
              <input
                type="radio"
                name="chamber"
                value={chamber}
                checked={currentChamber === chamber}
                onChange={() => setCurrentChamber(chamber)}
                style={{ cursor: 'pointer' }}
              />
              Chamber {chamber + 1}
            </label>
          ))}
        </div>
      </div>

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

      <div
        style={{
          backgroundColor: success ? '#DFF0D8' : 'transparent',
          color: success ? colors.success : 'transparent',
          padding: '12px',
          borderRadius: '6px',
          marginBottom: '20px',
          border: success ? `1px solid ${colors.success}` : 'none',
          height: '44px',
          display: 'flex',
          alignItems: 'center',
        }}
      >
        {success}
      </div>

      {/* Offset Adjustment Section */}
      <div
        style={{
          backgroundColor: colors.white,
          borderRadius: '8px',
          padding: '20px',
          marginBottom: '20px',
          border: `1px solid ${colors.border}`,
        }}
      >

        {/* Current Offset Display */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px' }}>
          <label style={{ color: colors.text, fontWeight: 'bold' }}>Current Offset:</label>
          <span
            style={{
              fontSize: '24px',
              fontWeight: 'bold',
              color: colors.primary,
            }}
          >
            {chamberOffsets[currentChamber].toFixed(1)} mbar
          </span>
        </div>

        {/* Quick Adjustment Buttons */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '20px', flexWrap: 'wrap' }}>
          <label style={{ color: colors.text, fontWeight: 'bold', marginRight: '10px' }}>Adjust Offset:</label>
          {[-10, -5, -1, 1, 5, 10].map((amount) => (
            <button
              key={amount}
              onClick={() => adjustOffset(amount)}
              style={{
                padding: '8px 16px',
                backgroundColor: colors.grey,
                color: colors.text,
                border: `1px solid ${colors.border}`,
                borderRadius: '6px',
                cursor: 'pointer',
                fontSize: '14px',
                fontWeight: 'bold',
                minWidth: '50px',
              }}
            >
              {amount > 0 ? '+' : ''}{amount}
            </button>
          ))}
          <button
            onClick={() => {
              setManualOffset(chamberOffsets[currentChamber].toString())
              setShowManualDialog(true)
            }}
            style={{
              padding: '8px 16px',
              backgroundColor: colors.primary,
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: 'bold',
              marginLeft: '10px',
            }}
          >
            Set Manual
          </button>
          <button
            onClick={resetOffset}
            style={{
              padding: '8px 16px',
              backgroundColor: colors.grey,
              color: colors.text,
              border: `1px solid ${colors.border}`,
              borderRadius: '6px',
              cursor: 'pointer',
              fontSize: '14px',
              fontWeight: 'bold',
            }}
          >
            Reset to 0
          </button>
        </div>

      </div>

      {/* Calibration History */}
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
          Information - Chamber {currentChamber + 1}
        </h3>

        {calibrationHistory.length === 0 ? (
          <p style={{ color: colors.textSecondary }}>
            No calibration history available for Chamber {currentChamber + 1}.
          </p>
        ) : (
          <div style={{ padding: '15px', backgroundColor: colors.grey, borderRadius: '6px' }}>
            <p style={{ color: colors.text, marginBottom: '5px' }}>
              Date: {new Date(calibrationHistory[0].calibration_date).toLocaleString()}
            </p>
            <p style={{ color: colors.text, marginBottom: '5px' }}>
              Offset: {calibrationHistory[0].offset.toFixed(1)} mbar
            </p>
            {calibrationHistory[0].calibrated_by && (
              <p style={{ color: colors.textSecondary, fontSize: '14px' }}>
                Calibrated by: {calibrationHistory[0].calibrated_by}
              </p>
            )}
          </div>
        )}
      </div>

      {/* Action Buttons */}
      <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-start' }}>
        <button
          onClick={applyOffset}
          disabled={saving}
          style={{
            padding: '12px 24px',
            backgroundColor: colors.primary,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: saving ? 'not-allowed' : 'pointer',
            fontSize: '16px',
            fontWeight: 'bold',
            opacity: saving ? 0.6 : 1,
          }}
        >
          {saving ? 'Applying...' : 'Apply Offset'}
        </button>
        <button
          onClick={saveAllOffsets}
          disabled={saving}
          style={{
            padding: '12px 24px',
            backgroundColor: colors.primary,
            color: 'white',
            border: 'none',
            borderRadius: '6px',
            cursor: saving ? 'not-allowed' : 'pointer',
            fontSize: '16px',
            fontWeight: 'bold',
            opacity: saving ? 0.6 : 1,
          }}
        >
          {saving ? 'Saving...' : 'Save All Offsets'}
        </button>
        <button
          onClick={loadOffsets}
          disabled={loading}
          style={{
            padding: '12px 24px',
            backgroundColor: colors.grey,
            color: colors.text,
            border: `1px solid ${colors.border}`,
            borderRadius: '6px',
            cursor: loading ? 'not-allowed' : 'pointer',
            fontSize: '16px',
            fontWeight: 'bold',
            opacity: loading ? 0.6 : 1,
          }}
        >
          Load Offsets
        </button>
      </div>

      {/* Manual Offset Dialog */}
      <Dialog open={showManualDialog} onOpenChange={setShowManualDialog}>
        <DialogContent style={{ maxWidth: '400px' }}>
          <DialogHeader>
            <DialogTitle>Set Manual Offset for Chamber {currentChamber + 1}</DialogTitle>
          </DialogHeader>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '5px', color: colors.text, fontWeight: 'bold' }}>
                Offset (mbar):
              </label>
              <input
                type="number"
                step="0.1"
                min="-100"
                max="100"
                value={manualOffset}
                onChange={(e) => setManualOffset(e.target.value)}
                style={{
                  width: '100%',
                  padding: '8px 12px',
                  border: `1px solid ${colors.border}`,
                  borderRadius: '6px',
                  fontSize: '16px',
                }}
                autoFocus
              />
              <p style={{ color: colors.textSecondary, fontSize: '12px', marginTop: '5px' }}>
                Range: -100 to 100 mbar
              </p>
            </div>
            <div style={{ display: 'flex', gap: '10px', justifyContent: 'flex-end' }}>
              <button
                onClick={() => setShowManualDialog(false)}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.grey,
                  color: colors.text,
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Cancel
              </button>
              <button
                onClick={handleManualOffset}
                style={{
                  padding: '10px 20px',
                  backgroundColor: colors.primary,
                  color: 'white',
                  border: 'none',
                  borderRadius: '6px',
                  cursor: 'pointer',
                  fontSize: '14px',
                }}
              >
                Set Offset
              </button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}
