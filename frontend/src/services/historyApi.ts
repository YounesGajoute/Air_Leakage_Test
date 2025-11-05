/**
 * History API Service
 * 
 * API client functions for test history endpoints
 */

import apiClient from './api'

export interface TestRecord {
  id: number
  timestamp: string
  operator_id: string
  operator_name: string
  reference: string
  barcode: string
  counter?: number
  test_mode: string
  test_duration: number
  overall_result: boolean
  chambers: Array<{
    chamber: number
    enabled: boolean
    pressure_target: number
    final_pressure: number
    result: boolean
  }>
}

export interface HistoryFilters {
  limit?: number
  offset?: number
  start_date?: string
  end_date?: string
  reference_id?: string
  operator_id?: string
  result?: 'PASS' | 'FAIL'
}

export interface HistoryResponse {
  status: string
  tests: TestRecord[]
  total: number
  limit: number
  offset: number
}

export const historyApi = {
  /**
   * Get test history
   */
  getTestHistory: async (filters?: HistoryFilters): Promise<HistoryResponse> => {
    const params = new URLSearchParams()
    if (filters?.limit) params.append('limit', filters.limit.toString())
    if (filters?.offset) params.append('offset', filters.offset.toString())
    if (filters?.start_date) params.append('start_date', filters.start_date)
    if (filters?.end_date) params.append('end_date', filters.end_date)
    if (filters?.reference_id) params.append('reference_id', filters.reference_id)
    if (filters?.operator_id) params.append('operator_id', filters.operator_id)
    if (filters?.result) params.append('result', filters.result)

    const queryString = params.toString()
    const endpoint = `/api/history/tests${queryString ? `?${queryString}` : ''}`
    
    return apiClient.get<HistoryResponse>(endpoint)
  },

  /**
   * Get test details
   */
  getTestDetails: async (testId: string): Promise<TestRecord> => {
    const response = await apiClient.get<{ status: string; test: TestRecord }>(
      `/api/history/tests/${testId}`
    )
    return response.test
  },

  /**
   * Export history to CSV
   */
  exportToCSV: async (filters?: HistoryFilters): Promise<Blob> => {
    const params = new URLSearchParams()
    if (filters?.start_date) params.append('start_date', filters.start_date)
    if (filters?.end_date) params.append('end_date', filters.end_date)
    if (filters?.reference_id) params.append('reference_id', filters.reference_id)

    const queryString = params.toString()
    const endpoint = `/api/history/export/csv${queryString ? `?${queryString}` : ''}`
    
    const response = await fetch(`${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}${endpoint}`, {
      headers: {
        'Authorization': `Bearer ${localStorage.getItem('auth_token')}`,
      },
    })

    if (!response.ok) {
      throw new Error('Failed to export CSV')
    }

    return response.blob()
  },

  /**
   * Export test to PDF
   */
  exportToPDF: async (testId: string): Promise<Blob> => {
    const response = await fetch(
      `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/api/history/export/pdf/${testId}`,
      {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('auth_token')}`,
        },
      }
    )

    if (!response.ok) {
      throw new Error('Failed to export PDF')
    }

    return response.blob()
  },

}

