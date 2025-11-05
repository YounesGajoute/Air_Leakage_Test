export type TestMode = 'manual' | 'reference' | 'sequential'

export type TestState = 
  | 'IDLE'
  | 'FILLING'
  | 'REGULATING'
  | 'STABILIZING'
  | 'TESTING'
  | 'EMPTYING'
  | 'COMPLETE'
  | 'ERROR'

export type ChamberPhase = 
  | 'IDLE'
  | 'FILLING'
  | 'REGULATING'
  | 'STABILIZING'
  | 'TESTING'
  | 'EMPTYING'
  | 'COMPLETE'

export interface ChamberState {
  chamber: number
  enabled: boolean
  pressure_target: number
  pressure_threshold: number
  pressure_tolerance: number
  current_pressure: number
  phase: ChamberPhase
  result: boolean | null
}

export interface TestStatus {
  test_running: boolean
  test_state?: TestState
  test_mode?: TestMode
  current_reference?: string | null
  current_pressure?: number[]
  time_remaining?: number
  elapsed_time?: number
  chambers?: ChamberState[]
  statusMessage?: string
}

export interface TestStartRequest {
  mode: TestMode
  barcode?: string
  reference_id?: string
  counter?: number
  operator_id: string
  operator_username: string
}

export interface TestStartResponse {
  status: string
  test_id: string
  test_state: TestState
  message: string
  estimated_duration?: number
}

