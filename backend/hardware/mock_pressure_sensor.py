#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Mock Pressure Sensor for the Multi-Chamber Test application.

This module provides a mock implementation of the PressureSensor class for
development and testing without hardware. It simulates realistic pressure
readings during test cycles with full API compatibility.
"""

import logging
import sys
import time
import random
from typing import List, Optional, Dict, Any

class MockPressureSensor:
    """
    Mock implementation of pressure sensor for development and testing.
    
    Simulates realistic pressure behavior during test cycles:
    - Gradual pressure increase during filling
    - Pressure hold at target
    - Gradual pressure decrease during emptying
    - Random noise to simulate real sensor behavior
    
    Full API compatibility with PressureSensor class.
    """
    
    def __init__(self, address: int = 0x48, bus_num: int = 1):
        """Initialize the MockPressureSensor."""
        self.logger = logging.getLogger('MockPressureSensor')
        self._setup_logger()
        
        # Configuration
        self.address = address
        self.bus_num = bus_num
        
        # Conversion parameters (for API compatibility)
        self.voltage_offset = 0.0
        self.voltage_multiplier = 1.0
        
        # Simulation state
        self.initialized = False
        self.chamber_pressures = [0.0, 0.0, 0.0, 0.0]  # Support 4 channels (0-3)
        self.chamber_targets = [0.0, 0.0, 0.0, 0.0]    # Target pressures
        self.chamber_offsets = [0.0, 0.0, 0.0, 0.0]    # Calibration offsets
        
        # Reference to valve controller and test manager for auto-detection
        self.valve_controller = None
        self.test_manager = None
        
        # Simulation parameters
        self.pressure_rise_rate = 100.0  # mbar per second (increased for faster response)
        self.pressure_fall_rate = 120.0  # mbar per second (increased for faster response)
        self.noise_level = 0.5          # Random noise amplitude
        
        # Error tracking (for API compatibility)
        self.consecutive_errors = [0, 0, 0, 0]
        self.max_consecutive_errors = 5
        self.error_sleep_duration = 2.0
        
        # Kalman filter simulation (simple moving average for mock)
        self.kalman_filters = {}  # Store last filtered values per channel
        self.process_variance = {0: 0.0010, 1: 0.0010, 2: 0.0010, 3: 0.04}
        self.measurement_variance = {0: 3.67, 1: 0.90, 2: 1.91, 3: 4.0}
        
        # Timing
        self.last_update_time = None  # Will be set on first update
        
        self.logger.info("Mock Pressure Sensor initialized (simulation mode)")
    
    def _setup_logger(self):
        """Configure logging."""
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def ensure_initialized(self) -> bool:
        """
        Ensure sensor is initialized.
        
        Returns:
            bool: Always True for mock sensor
        """
        if not self.initialized:
            self.initialized = True
            self.logger.info("Mock pressure sensor initialized")
        return True
    
    def set_conversion_parameters(self, offset: float, multiplier: float):
        """
        Set the voltage to pressure conversion parameters.
        
        Args:
            offset: Voltage offset value
            multiplier: Voltage multiplier value
        """
        self.voltage_offset = offset
        self.voltage_multiplier = multiplier
        self.logger.info(f"Set conversion parameters: offset={offset}, multiplier={multiplier}")
    
    def set_chamber_offset(self, chamber_index: int, offset: float):
        """
        Set calibration offset for a chamber.
        
        Args:
            chamber_index: Chamber index (0-2)
            offset: Offset in mbar
        """
        if not 0 <= chamber_index <= 2:
            self.logger.error(f"Invalid chamber index: {chamber_index}. Must be 0-2.")
            return
        
        self.chamber_offsets[chamber_index] = offset
        self.logger.info(f"Set chamber {chamber_index} offset to {offset:.1f} mbar")
    
    def get_chamber_offset(self, chamber_index: int) -> float:
        """
        Get the calibration offset for a specific chamber.
        
        Args:
            chamber_index: Index of the chamber (0-2)
            
        Returns:
            float: The offset value in mbar
        """
        if not 0 <= chamber_index <= 2:
            self.logger.error(f"Invalid chamber index: {chamber_index}. Must be 0-2.")
            return 0.0
            
        return self.chamber_offsets[chamber_index]
    
    def get_all_chamber_offsets(self) -> List[float]:
        """
        Get all chamber offsets.
        
        Returns:
            List of offset values for chambers 0-2
        """
        return self.chamber_offsets[:3]
    
    def set_all_chamber_offsets(self, offsets: List[float]):
        """
        Set all chamber offsets at once.
        
        Args:
            offsets: List of 3 offset values
        """
        if len(offsets) >= 3:
            for i in range(3):
                self.chamber_offsets[i] = offsets[i]
            self.logger.info(f"Set all chamber offsets: {offsets[:3]}")
        else:
            self.logger.error(f"Invalid offsets list length: {len(offsets)}, expected 3")
    
    def reset_chamber_offsets(self):
        """Reset all chamber offsets to zero."""
        self.chamber_offsets = [0.0, 0.0, 0.0, 0.0]
        self.logger.info("Reset all chamber offsets to zero")
    
    def set_target_pressure(self, chamber_index: int, target: float):
        """
        Set target pressure for simulation.
        
        Args:
            chamber_index: Chamber index (0-3)
            target: Target pressure in mbar
        """
        if 0 <= chamber_index < 4:
            self.chamber_targets[chamber_index] = target
            self.logger.debug(f"Chamber {chamber_index} target set to {target} mbar")
    
    def _update_pressure_simulation(self):
        """Update simulated pressures based on elapsed time and valve states."""
        current_time = time.time()
        
        # Update last_update_time for next iteration
        if self.last_update_time is None:
            self.last_update_time = current_time
        
        # Auto-detect targets from TestManager if available
        self._auto_detect_targets()
        
        # Auto-detect valve states and adjust targets accordingly
        self._auto_detect_valve_states()
        
        # Jump instantly to target for each chamber (based on loaded data)
        for i in range(4):
            target = self.chamber_targets[i]
            # Instantly set pressure to target when data is loaded
            self.chamber_pressures[i] = target
        
        self.last_update_time = current_time
    
    def _auto_detect_targets(self):
        """Auto-detect target pressures from TestManager if available."""
        if self.test_manager:
            try:
                for i in range(3):  # Only chambers 0-2
                    if hasattr(self.test_manager, 'chamber_states') and i < len(self.test_manager.chamber_states):
                        chamber_state = self.test_manager.chamber_states[i]
                        if hasattr(chamber_state, 'pressure_target') and chamber_state.enabled:
                            target = chamber_state.pressure_target
                            # Always sync with TestManager target when data is loaded (for instant jump)
                            # This ensures pressure jumps to target when reference/chamber data is loaded on main page
                            if target > 0 and target != self.chamber_targets[i]:
                                self.chamber_targets[i] = target
                                self.logger.debug(f"Auto-detected chamber {i} target: {target} mbar (from loaded data)")
            except Exception:
                pass  # Silently ignore if TestManager not ready
    
    def _auto_detect_valve_states(self):
        """Auto-detect valve states and adjust targets accordingly."""
        if self.valve_controller:
            try:
                # Get valve states from ValveController
                valve_states = getattr(self.valve_controller, 'valve_states', None)
                if valve_states:
                    for i in range(3):  # Only chambers 0-2
                        inlet_open = valve_states.get('inlet', [False, False, False])[i]
                        outlet_open = valve_states.get('outlet', [False, False, False])[i]
                        empty_open = valve_states.get('empty', [False, False, False])[i]
                        
                        # Adjust target based on valve state
                        if outlet_open or empty_open:
                            # Outlet or empty open → pressure should fall to 0
                            self.chamber_targets[i] = 0.0
                        elif inlet_open:
                            # Inlet open → pressure should rise to target
                            # Always try to get latest target from TestManager when inlet is open
                            target_set = False
                            if self.test_manager:
                                try:
                                    if hasattr(self.test_manager, 'chamber_states') and i < len(self.test_manager.chamber_states):
                                        chamber_state = self.test_manager.chamber_states[i]
                                        if hasattr(chamber_state, 'pressure_target') and chamber_state.enabled:
                                            target = chamber_state.pressure_target
                                            if target > 0:
                                                self.chamber_targets[i] = target
                                                target_set = True
                                except Exception:
                                    pass
                            
                            # If no target from TestManager and current target is 0, keep it at 0
                            # Otherwise keep the existing target (which might have been set manually)
                            if not target_set and self.chamber_targets[i] == 0.0:
                                # No target available, keep at 0
                                pass
                        else:
                            # All valves closed → keep target from loaded data (set by _auto_detect_targets)
                            # Don't override, let the target from TestManager show
                            pass
                else:
                    # Fallback: try to use get_valve_state method if available
                    for i in range(3):
                        try:
                            if hasattr(self.valve_controller, 'get_valve_state'):
                                inlet_open = self.valve_controller.get_valve_state(i, 'inlet') or False
                                outlet_open = self.valve_controller.get_valve_state(i, 'outlet') or False
                                empty_open = self.valve_controller.get_valve_state(i, 'empty') or False
                                
                                if outlet_open or empty_open:
                                    self.chamber_targets[i] = 0.0
                                elif inlet_open:
                                    # Always try to get latest target from TestManager when inlet is open
                                    target_set = False
                                    if self.test_manager:
                                        try:
                                            if hasattr(self.test_manager, 'chamber_states') and i < len(self.test_manager.chamber_states):
                                                chamber_state = self.test_manager.chamber_states[i]
                                                if hasattr(chamber_state, 'pressure_target') and chamber_state.enabled:
                                                    target = chamber_state.pressure_target
                                                    if target > 0:
                                                        self.chamber_targets[i] = target
                                                        target_set = True
                                        except Exception:
                                            pass
                                    
                                    if not target_set and self.chamber_targets[i] == 0.0:
                                        # No target available, keep at 0
                                        pass
                                else:
                                    # All valves closed → keep target from loaded data (set by _auto_detect_targets)
                                    # Don't override, let the target from TestManager show
                                    pass
                        except Exception:
                            pass
                        
            except Exception as e:
                # Silently ignore if valve controller not ready
                pass
    
    def set_valve_controller(self, valve_controller):
        """Set reference to valve controller for auto-detection."""
        self.valve_controller = valve_controller
        self.logger.debug("Valve controller reference set for auto-detection")
    
    def set_test_manager(self, test_manager):
        """Set reference to test manager for auto-detection."""
        self.test_manager = test_manager
        self.logger.debug("Test manager reference set for auto-detection")
    
    def read_voltage(self, channel: int) -> Optional[float]:
        """
        Read simulated voltage (for API compatibility).
        
        Args:
            channel: Channel number (0-3)
            
        Returns:
            float: Simulated voltage
        """
        if not 0 <= channel <= 3:
            self.logger.error(f"Invalid channel: {channel}. Must be 0-3.")
            return None
        
        # Check error tracking
        if self.consecutive_errors[channel] >= self.max_consecutive_errors:
            return None
        
        # Get pressure first
        pressure = self.read_pressure(channel, apply_filter=False)
        if pressure is None:
            return None
        
        # Reverse engineer voltage from pressure (approximate conversion)
        # Real sensor: pressure = voltage * multiplier * 1000 + offset * 1000
        # So: voltage = (pressure - offset * 1000) / (multiplier * 1000)
        if self.voltage_multiplier != 0:
            voltage = (pressure - self.voltage_offset * 1000.0) / (self.voltage_multiplier * 1000.0)
        else:
            voltage = pressure / 1000.0  # Simplified fallback
        
        # Reset error counter on success
        self.consecutive_errors[channel] = 0
        
        return voltage
    
    def read_pressure(self, channel: int, apply_filter: bool = True) -> Optional[float]:
        """
        Read simulated pressure from a channel.
        
        Args:
            channel: Channel number (0-3)
            apply_filter: Whether to apply filtering (simulated as simple smoothing)
            
        Returns:
            float: Simulated pressure in mbar with noise and offset, or None on error
        """
        # Check if channel is valid
        if not 0 <= channel <= 3:
            self.logger.error(f"Invalid channel: {channel}. Must be 0-3.")
            return None
        
        # Check error tracking
        if self.consecutive_errors[channel] >= self.max_consecutive_errors:
            if self.consecutive_errors[channel] == self.max_consecutive_errors:
                time.sleep(self.error_sleep_duration)
            return None
        
        if not self.initialized:
            self.ensure_initialized()
        
        try:
            # Update simulation
            self._update_pressure_simulation()
            
            # Get base pressure
            pressure = self.chamber_pressures[channel]
            
            # Add random noise
            noise = random.uniform(-self.noise_level, self.noise_level)
            pressure += noise
            
            # Apply calibration offset (only for chambers 0-2)
            if channel <= 2:
                pressure += self.chamber_offsets[channel]
            
            # Ensure non-negative
            pressure = max(0.0, pressure)
            
            # Apply simple filtering simulation (moving average)
            if apply_filter:
                if channel not in self.kalman_filters:
                    self.kalman_filters[channel] = pressure
                else:
                    # Simple exponential smoothing
                    alpha = 0.7  # Smoothing factor
                    self.kalman_filters[channel] = alpha * self.kalman_filters[channel] + (1 - alpha) * pressure
                    pressure = self.kalman_filters[channel]
            
            # Reset error counter on success
            self.consecutive_errors[channel] = 0
            
            return pressure
            
        except Exception as e:
            self.consecutive_errors[channel] += 1
            if self.consecutive_errors[channel] <= self.max_consecutive_errors:
                self.logger.error(f"Error reading pressure from channel {channel}: {e}")
            return None
    
    def read_all_pressures(self, apply_filter: bool = True) -> List[Optional[float]]:
        """
        Read all chamber pressures.
        
        Args:
            apply_filter: Whether to apply filtering
            
        Returns:
            List of pressure readings for channels 0-2
        """
        return [
            self.read_pressure(0, apply_filter),
            self.read_pressure(1, apply_filter),
            self.read_pressure(2, apply_filter)
        ]
    
    def read_pressure_raw(self, channel: int) -> Optional[float]:
        """
        Read raw pressure without filtering.
        
        Args:
            channel: Channel number (0-3)
            
        Returns:
            float: Raw pressure reading
        """
        return self.read_pressure(channel, apply_filter=False)
    
    def take_averaged_reading(self, channel: int, num_samples: int = 10, 
                             delay: float = 0.01) -> Optional[float]:
        """
        Take multiple pressure readings and return the average.
        
        Args:
            channel: ADC channel to read (0-3)
            num_samples: Number of samples to take
            delay: Delay between samples in seconds
            
        Returns:
            float: Average pressure reading in mbar, or None on error
        """
        if not self.initialized:
            if not self.ensure_initialized():
                return None
        
        readings = []
        for _ in range(num_samples):
            reading = self.read_pressure(channel, apply_filter=False)
            if reading is not None:
                readings.append(reading)
            time.sleep(delay)
        
        if not readings:
            return None
        
        return sum(readings) / len(readings)
    
    def read_pressure_with_enhanced_filtering(self, channel: int, num_samples: int = 5,
                                             tolerance: float = 2.0) -> Optional[float]:
        """
        Read pressure with enhanced filtering (multiple samples).
        
        Args:
            channel: Channel number (0-3)
            num_samples: Number of samples to take
            tolerance: Tolerance for filtering outliers
            
        Returns:
            float: Filtered pressure reading
        """
        return self.take_averaged_reading(channel, num_samples, delay=0.01)
    
    def check_sensor_stability(self, channel: int, num_samples: int = 10,
                              max_deviation: float = 1.0) -> bool:
        """
        Check if sensor reading is stable.
        
        Args:
            channel: Channel number (0-3)
            num_samples: Number of samples to check
            max_deviation: Maximum allowed deviation
            
        Returns:
            bool: True if stable, False otherwise
        """
        readings = []
        for _ in range(num_samples):
            reading = self.read_pressure(channel, apply_filter=False)
            if reading is not None:
                readings.append(reading)
            time.sleep(0.05)
        
        if len(readings) < num_samples:
            return False
        
        avg = sum(readings) / len(readings)
        max_diff = max(abs(r - avg) for r in readings)
        
        return max_diff <= max_deviation
    
    def validate_sensors(self) -> Dict[int, bool]:
        """
        Validate all sensors are working.
        
        Returns:
            Dict mapping channel to validation status
        """
        result = {}
        for channel in range(3):
            pressure = self.read_pressure(channel, apply_filter=False)
            result[channel] = pressure is not None and 0 <= pressure <= 2000
        return result
    
    def reset_kalman_filter(self, channel: int):
        """Reset Kalman filter for a channel (no-op for mock)."""
        if channel in self.kalman_filters:
            del self.kalman_filters[channel]
        self.logger.debug(f"Reset filter for channel {channel}")
    
    def reset_all_kalman_filters(self):
        """Reset all Kalman filters (no-op for mock)."""
        self.kalman_filters.clear()
        self.logger.debug("Reset all filters")
    
    def reset_filters(self):
        """Reset all filters."""
        self.reset_all_kalman_filters()
    
    def reset_channel_filter(self, channel: int, initial_value: float = 0.0):
        """Reset filter for a specific channel."""
        self.reset_kalman_filter(channel)
        if 0 <= channel < 4:
            self.chamber_pressures[channel] = initial_value
            self.chamber_targets[channel] = initial_value
    
    def reset_error_counters(self):
        """Reset error tracking counters."""
        self.consecutive_errors = [0, 0, 0, 0]
        self.logger.debug("Reset error counters")
    
    def set_error_threshold(self, max_errors: int):
        """Set maximum consecutive errors before disabling channel."""
        self.max_consecutive_errors = max_errors
        self.logger.debug(f"Set error threshold to {max_errors}")
    
    def set_kalman_parameters(self, process_variance: float, measurement_variance: float):
        """Set Kalman filter parameters (for API compatibility)."""
        for channel in range(4):
            self.process_variance[channel] = process_variance
            self.measurement_variance[channel] = measurement_variance
        self.logger.debug(f"Set Kalman parameters: Q={process_variance}, R={measurement_variance}")
    
    def set_channel_kalman_parameters(self, channel: int, process_variance: float, 
                                     measurement_variance: float):
        """Set Kalman parameters for a specific channel."""
        if 0 <= channel <= 3:
            self.process_variance[channel] = process_variance
            self.measurement_variance[channel] = measurement_variance
            self.logger.debug(f"Set channel {channel} Kalman parameters: Q={process_variance}, R={measurement_variance}")
    
    def get_kalman_parameters(self) -> Dict[str, Any]:
        """Get Kalman filter parameters."""
        return {
            'process_variance': self.process_variance.copy(),
            'measurement_variance': self.measurement_variance.copy()
        }
    
    def get_calibration_info(self) -> Dict[str, Any]:
        """Get calibration information."""
        return {
            'chamber_offsets': self.chamber_offsets[:3],
            'voltage_offset': self.voltage_offset,
            'voltage_multiplier': self.voltage_multiplier
        }
    
    def get_noise_analysis(self, channel: int, num_samples: int = 20) -> Dict[str, Any]:
        """
        Get noise analysis for a channel.
        
        Args:
            channel: Channel number (0-3)
            num_samples: Number of samples to analyze
            
        Returns:
            Dict with noise analysis data
        """
        readings = []
        for _ in range(num_samples):
            reading = self.read_pressure(channel, apply_filter=False)
            if reading is not None:
                readings.append(reading)
            time.sleep(0.05)
        
        if not readings:
            return {'error': 'No valid readings'}
        
        avg = sum(readings) / len(readings)
        deviations = [abs(r - avg) for r in readings]
        avg_deviation = sum(deviations) / len(deviations)
        max_deviation = max(deviations)
        
        return {
            'average': avg,
            'std_deviation': avg_deviation,
            'max_deviation': max_deviation,
            'samples': len(readings),
            'noise_level': 'low' if avg_deviation < 1.0 else 'medium' if avg_deviation < 2.0 else 'high'
        }
    
    # Simulation control methods
    
    def simulate_filling(self, chamber_index: int, target_pressure: float):
        """
        Simulate chamber filling to target pressure.
        
        Args:
            chamber_index: Chamber to fill (0-2)
            target_pressure: Target pressure in mbar
        """
        if 0 <= chamber_index <= 2:
            self.set_target_pressure(chamber_index, target_pressure)
            self.logger.info(f"Simulating filling chamber {chamber_index} to {target_pressure} mbar")
    
    def simulate_holding(self, chamber_index: int):
        """
        Simulate holding current pressure.
        
        Args:
            chamber_index: Chamber to hold (0-2)
        """
        if 0 <= chamber_index < 3:
            current = self.chamber_pressures[chamber_index]
            self.set_target_pressure(chamber_index, current)
            self.logger.debug(f"Chamber {chamber_index} holding at {current} mbar")
    
    def simulate_emptying(self, chamber_index: int):
        """
        Simulate chamber emptying to 0.
        
        Args:
            chamber_index: Chamber to empty (0-2)
        """
        if 0 <= chamber_index <= 2:
            self.set_target_pressure(chamber_index, 0.0)
            self.logger.info(f"Simulating emptying chamber {chamber_index}")
    
    def set_instant_pressure(self, chamber_index: int, pressure: float):
        """
        Set pressure instantly (for testing).
        
        Args:
            chamber_index: Chamber index (0-3)
            pressure: Pressure in mbar
        """
        if 0 <= chamber_index < 4:
            self.chamber_pressures[chamber_index] = pressure
            self.chamber_targets[chamber_index] = pressure
            self.logger.debug(f"Chamber {chamber_index} pressure set to {pressure} mbar")
