/**
 * Settings Types
 * 
 * Type definitions for all settings-related data structures
 */

// ==================== General Settings ====================

export interface SystemSettings {
  require_login: boolean
  session_timeout: number // seconds
  test_mode: 'manual' | 'reference' | 'sequential'
  test_duration: number // seconds
  calibration_method?: string
  // Sequential mode specific
  enforce_sequential?: boolean
  block_duplicates?: boolean
  auto_reset?: boolean
}

// ==================== Chamber Configuration ====================

export interface ChamberConfiguration {
  chamber: number // 0-2 (0-based index)
  enabled: boolean
  pressure_target: number // mbar
  pressure_threshold: number // mbar
  pressure_tolerance: number // mbar
}

export interface ChamberSettingsResponse {
  status: string
  chambers: ChamberConfiguration[]
}

// ==================== User Management ====================

export type UserRole = 'OPERATOR' | 'MAINTENANCE' | 'ADMIN'

export interface User {
  id: string
  username: string
  id_number: string
  role: UserRole
  is_active: boolean
  created_at: string
  last_login?: string | null
}

export interface CreateUserRequest {
  username: string
  id_number: string
  password: string
  role: UserRole
}

export interface UpdateUserRequest {
  id_number?: string
  role?: UserRole
  is_active?: boolean
  password?: string
}

export interface UsersResponse {
  status: string
  users: User[]
  count: number
}

export interface UserPermissions {
  user_id: string
  tab_access: {
    main: boolean
    reference: boolean
    calibration: boolean
    settings: boolean
    history: boolean
    diagnostics: boolean
  }
  quality_level: number // 0-3
}

// ==================== Test Mode ====================

export type TestMode = 'manual' | 'reference' | 'sequential'

export interface TestModeInfo {
  mode: TestMode
  name: string
  description: string
  enabled: boolean
}

// ==================== Scan Mode ====================

export type ScanMode = 'simple' | 'counter'

export interface CounterStatus {
  current_counter: number
  expected_counter: number
  last_scan: string | null
  status: 'sync' | 'out_of_sync' | 'error'
}

// ==================== Diagnostics ====================

export interface DiagnosticsInfo {
  system: {
    platform: string
    python_version?: string
    uptime: number
  }
  hardware: {
    valves: { [key: number]: boolean }
    pressure_sensors: { [key: number]: number }
    printer: {
      connected: boolean
      name?: string
      status?: string
    }
  }
  database: {
    path: string
    size: number
    last_backup?: string
  }
}

// ==================== Settings API Responses ====================

export interface SettingsResponse<T> {
  status: string
  settings?: T
  message?: string
}

export interface SystemSettingsResponse extends SettingsResponse<SystemSettings> {
  settings: SystemSettings
}

