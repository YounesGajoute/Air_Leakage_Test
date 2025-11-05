/**
 * USB Boot Service
 * 
 * Centralized service for all USB device operations
 * All USB-related APIs are kept in the same place (history API routes)
 * This service provides a clean interface for USB operations
 */

import apiClient from './api'

// ==================== Type Definitions ====================

export interface USBDevice {
  path: string
  label?: string
  filesystem?: string
  available: boolean
  writable: boolean
}

export interface USBStatusResponse {
  status: string
  usb_connected: boolean
  devices: USBDevice[]
  message?: string
}

export interface ExportToUSBRequest {
  start_date?: string
  end_date?: string
  reference_id?: string
  operator_id?: string
  result?: 'PASS' | 'FAIL'
  usb_path?: string
}

export interface ExportToUSBResponse {
  status: string
  success: boolean
  file_path?: string
  message?: string
}

export interface ExportFilters {
  start_date?: string
  end_date?: string
  reference_id?: string
  operator_id?: string
  result?: 'PASS' | 'FAIL'
}

// ==================== USB Boot Service Class ====================

class USBService {
  private checkInterval: NodeJS.Timeout | null = null
  private statusListeners: Array<(status: USBStatusResponse) => void> = []
  private lastStatus: USBStatusResponse | null = null

  /**
   * Initialize USB service
   * Can be called on app startup to begin monitoring USB devices
   */
  initialize() {
    // Initial status check
    this.checkStatus()
  }

  /**
   * Start automatic USB status monitoring
   * @param intervalMs - Interval in milliseconds (default: 5000ms)
   */
  startMonitoring(intervalMs: number = 5000) {
    if (this.checkInterval) {
      this.stopMonitoring()
    }
    
    this.checkInterval = setInterval(() => {
      this.checkStatus()
    }, intervalMs)
  }

  /**
   * Stop automatic USB status monitoring
   */
  stopMonitoring() {
    if (this.checkInterval) {
      clearInterval(this.checkInterval)
      this.checkInterval = null
    }
  }

  /**
   * Subscribe to USB status changes
   * @param callback - Function to call when USB status changes
   * @returns Unsubscribe function
   */
  onStatusChange(callback: (status: USBStatusResponse) => void): () => void {
    this.statusListeners.push(callback)
    
    // Immediately call with current status if available
    if (this.lastStatus) {
      callback(this.lastStatus)
    }
    
    // Return unsubscribe function
    return () => {
      const index = this.statusListeners.indexOf(callback)
      if (index > -1) {
        this.statusListeners.splice(index, 1)
      }
    }
  }

  /**
   * Check USB device status
   * All USB APIs are in history routes: /api/history/usb/*
   */
  async checkStatus(): Promise<USBStatusResponse> {
    try {
      const response = await apiClient.get<USBStatusResponse>('/api/history/usb/status')
      
      // Notify listeners if status changed
      if (!this.lastStatus || 
          this.lastStatus.usb_connected !== response.usb_connected ||
          this.lastStatus.devices.length !== response.devices.length) {
        this.statusListeners.forEach(listener => listener(response))
      }
      
      this.lastStatus = response
      return response
    } catch (error) {
      console.error('Error checking USB status:', error)
      const errorResponse: USBStatusResponse = {
        status: 'error',
        usb_connected: false,
        devices: [],
        message: 'Failed to check USB status'
      }
      return errorResponse
    }
  }

  /**
   * Get current USB status (cached if available)
   */
  getLastStatus(): USBStatusResponse | null {
    return this.lastStatus
  }

  /**
   * Check if USB device is connected
   */
  async isConnected(): Promise<boolean> {
    try {
      const status = await this.checkStatus()
      return status.usb_connected
    } catch (error) {
      return false
    }
  }

  /**
   * Get all available USB devices
   */
  async getDevices(): Promise<USBDevice[]> {
    try {
      const status = await this.checkStatus()
      return status.devices || []
    } catch (error) {
      return []
    }
  }

  /**
   * Get writable USB devices only
   */
  async getWritableDevices(): Promise<USBDevice[]> {
    try {
      const devices = await this.getDevices()
      return devices.filter(device => device.writable && device.available)
    } catch (error) {
      return []
    }
  }

