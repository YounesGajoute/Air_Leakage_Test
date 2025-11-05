/**
 * Barcode API Service
 */
import apiClient from './api'
import type { BarcodeScanResponse, BarcodeScanRequest } from '../types/barcode.types'
import type { TestMode } from '../types/test.types'

export const barcodeApi = {
  async validateBarcode(
    barcode: string,
    testMode: TestMode,
    userId?: string,
    username?: string
  ): Promise<BarcodeScanResponse> {
    try {
      const request: BarcodeScanRequest = {
        barcode,
        test_mode: testMode,
        user_id: userId,
        username: username,
      }
      const response = await apiClient.post<BarcodeScanResponse>('/api/barcode/validate', request)
      return response
    } catch (error: any) {
      console.error('Error validating barcode:', error)
      return {
        status: 'error',
        valid: false,
        barcode,
        error_message: error.message || 'Failed to validate barcode',
      }
    }
  },

  async scanBarcode(
    barcode: string,
    testMode: TestMode,
    userId?: string,
    username?: string
  ): Promise<BarcodeScanResponse> {
    try {
      const request: BarcodeScanRequest = {
        barcode,
        test_mode: testMode,
        user_id: userId,
        username: username,
      }
      const response = await apiClient.post<BarcodeScanResponse>('/api/barcode/scan', request)
      return response
    } catch (error: any) {
      console.error('Error scanning barcode:', error)
      return {
        status: 'error',
        valid: false,
        barcode,
        error_message: error.message || 'Failed to scan barcode',
      }
    }
  },
}

