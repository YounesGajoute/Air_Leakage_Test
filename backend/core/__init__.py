#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Core module for Air Leakage Test backend.

This module provides core functionality for the test system including:
- Test management
- Calibration management
- Logging
- Role management
- Test mode management
- Scan mode management
- Quality override system
- Global counter management
"""

from .calibration_manager import CalibrationManager
from .logger import TestLogger
from .roles import (
    RoleManager,
    get_role_manager,
    has_access,
    get_current_role,
    get_current_username,
    has_tab_access,
    get_permission_manager,
)
from .test_mode_manager import (
    TestMode,
    TestModeManager,
    get_test_mode_manager,
    get_current_mode,
    is_manual_mode,
    is_reference_mode,
    is_sequential_mode,
    requires_counter_validation,
)
from .scan_mode_manager import (
    ScanMode,
    ScanModeManager,
    create_scan_mode_manager,
)
from .quality_override_system import (
    OverrideReason,
    QualityOverrideSystem,
    create_override_system,
)
from .global_counter_manager import (
    ValidationResult,
    CounterValidationError,
    GlobalCounterManager,
    create_counter_manager,
)

# Import test_manager components
try:
    from .test_manager import (
        TestManager,
        ChamberPhase,
        ChamberTestState,
    )
except ImportError:
    # test_manager may have dependencies that aren't available in backend context
    TestManager = None
    ChamberPhase = None
    ChamberTestState = None

__all__ = [
    # Calibration
    'CalibrationManager',
    
    # Logging
    'TestLogger',
    
    # Roles
    'RoleManager',
    'get_role_manager',
    'has_access',
    'get_current_role',
    'get_current_username',
    'has_tab_access',
    'get_permission_manager',
    
    # Test Mode
    'TestMode',
    'TestModeManager',
    'get_test_mode_manager',
    'get_current_mode',
    'is_manual_mode',
    'is_reference_mode',
    'is_sequential_mode',
    'requires_counter_validation',
    
    # Scan Mode
    'ScanMode',
    'ScanModeManager',
    'create_scan_mode_manager',
    
    # Quality Override
    'OverrideReason',
    'QualityOverrideSystem',
    'create_override_system',
    
    # Counter Management
    'ValidationResult',
    'CounterValidationError',
    'GlobalCounterManager',
    'create_counter_manager',
    
    # Test Manager
    'TestManager',
    'ChamberPhase',
    'ChamberTestState',
]

