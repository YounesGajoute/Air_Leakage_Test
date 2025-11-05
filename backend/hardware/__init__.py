#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Hardware module for Air Leakage Test backend.

This module provides hardware interfaces including:
- GPIO management
- Pressure sensor control
- Valve control
- Printer management
"""

# Import hardware components
try:
    from .gpio_manager import GPIOManager
except ImportError:
    GPIOManager = None

try:
    from .pressure_sensor import PressureSensor, KalmanFilter
except ImportError:
    PressureSensor = None
    KalmanFilter = None

try:
    from .valve_controller import ValveController
except ImportError:
    ValveController = None

try:
    from .printer import PrinterManager
except ImportError:
    PrinterManager = None

# Mock implementations for testing
try:
    from .mock_gpio_manager import MockGPIOManager
except ImportError:
    MockGPIOManager = None

try:
    from .mock_pressure_sensor import MockPressureSensor
except ImportError:
    MockPressureSensor = None

__all__ = [
    'GPIOManager',
    'PressureSensor',
    'KalmanFilter',
    'ValveController',
    'PrinterManager',
    'MockGPIOManager',
    'MockPressureSensor',
]
