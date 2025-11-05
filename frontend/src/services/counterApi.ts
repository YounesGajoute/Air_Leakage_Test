/**
 * Counter API Service
 */
import apiClient from './api'
import type { CounterState, CounterValidationResponse, CounterValidationRequest, OverrideRequest, OverrideResponse } from '../types/counter.types'

export const counterApi = {
  async getCounterStatus(): Promise<CounterState | null> {
    try {
      const response = await apiClient.get<{ status: string } & CounterState>('/api/counter/status')
      return response
    } catch (error) {
      console.error('Error getting counter status:', error)
      return null
    }
  },

  async validateCounter(barcode: string, userId: string, username: string): Promise<CounterValidationResponse> {
    try {
      const request: CounterValidationRequest = {
        barcode,
        user_id: userId,
        username: username,
      }
      const response = await apiClient.post<CounterValidationResponse>('/api/counter/validate', request)
      return response
    } catch (error: any) {
      console.error('Error validating counter:', error)
      return {
        status: 'error',
        valid: false,
        barcode,
        error_message: error.message || 'Failed to validate counter',
      }
    }
  },

  async applyOverride(request: OverrideRequest): Promise<OverrideResponse> {
    try {
      const response = await apiClient.post<OverrideResponse>('/api/counter/override', request)
      return response
    } catch (error: any) {
      console.error('Error applying override:', error)
      return {
        status: 'error',
        valid: false,
        override_applied: false,
        barcode: request.barcode,
        error_message: error.message || 'Failed to apply override',
      }
    }
  },

  async resetCounter(reason: string): Promise<{ status: string; message?: string }> {
    try {
      const response = await apiClient.post<{ status: string; message?: string }>('/api/counter/reset', { reason })
      return response
    } catch (error: any) {
      console.error('Error resetting counter:', error)
      throw error
    }
  },
}

