/**
 * Hardware API Service
 * Handles hardware control and diagnostics endpoints
 */
import { apiClient } from './api'

export interface ValveStates {
  inlet: boolean[]
  outlet: boolean[]
  empty: boolean[]
}

export interface ValveStatusResponse {
  status: string
  valves: ValveStates
}

export interface ValveControlRequest {
  state: boolean
  confirm: boolean
  auto_close_seconds?: number
}

export interface ValveControlResponse {
  status: string
  chamber: number
  valve_type: string
  state: boolean
  message: string
}

export interface PressureReading {
  status: string
  chamber: number
  pressure: number
  offset: number
  raw_pressure: number
  timestamp: string
}

export interface PrinterStatusResponse {
  status: string
  available: boolean
  device_path: string | null
  connected: boolean
}

export interface GPIOReadResponse {
  status: string
  pin: number
  value: boolean
  state: string
}

export interface GPIOSetRequest {
  value: boolean
  confirm: boolean
}

export interface GPIOSetResponse {
  status: string
  pin: number
  value: boolean
  message: string
}

export interface HardwareStatusResponse {
  status: string
  hardware: {
    gpio: {
      available: boolean
      initialized: boolean
      registered_pins_count: number
    }
    pressure_sensor: {
      available: boolean
      channels: number
      initialized: boolean
    }
    valves: {
      available: boolean
      chambers: number
    }
    printer: {
      available: boolean
      device_path: string | null
    }
  }
}

export const hardwareApi = {
  // ==================== Hardware Status ====================
  
  /**
   * Get comprehensive hardware status
   */
  getHardwareStatus: async (): Promise<HardwareStatusResponse> => {
    return await apiClient.get<HardwareStatusResponse>('/api/hardware/status')
  },

  // ==================== Valve Control ====================
  
  /**
   * Get current state of all valves
   */
  getValveStatus: async (): Promise<ValveStatusResponse> => {
    return await apiClient.get<ValveStatusResponse>('/api/hardware/valves/status')
  },

  /**
   * Get valve states for specific chamber
   */
  getChamberValveStatus: async (chamber: number): Promise<{ status: string; chamber: number; valves: { inlet: boolean; outlet: boolean; empty: boolean } }> => {
    return await apiClient.get(`/api/hardware/valves/chambers/${chamber}`)
  },

  /**
   * Control inlet valve for a chamber
   */
  controlInletValve: async (chamber: number, state: boolean): Promise<ValveControlResponse> => {
    return await apiClient.post<ValveControlResponse>(
      `/api/hardware/valves/chambers/${chamber}/inlet`,
      { state, confirm: true }
    )
  },

  /**
   * Control outlet valve for a chamber
   */
  controlOutletValve: async (chamber: number, state: boolean): Promise<ValveControlResponse> => {
    return await apiClient.post<ValveControlResponse>(
      `/api/hardware/valves/chambers/${chamber}/outlet`,
      { state, confirm: true }
    )
  },

  /**
   * Control empty valve for a chamber
   */
  controlEmptyValve: async (chamber: number, state: boolean): Promise<ValveControlResponse> => {
    return await apiClient.post<ValveControlResponse>(
      `/api/hardware/valves/chambers/${chamber}/empty`,
      { state, confirm: true }
    )
  },

  /**
   * Close all valves for a chamber
   */
  closeChamberValves: async (chamber: number): Promise<{ status: string; chamber: number; message: string }> => {
    return await apiClient.post(`/api/hardware/valves/chambers/${chamber}/close`)
  },

  /**
   * Close all valves in all chambers
   */
  closeAllValves: async (): Promise<{ status: string; message: string }> => {
    return await apiClient.post('/api/hardware/valves/all/close')
  },

  // ==================== Pressure Sensors ====================
  
  /**
   * Get pressure reading for specific chamber
   */
  getChamberPressure: async (chamber: number): Promise<PressureReading> => {
    return await apiClient.get<PressureReading>(`/api/hardware/pressure/chambers/${chamber}`)
  },

  /**
   * Get pressure readings from all channels
   */
  getAllPressureChannels: async (): Promise<{ status: string; channels: any[]; timestamp: string }> => {
    return await apiClient.get('/api/hardware/pressure/channels')
  },

  // ==================== GPIO Control ====================
  
  /**
   * Read GPIO pin state
   */
  readGPIOPin: async (pin: number): Promise<GPIOReadResponse> => {
    return await apiClient.post<GPIOReadResponse>(`/api/hardware/gpio/pins/${pin}/read`)
  },

  /**
   * Set GPIO pin state (for LEDs)
   */
  setGPIOPin: async (pin: number, value: boolean): Promise<GPIOSetResponse> => {
    return await apiClient.post<GPIOSetResponse>(
      `/api/hardware/gpio/pins/${pin}/set`,
      { value, confirm: true }
    )
  },

  /**
   * Get GPIO status
   */
  getGPIOStatus: async (): Promise<{ status: string; initialized: boolean; available: boolean; registered_pins: number[] }> => {
    return await apiClient.get('/api/hardware/gpio/status')
  },

  // ==================== Printer Control ====================
  
  /**
   * Get printer status
   */
  getPrinterStatus: async (): Promise<PrinterStatusResponse> => {
    return await apiClient.get<PrinterStatusResponse>('/api/hardware/printer/status')
  },

  /**
   * Print test page
   */
  printTestPage: async (): Promise<{ status: string; message: string }> => {
    return await apiClient.post('/api/hardware/printer/test')
  },

  /**
   * Get printer device path
   */
  getPrinterDevice: async (): Promise<{ status: string; device_path: string | null; available: boolean }> => {
    return await apiClient.get('/api/hardware/printer/device')
  },
}