  /**
   * Get first available writable USB device
   */
  async getFirstAvailableDevice(): Promise<USBDevice | null> {
    try {
      const writableDevices = await this.getWritableDevices()
      return writableDevices.length > 0 ? writableDevices[0] : null
    } catch (error) {
      return null
    }
  }

  /**
   * Get USB device path for first available device
   */
  async getFirstAvailablePath(): Promise<string | null> {
    try {
      const device = await this.getFirstAvailableDevice()
      return device ? device.path : null
    } catch (error) {
      return null
    }
  }

  /**
   * Validate USB device path
   */
  async validatePath(usbPath: string): Promise<boolean> {
    try {
      const status = await this.checkStatus()
      const device = status.devices.find(d => d.path === usbPath)
      return device ? device.writable && device.available : false
    } catch (error) {
      return false
    }
  }

  // ==================== Export Operations ====================
  // All export APIs use /api/history/usb/export endpoint

  /**
   * Export test history to USB device
   * @param filters - Export filters (date range, reference, operator, result)
   * @param usbPath - Optional USB path, will auto-detect if not provided
   */
  async exportTestHistory(
    filters?: ExportFilters,
    usbPath?: string
  ): Promise<ExportToUSBResponse> {
    try {
      // Auto-detect USB if path not provided
      let targetPath = usbPath
      if (!targetPath) {
        targetPath = await this.getFirstAvailablePath()
        if (!targetPath) {
          return {
            status: 'error',
            success: false,
            message: 'No USB device detected. Please insert a USB drive.'
          }
        }
      }

      // Validate path if provided
      if (targetPath && !(await this.validatePath(targetPath))) {
        return {
          status: 'error',
          success: false,
          message: `USB path is not accessible or writable: ${targetPath}`
        }
      }

      const request: ExportToUSBRequest = {
        ...filters,
        usb_path: targetPath,
      }

      const response = await apiClient.post<ExportToUSBResponse>(
        '/api/history/usb/export',
        request
      )

      // Refresh status after export
      if (response.success) {
        setTimeout(() => this.checkStatus(), 1000)
      }

      return response
    } catch (error: any) {
      return {
        status: 'error',
        success: false,
        message: error.message || 'Failed to export test history to USB'
      }
    }
  }

  /**
   * Export all test data to USB device
   * @param usbPath - Optional USB path, will auto-detect if not provided
   */
  async exportAllData(usbPath?: string): Promise<ExportToUSBResponse> {
    return this.exportTestHistory({}, usbPath)
  }

  /**
   * Export test history by date range
   */
  async exportByDateRange(
    startDate: string,
    endDate: string,
    usbPath?: string
  ): Promise<ExportToUSBResponse> {
    return this.exportTestHistory(
      {
        start_date: startDate,
        end_date: endDate,
      },
      usbPath
    )
  }

  /**
   * Export test history by reference ID
   */
  async exportByReference(
    referenceId: string,
    usbPath?: string
  ): Promise<ExportToUSBResponse> {
    return this.exportTestHistory(
      {
        reference_id: referenceId,
      },
      usbPath
    )
  }

  /**
   * Export test history by operator ID
   */
  async exportByOperator(
    operatorId: string,
    usbPath?: string
  ): Promise<ExportToUSBResponse> {
    return this.exportTestHistory(
      {
        operator_id: operatorId,
      },
      usbPath
    )
  }

  /**
   * Export test history by result (PASS/FAIL)
   */
  async exportByResult(
    result: 'PASS' | 'FAIL',
    usbPath?: string
  ): Promise<ExportToUSBResponse> {
    return this.exportTestHistory(
      {
        result: result,
      },
      usbPath
    )
  }

  /**
   * Cleanup service
   * Call this when service is no longer needed
   */
  cleanup() {
    this.stopMonitoring()
    this.statusListeners = []
    this.lastStatus = null
  }
}

// ==================== Singleton Instance ====================

// Create and export singleton instance
export const usbService = new USBService()

// Export class for testing or custom instances
export default usbService

// ==================== Convenience Exports ====================

// Export types for use in other modules
export type {
  USBDevice,
  USBStatusResponse,
  ExportToUSBRequest,
  ExportToUSBResponse,
  ExportFilters,
}

