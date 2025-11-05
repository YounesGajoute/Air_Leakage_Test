export interface CounterState {
  current_counter: number
  last_barcode: string | null
  last_reference_id: string | null
  last_scan_time: string | null
  scans_today: number
  reset_count: number
  expected_next: number
}

export interface CounterValidationRequest {
  barcode: string
  user_id: string
  username: string
}

export interface CounterValidationResponse {
  status: string
  valid: boolean
  barcode: string
  reference_id?: string
  counter_value?: number
  message?: string
  error_type?: string
  error_message?: string
  expected_counter?: number
  scanned_counter?: number
  can_override?: boolean
}

export interface OverrideRequest {
  barcode: string
  operator_user_id: string
  operator_username: string
  quality_username: string
  quality_password: string
  reason: string
  comment?: string
}

export interface OverrideResponse {
  status: string
  valid: boolean
  override_applied: boolean
  barcode: string
  reference_id?: string
  counter_value?: number
  message?: string
  override_record?: {
    id: number
    timestamp: string
    quality_user: string
  }
}

