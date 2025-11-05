/**
 * Reference API Service
 */
import apiClient from './api'
import type { Reference, ReferenceCreateRequest } from '../types/reference.types'

export const referenceApi = {
  async getAllReferences(): Promise<Reference[]> {
    try {
      const response = await apiClient.get<{ status: string; references: Reference[] }>('/api/refs')
      return response.references || []
    } catch (error) {
      console.error('Error loading references:', error)
      return []
    }
  },

  async getReference(referenceId: string): Promise<Reference | null> {
    try {
      const response = await apiClient.get<{ status: string; reference: Reference }>(`/api/refs/${referenceId}`)
      return response.reference || null
    } catch (error) {
      console.error('Error loading reference:', error)
      return null
    }
  },

  async createReference(referenceData: ReferenceCreateRequest): Promise<Reference> {
    try {
      const response = await apiClient.post<{ status: string; reference: Reference }>('/api/refs', referenceData)
      return response.reference
    } catch (error) {
      console.error('Error creating reference:', error)
      throw error
    }
  },

  async updateReference(referenceId: string, referenceData: ReferenceCreateRequest): Promise<Reference> {
    try {
      const response = await apiClient.put<{ status: string; reference: Reference }>(`/api/refs/${referenceId}`, referenceData)
      return response.reference
    } catch (error) {
      console.error('Error updating reference:', error)
      throw error
    }
  },
}

