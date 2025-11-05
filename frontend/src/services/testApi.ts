/**
 * Test API Service
 * Handles test-related API calls
 */
import apiClient from './api'
import type { TestStatus, TestStartRequest, TestStartResponse } from '../types/test.types'

export const testApi = {
  async getTestStatus(): Promise<TestStatus | null> {
    try {
      const response = await apiClient.get<{ status: string } & TestStatus>('/api/tests/status')
      return response
    } catch (error) {
      console.error('Error getting test status:', error)
      return null
    }
  },

  async startTest(request: TestStartRequest): Promise<boolean> {
    try {
      const response = await apiClient.post<TestStartResponse>('/api/tests/start', request)
      return response.status === 'success'
    } catch (error) {
      console.error('Error starting test:', error)
      return false
    }
  },

  async stopTest(): Promise<boolean> {
    try {
      const response = await apiClient.post<{ status: string }>('/api/tests/stop', {})
      return response.status === 'success'
    } catch (error) {
      console.error('Error stopping test:', error)
      return false
    }
  },

  async getSystemStatus(): Promise<{ safe: boolean } | null> {
    try {
      const response = await apiClient.get<{ status: string; safe: boolean }>('/api/io/status')
      return { safe: response.safe }
    } catch (error) {
      console.error('Error getting system status:', error)
      return null
    }
  },
}

