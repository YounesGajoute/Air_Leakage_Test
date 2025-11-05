import { useEffect } from 'react'
import { colors } from '../../lib/colors'
import type { TestState } from '../../types/test.types'
import { getPhaseDisplayName } from '../../lib/testState'
import { getStatusBackgroundColor, getStatusBorderColor } from '../../lib/statusColors'

interface StatusControlProps {
  statusMessage: string
  isRunning: boolean
  onStart: () => void
  onStop: () => void
  statusBgColor?: string
  statusBorderColor?: string
  statusTextColor?: string
  testState?: TestState
  elapsedTime?: number
  totalTime?: number
}

export function StatusControl({ 
  statusMessage, 
  isRunning, 
  onStart, 
  onStop,
  statusBgColor = colors.statusBg,
  statusBorderColor = colors.statusBorder,
  statusTextColor = colors.statusText,
  testState = 'IDLE',
  elapsedTime = 0,
  totalTime = 0
}: StatusControlProps) {
  // Calculate progress for TESTING phase
  const progress = testState === 'TESTING' && totalTime > 0 
    ? Math.min(1.0, elapsedTime / totalTime) 
    : testState === 'COMPLETE' 
      ? 1.0 
      : 0

  // Debug logging for progress calculation
  if (testState === 'TESTING') {
    console.log(`[StatusControl] TESTING: elapsedTime=${elapsedTime}s, totalTime=${totalTime}s, progress=${progress.toFixed(3)} (${Math.round(progress * 100)}%), showProgress=${showProgress}`)
  }
  
  // Log when progress changes significantly
  useEffect(() => {
    if (testState === 'TESTING' && totalTime > 0) {
      console.log(`[StatusControl] Progress update: ${(progress * 100).toFixed(1)}% (${elapsedTime}/${totalTime}s)`)
    }
  }, [testState, progress, elapsedTime, totalTime])

  // Get phase display name using centralized utility
  const phaseDisplay = getPhaseDisplayName(testState, statusMessage)
  const showProgress = testState === 'TESTING' // Show progress bar only during TESTING phase
  
  // Get colors using centralized utilities
  const finalBgColor = getStatusBackgroundColor(testState, statusBgColor)
  const finalBorderColor = getStatusBorderColor(testState, statusBorderColor)

  return (
    <div
      style={{
        backgroundColor: colors.white,
        border: `2px solid ${colors.border}`,
        borderRadius: '10px',
        padding: '25px 30px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '30px',
      }}
    >
      <div
        style={{
          backgroundColor: finalBgColor,
          border: `2px solid ${finalBorderColor}`,
          borderRadius: '8px',
          padding: '18px 25px',
          flex: 1,
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* Progress bar overlay for TESTING phase - green bar that moves from left to right */}
        {showProgress && (
          <>
            <div
              style={{
                position: 'absolute',
                top: 0,
                left: 0,
                height: '100%',
                width: `${progress * 100}%`,
                backgroundColor: colors.success, // Green color
                transition: 'width 0.1s linear', // Smooth animation that updates frequently
                zIndex: 1,
              }}
            />
            {/* Debug: Always show progress bar background even at 0% to verify it's rendering */}
            {progress === 0 && (
              <div
                style={{
                  position: 'absolute',
                  top: 0,
                  left: 0,
                  height: '100%',
                  width: '1px', // Very thin bar to show it's rendering
                  backgroundColor: '#00ff00', // Bright green for visibility
                  zIndex: 1,
                }}
              />
            )}
          </>
        )}
        
        {/* Content overlay */}
        <div
          style={{
            position: 'relative',
            zIndex: 2,
            fontSize: '18px',
            color: testState === 'COMPLETE' ? 'white' : (showProgress && progress > 0.5 ? 'white' : statusTextColor),
            fontWeight: '600',
            fontFamily: 'Arial, sans-serif',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <span>{phaseDisplay}</span>
          {showProgress && (
            <span style={{ fontSize: '16px', opacity: 0.9, fontWeight: '500' }}>
              {Math.round(progress * 100)}%
            </span>
          )}
        </div>
      </div>
      <div style={{ display: 'flex', gap: '20px' }}>
        <button
          onClick={onStart}
          disabled={isRunning}
          style={{
            backgroundColor: isRunning ? '#cccccc' : colors.success,
            color: 'white',
            border: 'none',
            borderRadius: '8px',
            padding: '22px 70px',
            fontSize: '20px',
            fontWeight: 'bold',
            cursor: isRunning ? 'not-allowed' : 'pointer',
            fontFamily: 'Arial, sans-serif',
            minWidth: '200px',
          }}
        >
          START
        </button>
        <button
          onClick={onStop}
          disabled={!isRunning}
          style={{
            backgroundColor: !isRunning ? '#cccccc' : colors.error,
            color: 'white',
            border: 'none',
            borderRadius: '8px',
            padding: '22px 70px',
            fontSize: '20px',
            fontWeight: 'bold',
            cursor: !isRunning ? 'not-allowed' : 'pointer',
            fontFamily: 'Arial, sans-serif',
            minWidth: '200px',
          }}
        >
          STOP
        </button>
      </div>
    </div>
  )
}

