import { useState, useEffect, useRef } from 'react'
import { colors } from '../../lib/colors'
import type { TestMode } from '../../types/test.types'
import { barcodeApi } from '../../services/barcodeApi'
import { useAuth } from '../../hooks/useAuth'

interface BarcodeScannerProps {
  testMode: TestMode
  onBarcodeScanned: (barcode: string, referenceId: string | null, counterValue: number | null) => void
  onError: (message: string) => void
  currentReferenceId?: string | null
}

export function BarcodeScanner({
  testMode,
  onBarcodeScanned,
  onError,
  currentReferenceId,
}: BarcodeScannerProps) {
  const [barcode, setBarcode] = useState('')
  const [isProcessing, setIsProcessing] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const { user } = useAuth()

  // Auto-focus on mount and when mode changes
  useEffect(() => {
    if (testMode !== 'manual' && inputRef.current) {
      const timer = setTimeout(() => {
        inputRef.current?.focus()
      }, 100)
      return () => clearTimeout(timer)
    }
  }, [testMode])

  // Maintain focus when not in manual mode
  useEffect(() => {
    if (testMode === 'manual') return

    const interval = setInterval(() => {
      if (inputRef.current && document.activeElement !== inputRef.current) {
        inputRef.current.focus()
      }
    }, 500)

    return () => clearInterval(interval)
  }, [testMode])

  const handleKeyPress = async (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && barcode.trim() && !isProcessing) {
      await handleBarcodeScan()
    }
  }

  const handleBarcodeScan = async () => {
    const scannedBarcode = barcode.trim()
    if (!scannedBarcode) return

    setIsProcessing(true)

    try {
      if (testMode === 'sequential') {
        // Sequential mode: Full counter validation
        const result = await barcodeApi.validateBarcode(scannedBarcode, testMode, user?.id, user?.username)
        
        if (result.valid) {
          onBarcodeScanned(
            scannedBarcode,
            result.reference_id || null,
            result.counter_value || null
          )
          setBarcode('')
        } else {
          onError(result.error_message || 'Barcode validation failed')
          // Don't clear barcode on error so user can see what was scanned
        }
      } else if (testMode === 'reference') {
        // Reference mode: Full barcode is reference ID (no parsing)
        // Just use the barcode as the reference ID
        onBarcodeScanned(scannedBarcode, scannedBarcode, null)
        setBarcode('')
      } else {
        // Manual mode: Should not reach here, but handle gracefully
        onError('Barcode scanning not available in manual mode')
        setBarcode('')
      }
    } catch (error: any) {
      console.error('Barcode scan error:', error)
      onError(error.message || 'Failed to process barcode')
    } finally {
      setIsProcessing(false)
    }
  }

  if (testMode === 'manual') {
    return null // Manual mode doesn't need barcode scanner
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <label
          style={{
            fontSize: '14px',
            color: colors.textSecondary,
            fontFamily: 'Arial, sans-serif',
            whiteSpace: 'nowrap',
          }}
        >
          {testMode === 'sequential' ? 'Scan Barcode:' : 'Scan Reference Barcode:'}
        </label>
        <input
          ref={inputRef}
          type="text"
          value={barcode}
          onChange={(e) => setBarcode(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={isProcessing}
          placeholder={testMode === 'sequential' ? 'EB3400150' : 'Reference ID'}
          style={{
            flex: 1,
            padding: '8px 10px',
            fontSize: '16px',
            fontFamily: 'Arial, sans-serif',
            border: `2px solid ${colors.border}`,
            borderRadius: '5px',
            backgroundColor: colors.white,
          }}
        />
      </div>
      {currentReferenceId && (
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '14px', color: colors.textSecondary }}>Current Reference:</span>
          <span style={{ fontSize: '16px', fontWeight: 'bold', color: colors.text }}>
            {currentReferenceId}
          </span>
        </div>
      )}
    </div>
  )
}

