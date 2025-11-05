/**
 * Centralized test state management utilities
 * Handles state mapping, normalization, and validation
 */
import type { TestState } from '../types/test.types'

/**
 * Maps backend state strings to frontend TestState type
 * Handles various backend state representations and normalizes them
 */
export function mapStateToTestState(state: string): TestState {
  const upperState = state.toUpperCase()
  
  // TestManager states: IDLE, FILLING, REGULATING, STABILIZING, TESTING, EMPTYING, COMPLETE, ERROR, STOPPING, FAILED
  if (upperState === 'IDLE' || upperState === 'INITIALIZING') return 'IDLE'
  if (upperState === 'PRESSURIZING' || upperState === 'FILLING') return 'FILLING'
  if (upperState === 'REGULATING') return 'REGULATING'
  if (upperState === 'STABILIZING' || upperState === 'STABILISING') return 'STABILIZING'
  if (upperState === 'TESTING') return 'TESTING'
  if (upperState === 'DEPRESSURIZING' || upperState === 'EMPTYING') return 'EMPTYING'
  if (upperState === 'COMPLETE' || upperState === 'COMPLETED') return 'COMPLETE'
  if (upperState === 'ERROR' || upperState === 'ABORTED' || upperState === 'FAILED') return 'ERROR'
  if (upperState === 'STOPPING') return 'EMPTYING' // Map STOPPING to EMPTYING for display
  
  // Default: return the state as-is if it's a valid TestState, otherwise IDLE
  return (upperState as TestState) || 'IDLE'
}

/**
 * Validates if a string is a valid TestState
 */
export function isValidTestState(state: string): state is TestState {
  const validStates: TestState[] = [
    'IDLE',
    'FILLING',
    'REGULATING',
    'STABILIZING',
    'TESTING',
    'EMPTYING',
    'COMPLETE',
    'ERROR',
  ]
  return validStates.includes(state as TestState)
}

/**
 * Gets the display name for a test state
 * Returns the state name for non-IDLE states, or a fallback message for IDLE
 */
export function getPhaseDisplayName(testState: TestState, fallbackMessage: string): string {
  if (testState === 'IDLE') {
    return fallbackMessage
  }
  return testState
}

