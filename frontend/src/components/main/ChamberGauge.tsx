import { useMemo, useEffect, useState } from 'react'
import { colors } from '../../lib/colors'

interface WarningState {
  timeWarning: boolean
  pressureWarning: boolean
  criticalPressure: boolean
}

interface ChamberGaugeProps {
  chamberIndex: number
  currentPressure: number // in mbar (0-500)
  targetPressure: number // in mbar
  thresholdPressure: number // in mbar
  enabled: boolean
  animationDuration?: number
  onWarningStateChange?: (warningState: WarningState) => void
  tolerance?: number // in mbar
  failed?: boolean
  size?: number
  // Time-related props (for dual concentric gauge)
  currentTime?: number // in minutes (for time arc)
  targetTime?: number // in minutes
  maxTime?: number // in minutes (for backward compatibility)
  testDuration?: number // in seconds (preferred - Test Duration from system settings or reference)
  showWarnings?: boolean
}

const MAX_PRESSURE = 500 // mbar
const GAUGE_SIZE = 200

export function ChamberGauge({
  chamberIndex,
  currentPressure,
  targetPressure,
  thresholdPressure,
  enabled,
  animationDuration = 300,
  onWarningStateChange,
  tolerance = 0,
  failed = false,
  size = GAUGE_SIZE,
  currentTime = 0,
  targetTime = 15,
  maxTime = 15,
  testDuration, // Test Duration in seconds (preferred over maxTime)
  showWarnings = true,
}: ChamberGaugeProps) {
  // Warning states
  const [timeWarning, setTimeWarning] = useState(false)
  const [pressureWarning, setPressureWarning] = useState(false)
  const [criticalPressure, setCriticalPressure] = useState(false)

  // Check for warnings
  useEffect(() => {
    const newTimeWarning = currentTime > targetTime * 0.95
    const newPressureWarning = currentPressure > targetPressure * 1.1
    const newCriticalPressure = currentPressure > MAX_PRESSURE * 0.95

    if (showWarnings) {
      if (newTimeWarning !== timeWarning) {
        setTimeWarning(newTimeWarning)
      }

      if (newPressureWarning !== pressureWarning) {
        setPressureWarning(newPressureWarning)
      }

      if (newCriticalPressure !== criticalPressure) {
        setCriticalPressure(newCriticalPressure)
      }
    }
  }, [currentTime, currentPressure, targetTime, targetPressure, showWarnings, timeWarning, pressureWarning, criticalPressure])

  // Notify parent of warning state changes
  useEffect(() => {
    if (onWarningStateChange) {
      onWarningStateChange({
        timeWarning,
        pressureWarning,
        criticalPressure,
      })
    }
  }, [timeWarning, pressureWarning, criticalPressure, onWarningStateChange])

  // Gauge configuration - using useMemo for performance
  const scaleFactor = size / GAUGE_SIZE
  // Use testDuration in seconds if provided, otherwise convert maxTime from minutes to seconds
  // testDuration is the Test Duration from system settings or reference
  const maxTimeSeconds = testDuration !== undefined && testDuration > 0 
    ? testDuration  // Use Test Duration directly in seconds
    : Math.max(1, maxTime || 15) * 60  // Fallback: convert maxTime from minutes to seconds
  const safeMaxTime = maxTimeSeconds / 60 // For backward compatibility calculations
  
  // Calculate dynamic tick count and label step based on test duration
  // For time: adjust tick count and label step based on duration in seconds
  const getTimeTickConfig = (durationSeconds: number) => {
    if (durationSeconds <= 60) {
      // Short duration (<= 1 minute): show every 10 seconds, max 7 ticks
      return { tickCount: Math.min(7, Math.max(3, Math.floor(durationSeconds / 10) + 1)), labelStepSeconds: 10 }
    } else if (durationSeconds <= 180) {
      // Short-medium duration (1-3 minutes): show every 30 seconds
      return { tickCount: Math.min(7, Math.max(4, Math.floor(durationSeconds / 30) + 1)), labelStepSeconds: 30 }
    } else if (durationSeconds <= 600) {
      // Medium duration (3-10 minutes): show every 60 seconds (1 minute)
      return { tickCount: Math.min(11, Math.max(4, Math.floor(durationSeconds / 60) + 1)), labelStepSeconds: 60 }
    } else if (durationSeconds <= 1200) {
      // Medium-long duration (10-20 minutes): show every 2 minutes
      return { tickCount: Math.min(11, Math.max(5, Math.floor(durationSeconds / 120) + 1)), labelStepSeconds: 120 }
    } else {
      // Long duration (> 20 minutes): show every 5 minutes
      return { tickCount: Math.min(15, Math.max(5, Math.floor(durationSeconds / 300) + 1)), labelStepSeconds: 300 }
    }
  }
  
  const timeTickConfig = getTimeTickConfig(maxTimeSeconds)
  
  const config = useMemo(() => ({
    radius: 75 * scaleFactor,
    innerRadius: 55 * scaleFactor,
    centerX: size / 2,
    centerY: size / 2,
    startAngle: 225, // Degrees (bottom-left)
    endAngle: -45,   // Degrees (bottom-right)
    sweepAngle: 270, // Total sweep angle
    maxPressure: MAX_PRESSURE,
    maxTime: safeMaxTime, // Keep in minutes for calculations
    maxTimeSeconds: maxTimeSeconds, // In seconds for display
    timeTickCount: timeTickConfig.tickCount,
    pressureTickCount: 6, // 0, 100, 200, 300, 400, 500
    timeLabelStepSeconds: timeTickConfig.labelStepSeconds, // Label step in seconds
    pressureLabelStep: 100,
  }), [size, scaleFactor, safeMaxTime, maxTimeSeconds, timeTickConfig])

  // Helper function - standalone to avoid circular dependency
  const polarToCartesian = useMemo(() => {
    return (centerX: number, centerY: number, radius: number, angleInDegrees: number) => {
      const angleInRadians = (angleInDegrees - 90) * Math.PI / 180.0
      return {
        x: centerX + (radius * Math.cos(angleInRadians)),
        y: centerY + (radius * Math.sin(angleInRadians))
      }
    }
  }, [])

  // Helper functions - wrapped in useMemo
  const helpers = useMemo(() => ({
    // Create SVG arc path
    describeArc: (x: number, y: number, radius: number, startAngle: number, endAngle: number) => {
      // Ensure angles are valid numbers
      if (isNaN(startAngle) || isNaN(endAngle) || !isFinite(startAngle) || !isFinite(endAngle)) {
        return "M 0 0" // Return a minimal valid path if angles are invalid
      }
      
      // Normalize angles to ensure proper arc rendering
      // If start and end are the same or very close, add a small offset to make it visible
      let normalizedEndAngle = endAngle
      if (Math.abs(endAngle - startAngle) < 0.1) {
        // If angles are too close, ensure at least a small visible arc
        normalizedEndAngle = startAngle + 0.5
      }
      
      const start = polarToCartesian(x, y, radius, normalizedEndAngle)
      const end = polarToCartesian(x, y, radius, startAngle)
      
      // Ensure coordinates are valid
      if (isNaN(start.x) || isNaN(start.y) || isNaN(end.x) || isNaN(end.y)) {
        return "M 0 0"
      }
      
      const angleDiff = normalizedEndAngle - startAngle
      const largeArcFlag = angleDiff <= 180 && angleDiff >= -180 ? "0" : "1"

      return [
        "M", start.x, start.y,
        "A", radius, radius, 0, largeArcFlag, 0, end.x, end.y
      ].join(" ")
    }
  }), [polarToCartesian])

  // Calculate progress values and angles
  const progressData = useMemo(() => {
    // Time calculation: currentTime is in minutes, convert to seconds for arc calculation
    // Use loaded reference test time (maxTimeSeconds) for scaling
    const currentTimeSeconds = currentTime * 60 // Convert minutes to seconds
    const timePercentage = config.maxTimeSeconds > 0 
      ? Math.min(1, Math.max(0, currentTimeSeconds / config.maxTimeSeconds))
      : 0
    
    // Pressure calculation: currentPressure is in mbar
    // Scale based on targetPressure relative to maxPressure, using loaded reference test time
    const pressurePercentage = config.maxPressure > 0
      ? Math.min(1, Math.max(0, currentPressure / config.maxPressure))
      : 0
    
    // Calculate target marker positions based on loaded reference/test time
    const targetTimeSeconds = targetTime * 60 // Convert minutes to seconds
    const targetTimePercentage = config.maxTimeSeconds > 0
      ? Math.min(1, Math.max(0, targetTimeSeconds / config.maxTimeSeconds))
      : 0
    // Pressure markers scaled according to loaded reference test time
    const targetPressurePercentage = config.maxPressure > 0
      ? Math.min(1, Math.max(0, targetPressure / config.maxPressure))
      : 0
    const thresholdPercentage = config.maxPressure > 0
      ? Math.min(1, Math.max(0, thresholdPressure / config.maxPressure))
      : 0

    const timeAngle = config.startAngle + (config.sweepAngle * timePercentage)
    const pressureAngle = config.startAngle + (config.sweepAngle * pressurePercentage)
    const targetTimeAngle = config.startAngle + (config.sweepAngle * targetTimePercentage)
    const targetPressureAngle = config.startAngle + (config.sweepAngle * targetPressurePercentage)
    const thresholdAngle = config.startAngle + (config.sweepAngle * thresholdPercentage)

    return {
      timePercentage,
      pressurePercentage,
      timeAngle,
      pressureAngle,
      targetTimeAngle,
      targetPressureAngle,
      thresholdAngle,
      timeIndicatorPos: polarToCartesian(
        config.centerX,
        config.centerY,
        config.radius,
        timeAngle
      ),
      pressureIndicatorPos: polarToCartesian(
        config.centerX,
        config.centerY,
        config.innerRadius,
        pressureAngle
      ),
      targetTimePos: polarToCartesian(
        config.centerX,
        config.centerY,
        config.radius,
        targetTimeAngle
      ),
      targetPressurePos: polarToCartesian(
        config.centerX,
        config.centerY,
        config.innerRadius,
        targetPressureAngle
      ),
      thresholdPos: polarToCartesian(
        config.centerX,
        config.centerY,
        config.innerRadius,
        thresholdAngle
      )
    }
  }, [currentTime, currentPressure, targetTime, targetPressure, thresholdPressure, config, polarToCartesian])

  // Generate background and progress arcs
  const arcPaths = useMemo(() => ({
    timeArcBackground: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.radius,
      config.startAngle,
      config.startAngle + config.sweepAngle
    ),
    pressureArcBackground: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.innerRadius,
      config.startAngle,
      config.startAngle + config.sweepAngle
    ),
    timeArcProgress: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.radius,
      config.startAngle,
      progressData.timeAngle
    ),
    pressureArcProgress: helpers.describeArc(
      config.centerX,
      config.centerY,
      config.innerRadius,
      config.startAngle,
      progressData.pressureAngle
    )
  }), [config, helpers, progressData.timeAngle, progressData.pressureAngle])

  // Create tick marks and labels
  const renderTicks = useMemo(() => {
    const createTicks = (radius: number, isTime: boolean): JSX.Element[] => {
      const ticks: JSX.Element[] = []
      // For time, use seconds from loaded test time; for pressure, use maxPressure
      const max = isTime ? config.maxTimeSeconds : config.maxPressure
      const tickCount = isTime ? config.timeTickCount : config.pressureTickCount
      // For time, use labelStepSeconds; for pressure, use pressureLabelStep
      const labelStep = isTime ? config.timeLabelStepSeconds : config.pressureLabelStep
      
      // Guard against invalid values
      if (!max || max <= 0 || !tickCount || tickCount <= 0 || !labelStep || labelStep <= 0) {
        return ticks
      }
      
      // Generate all tick positions
      const tickValueStep = max / tickCount
      const majorTickValues = new Set<number>()
      
      // For time ticks, add major values at labelStep intervals
      if (isTime) {
        for (let val = 0; val <= max; val += labelStep) {
          majorTickValues.add(Math.round(val))
        }
        // Always include start (0) and end (max)
        majorTickValues.add(0)
        majorTickValues.add(Math.round(max))
      }

      for (let i = 0; i <= tickCount; i++) {
        const value = tickValueStep * i
        const roundedValue = Math.round(value)
        const angle = config.startAngle + (config.sweepAngle * (i / tickCount))
        
        // Determine if this is a major tick (with label)
        let isMajor = false
        if (isTime) {
          // Check if this value is close to a major tick value
          isMajor = majorTickValues.has(roundedValue) || 
                   Array.from(majorTickValues).some(majorVal => Math.abs(roundedValue - majorVal) < 1) ||
                   i === 0 || 
                   i === tickCount ||
                   Math.abs(roundedValue - max) < 1
        } else {
          // For pressure, check if value is a multiple of labelStep
          isMajor = Math.abs(value % labelStep) < 0.01 || i === 0 || i === tickCount
        }

        const outerPoint = polarToCartesian(
          config.centerX,
          config.centerY,
          radius + (isTime ? 5 : 0) * scaleFactor,
          angle
        )

        const innerPoint = polarToCartesian(
          config.centerX,
          config.centerY,
          radius - (isMajor ? 12 : 8) * scaleFactor,
          angle
        )

        ticks.push(
          <line
            key={`${isTime ? 'time' : 'pressure'}-tick-${i}`}
            x1={innerPoint.x}
            y1={innerPoint.y}
            x2={outerPoint.x}
            y2={outerPoint.y}
            stroke={failed ? colors.error : (isTime ? "#4CAF50" : "#2196F3")}
            strokeWidth={isMajor ? 2 : 1}
            opacity={isMajor ? 1 : 0.7}
          />
        )

        if (isMajor) {
          const labelRadius = isTime 
            ? radius + 25 * scaleFactor
            : radius - 18 * scaleFactor

          const labelPoint = polarToCartesian(
            config.centerX,
            config.centerY,
            labelRadius,
            angle
          )

          // Use the rounded value for display
          const displayValue = isTime ? roundedValue : value

          ticks.push(
            <text
              key={`${isTime ? 'time' : 'pressure'}-label-${i}`}
              x={labelPoint.x}
              y={labelPoint.y}
              fill={failed ? colors.error : (isTime ? "#4CAF50" : "#2196F3")}
              fontSize={10 * scaleFactor}
              fontWeight="600"
              fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
              textAnchor="middle"
              dominantBaseline="middle"
            >
              {isNaN(displayValue) 
                ? '0' 
                : isTime 
                  ? (() => {
                      const seconds = Math.floor(displayValue)
                      if (seconds >= 60) {
                        const minutes = Math.floor(seconds / 60)
                        const remainingSeconds = seconds % 60
                        return remainingSeconds > 0 
                          ? `${minutes}m${remainingSeconds}s`  // Show as "1m30s"
                          : `${minutes}m`  // Show as "2m" if no remaining seconds
                      } else {
                        return `${seconds}s`  // Show seconds if less than 60
                      }
                    })()
                  : displayValue.toFixed(0)         // Pressure without unit (mbar is shown elsewhere)
              }
            </text>
          )
        }
      }

      return ticks
    }

    return {
      timeTicks: createTicks(config.radius, true),
      pressureTicks: createTicks(config.innerRadius, false)
    }
  }, [config, polarToCartesian, failed, scaleFactor])

  // Determine colors based on warnings and state
  const timeColor = timeWarning ? "#FF9800" : "#4CAF50"
  const pressureColor = failed 
    ? colors.error 
    : criticalPressure 
      ? "#F44336" 
      : pressureWarning 
        ? "#FF9800" 
        : "#2196F3"

  // Tolerance zone arc
  const toleranceArc = useMemo(() => {
    if (failed || !enabled || tolerance <= 0) return null

    const toleranceStart = Math.max(0, targetPressure - tolerance)
    const toleranceEnd = Math.min(MAX_PRESSURE, targetPressure + tolerance)
    const toleranceStartPercentage = toleranceStart / config.maxPressure
    const toleranceEndPercentage = toleranceEnd / config.maxPressure
    
    const toleranceStartAngle = config.startAngle + (config.sweepAngle * toleranceStartPercentage)
    const toleranceEndAngle = config.startAngle + (config.sweepAngle * toleranceEndPercentage)

    return helpers.describeArc(
      config.centerX,
      config.centerY,
      config.innerRadius,
      toleranceStartAngle,
      toleranceEndAngle
    )
  }, [targetPressure, tolerance, config, helpers, failed, enabled])

  // SVG defs for filters and gradients
  const svgDefs = useMemo(() => (
    <defs>
      <filter id={`shadow-${chamberIndex}`} x="-20%" y="-20%" width="140%" height="140%">
        <feDropShadow dx="0" dy="3" stdDeviation="5" floodColor="rgba(0, 0, 0, 0.15)" />
      </filter>

      <filter id={`glow-green-${chamberIndex}`}>
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feFlood floodColor={timeColor} floodOpacity="0.8" result="glow" />
        <feComposite in="glow" in2="blur" operator="in" result="coloredBlur" />
        <feMerge>
          <feMergeNode in="coloredBlur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <filter id={`glow-blue-${chamberIndex}`}>
        <feGaussianBlur stdDeviation="3" result="blur" />
        <feFlood floodColor={pressureColor} floodOpacity="0.8" result="glow" />
        <feComposite in="glow" in2="blur" operator="in" result="coloredBlur" />
        <feMerge>
          <feMergeNode in="coloredBlur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <filter id={`pulse-${chamberIndex}`}>
        <feGaussianBlur stdDeviation="4" result="blur" />
        <feFlood floodColor="#FF5722" floodOpacity="0.9" result="glow" />
        <feComposite in="glow" in2="blur" operator="in" result="coloredBlur" />
        <feMerge>
          <feMergeNode in="coloredBlur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      <linearGradient id={`timeGradient-${chamberIndex}`} gradientTransform="rotate(90)">
        <stop offset="0%" stopColor={timeWarning ? "#FF9800" : "#43A047"} stopOpacity="0.95" />
        <stop offset="100%" stopColor={timeWarning ? "#FFB74D" : "#8BC34A"} stopOpacity="0.95" />
      </linearGradient>

      <linearGradient id={`pressureGradient-${chamberIndex}`} gradientTransform="rotate(90)">
        <stop offset="0%" stopColor={criticalPressure ? "#D32F2F" : (pressureWarning ? "#F57C00" : "#1565C0")} stopOpacity="0.95" />
        <stop offset="100%" stopColor={criticalPressure ? "#F44336" : (pressureWarning ? "#FF9800" : "#42A5F5")} stopOpacity="0.95" />
      </linearGradient>
      
      <pattern id={`subtlePattern-${chamberIndex}`} patternUnits="userSpaceOnUse" width="100" height="100" patternTransform="scale(0.5)">
        <rect width="100" height="100" fill="#FFFFFF"/>
        <circle cx="50" cy="50" r="40" fill="#F9F9F9"/>
      </pattern>
    </defs>
  ), [chamberIndex, timeColor, pressureColor, timeWarning, criticalPressure, pressureWarning])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', width: '100%' }}>
      {/* Chamber Label */}
      <div style={{
        fontSize: `${12 * scaleFactor}px`,
        fontWeight: 'bold',
        color: colors.text,
        marginBottom: '5px',
        fontFamily: "'Roboto', 'Segoe UI', Arial, sans-serif"
      }}>
        Chamber {chamberIndex + 1}
      </div>

      <div style={{ position: 'relative' }}>
        <svg 
          width="100%" 
          height="100%" 
          viewBox={`0 0 ${size} ${size}`}
          style={{ 
            maxWidth: `${size}px`, 
            maxHeight: `${size}px`,
            transition: `all ${animationDuration}ms ease-in-out`
          }}
          aria-label={`Chamber ${chamberIndex + 1} gauge showing ${currentTime.toFixed(1)} minutes and ${currentPressure.toFixed(0)} mbar`}
          role="img"
        >
          {svgDefs}

          {/* Outer container circle with shadow and subtle texture */}
          <circle
            cx={config.centerX}
            cy={config.centerY}
            r={config.radius + 15 * scaleFactor}
            fill={failed ? "#FFEBEE" : (!enabled ? "#F5F5F5" : `url(#subtlePattern-${chamberIndex})`)}
            stroke={failed ? colors.error : (!enabled ? colors.border : "#E0E0E0")}
            strokeWidth={failed ? 3 : 2}
            filter={`url(#shadow-${chamberIndex})`}
          />

          {/* Disabled state text */}
          {!enabled && (
            <text
              x={config.centerX}
              y={config.centerY}
              fill={colors.textSecondary}
              fontSize={14 * scaleFactor}
              fontWeight="bold"
              textAnchor="middle"
              dominantBaseline="middle"
              fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
            >
              Disabled
            </text>
          )}

          {/* Failed state text */}
          {failed && enabled && (
            <text
              x={config.centerX}
              y={config.centerY - 25 * scaleFactor}
              fill={colors.error}
              fontSize={12 * scaleFactor}
              fontWeight="bold"
              textAnchor="middle"
              dominantBaseline="middle"
              fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
            >
              FAILED
            </text>
          )}

          {/* Background arcs */}
          <path
            d={arcPaths.timeArcBackground}
            fill="none"
            stroke="#E8F5E9"
            strokeWidth={config.radius * 0.15}
            strokeLinecap="round"
          />

          <path
            d={arcPaths.pressureArcBackground}
            fill="none"
            stroke={failed ? colors.error : "#E3F2FD"}
            strokeWidth={config.innerRadius * 0.15}
            strokeLinecap="round"
          />

          {/* Tolerance zone background (light green) */}
          {toleranceArc && (
            <path
              d={toleranceArc}
              fill="none"
              stroke="#E8F5E9"
              strokeWidth={config.innerRadius * 0.2}
              strokeLinecap="round"
              opacity="0.6"
            />
          )}

          {/* Target markers */}
          {showWarnings && !failed && enabled && (
            <>
              {/* Time target marker */}
              <circle
                cx={progressData.targetTimePos.x}
                cy={progressData.targetTimePos.y}
                r={5 * scaleFactor}
                fill="none"
                stroke="#4CAF50"
                strokeWidth={2 * scaleFactor}
                strokeDasharray="3 2"
                opacity="0.8"
              />
              
              {/* Pressure target marker */}
              <circle
                cx={progressData.targetPressurePos.x}
                cy={progressData.targetPressurePos.y}
                r={5 * scaleFactor}
                fill="none"
                stroke="#2196F3"
                strokeWidth={2 * scaleFactor}
                strokeDasharray="3 2"
                opacity="0.8"
              />
            </>
          )}

          {/* Threshold marker (red circle) */}
          {!failed && enabled && (
            <circle
              cx={progressData.thresholdPos.x}
              cy={progressData.thresholdPos.y}
              r={5 * scaleFactor}
              fill="none"
              stroke={colors.error}
              strokeWidth={2 * scaleFactor}
              strokeDasharray="3 2"
              opacity="0.8"
            />
          )}

          {/* Tick marks */}
          {renderTicks.timeTicks}
          {renderTicks.pressureTicks}

          {/* Progress arcs with gradients */}
          {enabled && (
            <>
              {/* Time progress arc */}
              {!isNaN(progressData.timePercentage) && progressData.timePercentage >= 0 && progressData.timeAngle !== config.startAngle && (
                <path
                  d={arcPaths.timeArcProgress}
                  fill="none"
                  stroke={`url(#timeGradient-${chamberIndex})`}
                  strokeWidth={Math.max(8, config.radius * 0.15)}
                  strokeLinecap="round"
                  opacity={progressData.timePercentage > 0 ? 1 : 0.5}
                  style={{ 
                    transition: `d ${animationDuration}ms ease-in-out, opacity ${animationDuration}ms ease-in-out`
                  }}
                />
              )}
              
              {/* Pressure progress arc */}
              {!isNaN(progressData.pressurePercentage) && progressData.pressurePercentage >= 0 && progressData.pressureAngle !== config.startAngle && (
                <path
                  d={arcPaths.pressureArcProgress}
                  fill="none"
                  stroke={`url(#pressureGradient-${chamberIndex})`}
                  strokeWidth={Math.max(8, config.innerRadius * 0.15)}
                  strokeLinecap="round"
                  opacity={progressData.pressurePercentage > 0 ? 1 : 0.5}
                  style={{ 
                    transition: `d ${animationDuration}ms ease-in-out, opacity ${animationDuration}ms ease-in-out`
                  }}
                />
              )}
            </>
          )}

          {/* Moving indicators with glow effect */}
          {enabled && !isNaN(progressData.timePercentage) && progressData.timePercentage > 0 && (
            <>
              <circle
                cx={progressData.timeIndicatorPos.x}
                cy={progressData.timeIndicatorPos.y}
                r={8 * scaleFactor}
                fill={timeColor}
                opacity="0.3"
              />
              <circle
                cx={progressData.timeIndicatorPos.x}
                cy={progressData.timeIndicatorPos.y}
                r={6 * scaleFactor}
                fill={timeColor}
                filter={timeWarning ? `url(#pulse-${chamberIndex})` : `url(#glow-green-${chamberIndex})`}
              >
                {timeWarning && (
                  <animate
                    attributeName="r"
                    values={`${6 * scaleFactor};${8 * scaleFactor};${6 * scaleFactor}`}
                    dur="1s"
                    repeatCount="indefinite"
                  />
                )}
              </circle>
            </>
          )}

          {enabled && !isNaN(progressData.pressurePercentage) && progressData.pressurePercentage > 0 && (
            <>
              <circle
                cx={progressData.pressureIndicatorPos.x}
                cy={progressData.pressureIndicatorPos.y}
                r={8 * scaleFactor}
                fill={pressureColor}
                opacity="0.3"
              />
              <circle
                cx={progressData.pressureIndicatorPos.x}
                cy={progressData.pressureIndicatorPos.y}
                r={6 * scaleFactor}
                fill={pressureColor}
                filter={(criticalPressure || pressureWarning) ? `url(#pulse-${chamberIndex})` : `url(#glow-blue-${chamberIndex})`}
              >
                {(criticalPressure || pressureWarning) && (
                  <animate
                    attributeName="r"
                    values={`${6 * scaleFactor};${8 * scaleFactor};${6 * scaleFactor}`}
                    dur="0.8s"
                    repeatCount="indefinite"
                  />
                )}
              </circle>
            </>
          )}

          {/* Enhanced central display panel */}
          {enabled && (
            <>
              <rect
                x={config.centerX - 42 * scaleFactor}
                y={config.centerY - 32 * scaleFactor}
                width={84 * scaleFactor}
                height={64 * scaleFactor}
                rx={7 * scaleFactor}
                ry={7 * scaleFactor}
                fill="none"
                stroke={(timeWarning || pressureWarning || criticalPressure || failed) ? "#FF9800" : "#E0E0E0"}
                strokeWidth={(timeWarning || pressureWarning || criticalPressure || failed) ? 3 * scaleFactor : 2 * scaleFactor}
                opacity="0.5"
              />
              
              <rect
                x={config.centerX - 40 * scaleFactor}
                y={config.centerY - 30 * scaleFactor}
                width={80 * scaleFactor}
                height={60 * scaleFactor}
                rx={6 * scaleFactor}
                ry={6 * scaleFactor}
                fill="white"
                stroke={(timeWarning || pressureWarning || criticalPressure || failed) ? "#FF9800" : "#BDBDBD"}
                strokeWidth={2 * scaleFactor}
                filter={`url(#shadow-${chamberIndex})`}
              />
              
              {/* Divider line */}
              <line
                x1={config.centerX - 32 * scaleFactor}
                y1={config.centerY}
                x2={config.centerX + 32 * scaleFactor}
                y2={config.centerY}
                stroke="#E0E0E0"
                strokeWidth={1.5 * scaleFactor}
                strokeDasharray={`${4 * scaleFactor} ${4 * scaleFactor}`}
              />

              {/* Warning icons */}
              {timeWarning && (
                <text
                  x={config.centerX - 35 * scaleFactor}
                  y={config.centerY - 12 * scaleFactor}
                  fill="#FF9800"
                  fontSize={12 * scaleFactor}
                  fontWeight="bold"
                >
                  ⚠
                </text>
              )}

              {(pressureWarning || criticalPressure) && (
                <text
                  x={config.centerX - 35 * scaleFactor}
                  y={config.centerY + 18 * scaleFactor}
                  fill={criticalPressure ? "#F44336" : "#FF9800"}
                  fontSize={12 * scaleFactor}
                  fontWeight="bold"
                >
                  ⚠
                </text>
              )}

              {/* Current time value */}
              <text
                x={config.centerX}
                y={config.centerY - 8 * scaleFactor}
                fill={timeColor}
                fontSize={18 * scaleFactor}
                fontWeight="bold"
                textAnchor="middle"
                dominantBaseline="middle"
                fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
              >
                {currentTime.toFixed(1)}
              </text>
              <text
                x={config.centerX}
                y={config.centerY + 2 * scaleFactor}
                fill={timeWarning ? "#FFB74D" : "#66BB6A"}
                fontSize={9 * scaleFactor}
                fontWeight="600"
                textAnchor="middle"
                dominantBaseline="middle"
                fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
              >
                min
              </text>

              {/* Current pressure value */}
              <text
                x={config.centerX}
                y={config.centerY + 16 * scaleFactor}
                fill={pressureColor}
                fontSize={18 * scaleFactor}
                fontWeight="bold"
                textAnchor="middle"
                dominantBaseline="middle"
                fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
              >
                {Math.round(currentPressure)}
              </text>
              <text
                x={config.centerX}
                y={config.centerY + 26 * scaleFactor}
                fill={criticalPressure ? "#EF5350" : (pressureWarning ? "#FFB74D" : "#42A5F5")}
                fontSize={9 * scaleFactor}
                fontWeight="600"
                textAnchor="middle"
                dominantBaseline="middle"
                fontFamily="'Roboto', 'Segoe UI', Arial, sans-serif"
              >
                mbar
              </text>
            </>
          )}
        </svg>

        {/* Warning messages below gauge */}
        {showWarnings && (timeWarning || pressureWarning || criticalPressure) && enabled && (
          <div style={{
            marginTop: '8px',
            padding: '8px',
            borderRadius: '6px',
            backgroundColor: criticalPressure ? '#FFEBEE' : '#FFF3E0',
            border: `2px solid ${criticalPressure ? '#F44336' : '#FF9800'}`,
            maxWidth: `${size}px`,
            fontSize: `${10 * scaleFactor}px`,
          }}>
            {timeWarning && (
              <div style={{ 
                fontSize: `${10 * scaleFactor}px`, 
                color: '#E65100', 
                fontWeight: '600',
                marginBottom: pressureWarning || criticalPressure ? '4px' : '0'
              }}>
                ⚠ Time: {currentTime.toFixed(1)}/{targetTime} min
              </div>
            )}
            {pressureWarning && !criticalPressure && (
              <div style={{ fontSize: `${10 * scaleFactor}px`, color: '#E65100', fontWeight: '600' }}>
                ⚠ Pressure: {currentPressure.toFixed(0)}/{targetPressure.toFixed(0)} mbar
              </div>
            )}
            {criticalPressure && (
              <div style={{ fontSize: `${10 * scaleFactor}px`, color: '#C62828', fontWeight: 'bold' }}>
                🔴 CRITICAL: {currentPressure.toFixed(0)}/{MAX_PRESSURE} mbar
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
