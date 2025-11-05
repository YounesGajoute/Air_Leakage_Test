/**
 * Settings API Service
 * 
 * API client functions for all settings endpoints
 */

import apiClient from './api'
import type {
  SystemSettings,
  SystemSettingsResponse,
  ChamberConfiguration,
  ChamberSettingsResponse,
  User,
  UsersResponse,
  CreateUserRequest,
  UpdateUserRequest,
  DiagnosticsInfo,
} from '../types/settings.types'

export const settingsApi = {
  // ==================== System Settings ====================
  
  /**
   * Get system settings
   */
  getSystemSettings: async (): Promise<SystemSettings> => {
    const response = await apiClient.get<SystemSettingsResponse>('/api/settings/system')
    return response.settings || {} as SystemSettings
  },

  /**
   * Update system settings
   */
  updateSystemSettings: async (settings: Partial<SystemSettings>): Promise<void> => {
    await apiClient.put('/api/settings/system', settings)
  },

  // ==================== Chamber Settings ====================
  
  /**
   * Get chamber configurations
   */
  getChamberSettings: async (): Promise<ChamberConfiguration[]> => {
    const response = await apiClient.get<ChamberSettingsResponse>('/api/settings/chambers')
    return response.chambers || []
  },

  /**
   * Update chamber configurations
   */
  updateChamberSettings: async (chambers: ChamberConfiguration[]): Promise<void> => {
    await apiClient.post('/api/settings/chambers', { chambers })
  },

  // ==================== User Management ====================
  
  /**
   * Get all users
   */
  getUsers: async (): Promise<User[]> => {
    const response = await apiClient.get<UsersResponse>('/api/settings/users')
    return response.users || []
  },

  /**
   * Create a new user
   */
  createUser: async (user: CreateUserRequest): Promise<string> => {
    const response = await apiClient.post<{ status: string; user_id: string; message?: string }>(
      '/api/settings/users',
      user
    )
    return response.user_id
  },

  /**
   * Update a user
   */
  updateUser: async (userId: string, updates: UpdateUserRequest): Promise<void> => {
    await apiClient.put(`/api/settings/users/${userId}`, updates)
  },

  /**
   * Delete a user
   */
  deleteUser: async (userId: string): Promise<void> => {
    await apiClient.delete(`/api/settings/users/${userId}`)
  },

  // ==================== Diagnostics ====================
  
  /**
   * Get system diagnostics
   */
  getDiagnostics: async (): Promise<DiagnosticsInfo> => {
    const response = await apiClient.get<{ status: string; diagnostics: DiagnosticsInfo }>(
      '/api/settings/diagnostics'
    )
    return response.diagnostics || {} as DiagnosticsInfo
  },

  // ==================== System Time ====================
  
  /**
   * Get current system time
   */
  getSystemTime: async (): Promise<{ status: string; current_time: string; timezone?: string }> => {
    return await apiClient.get<{ status: string; current_time: string; timezone?: string }>('/api/settings/system-time')
  },

  /**
   * Set system date and time
   */
  setSystemTime: async (datetime: string): Promise<{ status: string; message?: string }> => {
    return await apiClient.post<{ status: string; message?: string }>('/api/settings/system-time', { datetime })
  },

  // ==================== User Password Management ====================
  
  /**
   * Change password for current user
   */
  changePassword: async (currentPassword: string, newPassword: string): Promise<void> => {
    await apiClient.post('/api/settings/users/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    })
  },

  // ==================== Role Tab Access Control ====================
  
  /**
   * Get tab access permissions for all roles
   */
  getRoleTabAccess: async (): Promise<Record<string, { level: number; tabs: string[]; available_tabs: string[] }>> => {
    const response = await apiClient.get<{ status: string; roles: Record<string, { level: number; tabs: string[]; available_tabs: string[] }> }>(
      '/api/settings/roles/tab-access'
    )
    return response.roles || {}
  },

  /**
   * Update tab access for a role
   */
  updateRoleTabAccess: async (role: string, tabs: string[]): Promise<void> => {
    await apiClient.put('/api/settings/roles/tab-access', { role, tabs })
  },

  // ==================== Database Management ====================
  
  /**
   * Create a database backup
   */
  backupDatabase: async (): Promise<{ status: string; backup_path?: string; message: string }> => {
    return await apiClient.post<{ status: string; backup_path?: string; message: string }>(
      '/api/settings/database/backup'
    )
  },
}

