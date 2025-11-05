#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Configuration module for Air Leakage Test backend.

This module provides access to constants and settings.
"""

# Import all constants from constants.py
from .constants import (
    # File paths
    BASE_DIR,
    SETTINGS_FILE,
    REFERENCE_DB,
    PASSWORD_FILE,
    LOGO_PATH,
    RESULTS_DIR,
    
    # GPIO pins
    GPIO_PINS,
    
    # ADC configuration
    ADC_ADDRESS,
    ADC_BUS_NUM,
    
    # Control parameters
    PRESSURE_DEFAULTS,
    TIME_DEFAULTS,
    PID_PARAMS,
    ADC_CONVERSION,
    
    # UI constants
    UI_COLORS,
    UI_DIMENSIONS,
    UI_FONTS,
    
    # Test states
    TEST_STATES,
    
    # User roles
    USER_ROLES,
    DEFAULT_PASSWORD,
    
    # Printer config
    PRINTER_CONFIG,
    
    # Calibration config
    CALIBRATION_CONFIG,
    CALIBRATION_QUICK_ADJUSTMENTS,
)

# Import SettingsManager
try:
    from .settings import SettingsManager, USING_DATABASE_SETTINGS
except ImportError:
    SettingsManager = None
    USING_DATABASE_SETTINGS = False

__all__ = [
    # File paths
    'BASE_DIR',
    'SETTINGS_FILE',
    'REFERENCE_DB',
    'PASSWORD_FILE',
    'LOGO_PATH',
    'RESULTS_DIR',
    
    # GPIO
    'GPIO_PINS',
    
    # ADC
    'ADC_ADDRESS',
    'ADC_BUS_NUM',
    
    # Control parameters
    'PRESSURE_DEFAULTS',
    'TIME_DEFAULTS',
    'PID_PARAMS',
    'ADC_CONVERSION',
    
    # UI
    'UI_COLORS',
    'UI_DIMENSIONS',
    'UI_FONTS',
    
    # Test states
    'TEST_STATES',
    
    # User roles
    'USER_ROLES',
    'DEFAULT_PASSWORD',
    
    # Printer
    'PRINTER_CONFIG',
    
    # Calibration
    'CALIBRATION_CONFIG',
    'CALIBRATION_QUICK_ADJUSTMENTS',
    
    # Settings manager
    'SettingsManager',
    'USING_DATABASE_SETTINGS',
]

