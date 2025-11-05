#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Global Counter Manager Module

Central engine that manages the sequential counter validation system.
Enforces +1 increment rule, duplicate prevention, and counter reset logic.

Author: Younes Gajoute (Techma)
Date: October 2025
"""

import logging
import re
import threading
import time
from typing import Optional, Dict, Any, Tuple, List, TYPE_CHECKING
from enum import Enum

import sys
import os
# Add parent directory to path for database imports
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, backend_dir)

if TYPE_CHECKING:
    from database.database import CounterDatabase
else:
    try:
        from database.database import CounterDatabase
    except ImportError:
        # Fallback stub if database not available
        class CounterDatabase:
            def __init__(self, *args, **kwargs):
                pass
            def get_counter_state(self):
                return {'current_counter': 0, 'version': 0}
            def update_counter_state(self, *args, **kwargs):
                return False
            def check_barcode_exists(self, *args):
                return False
            def get_scan_record(self, barcode: str) -> Dict[str, Any]:
                return {}
            def add_scan_record(self, *args, **kwargs):
                return False
            def add_override_record(self, *args, **kwargs):
                return False
            def get_scan_history(self, *args, **kwargs):
                return []
            def get_override_history(self, limit: int = 100, offset: int = 0, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
                return []
            def get_statistics(self):
                return {}
            def reset_counter(self, *args, **kwargs):
                return False
            def backup_database(self, backup_path: Optional[str] = None) -> bool:
                return False
            def close(self):
                pass


class ValidationResult(Enum):
    """Enumeration of validation results"""
    SUCCESS = "success"
    DUPLICATE = "duplicate"
    SEQUENCE_ERROR = "sequence_error"
    FORMAT_ERROR = "format_error"
    SYSTEM_ERROR = "system_error"


class CounterValidationError(Exception):
    """Custom exception for counter validation errors"""
    
    def __init__(self, result: ValidationResult, message: str, 
                 expected: Optional[int] = None, scanned: Optional[int] = None, 
                 barcode: Optional[str] = None, previous_scan: Optional[Dict] = None):
        super().__init__(message)
        self.result = result
        self.message = message
        self.expected = expected
        self.scanned = scanned
        self.barcode = barcode
        self.previous_scan = previous_scan


class GlobalCounterManager:
    """
    Central engine for sequential counter validation system.
    
    Features:
    - Validates 9-digit barcodes (format: XXXX-YYYYY)
    - Enforces +1 increment rule (global counter across all references)
    - Detects and rejects duplicate barcodes
    - Prevents backward counter movement
    - Manages automatic reset at 99999 → 00001
    - Thread-safe operations with retry logic
    
    Requirements Confirmed:
    - Global counter (not per-reference)
    - Automatic reset at 99999
    - Serialized scanning (no concurrent scans)
    - Operators must scan correct sequence
    - Quality can override errors
    """
    
    # Barcode format: RRRRCCCC (4 characters reference + 5 digits counter, NO DASH)
    # Example: EB3400150 (EB34 = reference, 00150 = counter)
    BARCODE_PATTERN = re.compile(r'^([A-Z0-9]{4})(\d{5})$')
    MAX_COUNTER = 99999
    MAX_RETRY_ATTEMPTS = 3
    RETRY_DELAY = 0.1  # seconds
    
    def __init__(self, db_path: str = "data/counter.db"):
        """
        Initialize the Global Counter Manager.
        
        Args:
            db_path: Path to counter database
        """
        self.logger = logging.getLogger('GlobalCounterManager')
        self.db = CounterDatabase(db_path)
        self._lock = threading.RLock()
        
        # Verify database initialized
        state = self.db.get_counter_state()
        self.logger.info(f"Global Counter Manager initialized. Current counter: {state['current_counter']:05d}")
    
    # ==================== BARCODE VALIDATION ====================
    
    def validate_barcode_format(self, barcode: str) -> Tuple[bool, str, int]:
        """
        Validate barcode format and extract components.
        
        Barcode format: RRRRCCCC (9 characters, NO DASH)
        - First 4 characters: Reference ID (alphanumeric, e.g., "EB34")
        - Last 5 characters: Counter value (numeric, e.g., "00150")
        
        Example: "EB3400150" → Reference: "EB34", Counter: 150
        
        Args:
            barcode: Full 9-character barcode string (e.g., "EB3400150")
            
        Returns:
            Tuple of (is_valid, reference_id, counter_value)
            
        Raises:
            CounterValidationError: If format is invalid
        """
        if not barcode:
            raise CounterValidationError(
                ValidationResult.FORMAT_ERROR,
                "Barcode cannot be empty",
                barcode=barcode
            )
        
        # Remove whitespace and convert to uppercase
        barcode = barcode.strip().upper()
        
        # Check length first (must be exactly 9 characters)
        if len(barcode) != 9:
            raise CounterValidationError(
                ValidationResult.FORMAT_ERROR,
                f"Invalid barcode length: {len(barcode)} characters (expected 9)\n"
                f"Format: RRRRCCCC (4 chars reference + 5 digits counter)\n"
                f"Example: EB3400150\n"
                f"Received: {barcode}",
                barcode=barcode
            )
        
        # Check pattern: 4 alphanumeric + 5 numeric
        match = self.BARCODE_PATTERN.match(barcode)
        if not match:
            raise CounterValidationError(
                ValidationResult.FORMAT_ERROR,
                f"Invalid barcode format\n"
                f"Expected: RRRRCCCC (4 alphanumeric + 5 numeric digits)\n"
                f"Example: EB3400150 (EB34 = reference, 00150 = counter)\n"
                f"Received: {barcode}",
                barcode=barcode
            )
        
        # Extract components
        reference_id = match.group(1)  # First 4 characters (e.g., "EB34")
        counter_str = match.group(2)   # Last 5 digits (e.g., "00150")
        counter_value = int(counter_str)  # Convert to integer (150)
        
        if counter_value > self.MAX_COUNTER:
            raise CounterValidationError(
                ValidationResult.FORMAT_ERROR,
                f"Counter value {counter_value} exceeds maximum {self.MAX_COUNTER}",
                barcode=barcode,
                scanned=counter_value
            )
        
        self.logger.debug(f"Parsed barcode '{barcode}' → Reference: '{reference_id}', Counter: {counter_value}")
        
        return (True, reference_id, counter_value)
    
    def validate_sequence(self, scanned_counter: int, current_counter: int) -> bool:
        """
        Validate that scanned counter follows +1 increment rule.
        
        Special case: If current_counter is 0 (first scan ever), accept any counter
        value to initialize the system from the current production state.
        
        Args:
            scanned_counter: Counter value from scanned barcode
            current_counter: Current global counter value
            
        Returns:
            True if valid sequence
            
        Raises:
            CounterValidationError: If sequence is invalid
        """
        # SPECIAL CASE: First scan ever (counter = 0)
        # Initialize counter AND reference from first scanned barcode instead of forcing 00001
        # This allows system deployment mid-production
        if current_counter == 0:
            self.logger.info(f"First scan detected. Initializing counter and reference from scanned value: {scanned_counter:05d}")
            return True  # Accept any counter value to initialize
        
        # Calculate expected counter
        expected_counter = current_counter + 1
        
        # Handle automatic reset case (after 99999, reset to 1)
        if current_counter == self.MAX_COUNTER:
            expected_counter = 1
        
        if scanned_counter != expected_counter:
            # Sequence error
            raise CounterValidationError(
                ValidationResult.SEQUENCE_ERROR,
                f"Counter Sequence Error\n"
                f"Expected: {expected_counter:05d}\n"
                f"Scanned: {scanned_counter:05d}\n\n"
                f"Please scan barcode ending with {expected_counter:05d}\n"
                f"Or contact your supervisor for assistance.",
                expected=expected_counter,
                scanned=scanned_counter
            )
        
        return True
    
    def check_duplicate(self, barcode: str) -> bool:
        """
        Check if barcode already exists in history.
        
        Args:
            barcode: Full barcode to check
            
        Returns:
            True if duplicate
            
        Raises:
            CounterValidationError: If duplicate found
        """
        if self.db.check_barcode_exists(barcode):
            # Get previous scan details
            # Use get_scan_history to get the record, or implement get_scan_record if it doesn't exist
            history = self.db.get_scan_history(limit=1, reference_id=None, user_id=None)  # type: ignore
            previous_scan = history[0] if history else {}
            
            raise CounterValidationError(
                ValidationResult.DUPLICATE,
                f"Duplicate Barcode Detected\n"
                f"Barcode: {barcode}\n"
                f"Previously scanned: {previous_scan.get('scanned_at', 'Unknown')}\n"
                f"By operator: {previous_scan.get('username', 'Unknown')}\n"
                f"Test result: {previous_scan.get('test_result', 'N/A')}\n\n"
                f"This barcode has already been tested.\n"
                f"Contact your supervisor if this is a rework item.",
                barcode=barcode,
                previous_scan=previous_scan
            )
        
        return False
    
    # ==================== MAIN VALIDATION WORKFLOW ====================
    
    def validate_scan(self, barcode: str, user_id: str, username: str, 
                     skip_sequence_check: bool = False) -> Dict[str, Any]:
        """
        Validate a barcode scan (main entry point).
        
        This performs complete validation:
        1. Format validation
        2. Duplicate check
        3. Sequence validation
        4. Counter state update
        
        Args:
            barcode: Full barcode string
            user_id: ID of user scanning
            username: Name of user scanning
            skip_sequence_check: If True, skip sequence validation (for overrides)
            
        Returns:
            Dictionary with validation results:
            {
                'valid': True/False,
                    'barcode': 'EB3400147',
                'reference_id': 'EB34',
                'counter_value': 147,
                'previous_counter': 146,
                'message': 'Validation successful'
            }
            
        Raises:
            CounterValidationError: If validation fails
        """
        with self._lock:
            try:
                # Step 1: Validate format
                is_valid, reference_id, counter_value = self.validate_barcode_format(barcode)
                
                # Normalize barcode format (ensure uppercase and proper format)
                barcode = f"{reference_id}{counter_value:05d}"
                
                # Step 2: Check for duplicates
                self.check_duplicate(barcode)
                
                # Step 3: Get current counter state with retry logic
                state = None
                for attempt in range(self.MAX_RETRY_ATTEMPTS):
                    state = self.db.get_counter_state()
                    if state:
                        break
                    time.sleep(self.RETRY_DELAY)
                
                if not state:
                    raise CounterValidationError(
                        ValidationResult.SYSTEM_ERROR,
                        "Unable to retrieve counter state. Please try again.",
                        barcode=barcode
                    )
                
                current_counter = state['current_counter']
                version = state['version']
                
                # Step 4: Validate sequence (unless override)
                # Special handling for initialization (counter = 0)
                is_initialization = (current_counter == 0)
                if not skip_sequence_check:
                    self.validate_sequence(counter_value, current_counter)
                
                # Step 5: Update counter state with retry logic
                update_success = False
                for attempt in range(self.MAX_RETRY_ATTEMPTS):
                    # Refresh state in case of concurrent update
                    if attempt > 0:
                        state = self.db.get_counter_state()
                        current_counter = state['current_counter']
                        version = state['version']
                        
                        # Re-validate sequence with fresh counter
                        if not skip_sequence_check:
                            self.validate_sequence(counter_value, current_counter)
                    
                    # Attempt update with optimistic locking
                    update_success = self.db.update_counter_state(
                        new_counter=counter_value,
                        barcode=barcode,
                        reference_id=reference_id,
                        expected_version=version
                    )
                    
                    if update_success:
                        break
                    
                    # Version conflict - another scan occurred, retry
                    self.logger.warning(f"Version conflict on attempt {attempt + 1}, retrying...")
                    time.sleep(self.RETRY_DELAY)
                
                if not update_success:
                    raise CounterValidationError(
                        ValidationResult.SYSTEM_ERROR,
                        "Unable to update counter. Another scan may be in progress.\n"
                        "Please wait a moment and try again.",
                        barcode=barcode
                    )
                
                # Step 6: Add to scan history (will be done after test completes)
                # This is deferred to allow test_result to be included
                
                # Log appropriate message based on whether this was initialization
                if is_initialization:
                    self.logger.info(f"Counter initialized: {barcode} → Reference: {reference_id}, Counter: {counter_value:05d}")
                else:
                    self.logger.info(f"Scan validated: {barcode} (counter: {counter_value})")
                
                return {
                    'valid': True,
                    'barcode': barcode,
                    'reference_id': reference_id,
                    'counter_value': counter_value,
                    'previous_counter': current_counter,
                    'message': 'Counter initialized' if is_initialization else 'Validation successful',
                    'initialized': is_initialization
                }
                
            except CounterValidationError:
                # Re-raise validation errors
                raise
            except Exception as e:
                # Unexpected error
                self.logger.error(f"Unexpected error during validation: {e}", exc_info=True)
                raise CounterValidationError(
                    ValidationResult.SYSTEM_ERROR,
                    f"System error during validation: {str(e)}",
                    barcode=barcode
                )
    
    # ==================== SCAN RECORDING ====================
    
    def record_scan(self, barcode: str, reference_id: str, counter_value: int,
                   user_id: str, username: str, override_applied: bool = False,
                   override_reason: Optional[str] = None, test_result_id: Optional[int] = None,
                   test_result: Optional[str] = None) -> bool:
        """
        Record a scan to history (called after test completes).
        
        Args:
            barcode: Full barcode
            reference_id: Reference ID (4 digits)
            counter_value: Counter value (5 digits)
            user_id: User who scanned
            username: Username
            override_applied: Whether override was used
            override_reason: Override reason if applicable
            test_result_id: Link to test result
            test_result: PASS/FAIL
            
        Returns:
            True if successful
        """
        try:
            # Check if this was a reset event
            state = self.db.get_counter_state()
            reset_event = (counter_value == 1 and state['current_counter'] >= self.MAX_COUNTER)
            
            success = self.db.add_scan_record(
                barcode=barcode,
                reference_id=reference_id,
                counter_value=counter_value,
                user_id=user_id,
                username=username,
                override_applied=override_applied,
                override_reason=override_reason,  # type: ignore
                test_result_id=test_result_id,  # type: ignore
                test_result=test_result,  # type: ignore
                reset_event=reset_event
            )
            
            if success:
                self.logger.info(f"Scan recorded: {barcode} -> {test_result}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error recording scan: {e}")
            return False
    
    # ==================== OVERRIDE HANDLING ====================
    
    def validate_with_override(self, barcode: str, user_id: str, username: str,
                               override_user_id: str, override_username: str,
                               override_reason: str, override_comment: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate a barcode with quality override (skips sequence check).
        
        Args:
            barcode: Full barcode
            user_id: Operator user ID
            username: Operator username
            override_user_id: Quality user ID authorizing override
            override_username: Quality username
            override_reason: Reason for override
            override_comment: Optional comment
            
        Returns:
            Validation result dictionary
            
        Raises:
            CounterValidationError: If format or duplicate errors (cannot override these)
        """
        with self._lock:
            try:
                # Validate format (cannot override format errors)
                is_valid, reference_id, counter_value = self.validate_barcode_format(barcode)
                barcode = f"{reference_id}-{counter_value:05d}"
                
                # Check duplicates (cannot override duplicates - use rework process)
                self.check_duplicate(barcode)
                
                # Get current state
                state = self.db.get_counter_state()
                current_counter = state['current_counter']
                expected_counter = current_counter + 1
                if current_counter == self.MAX_COUNTER or current_counter == 0:
                    expected_counter = 1
                
                # Skip sequence check - validate with override
                result = self.validate_scan(
                    barcode=barcode,
                    user_id=user_id,
                    username=username,
                    skip_sequence_check=True
                )
                
                # Record override
                self.db.add_override_record(
                    barcode=barcode,
                    override_user_id=override_user_id,
                    override_username=override_username,
                    reason=override_reason,
                    original_error=f"Sequence error: Expected {expected_counter:05d}, scanned {counter_value:05d}",
                    expected_counter=expected_counter,
                    scanned_counter=counter_value,
                    comment=override_comment  # type: ignore
                )
                
                result['override_applied'] = True
                result['override_user'] = override_username
                result['override_reason'] = override_reason
                
                self.logger.warning(f"Override applied: {barcode} by {override_username} - {override_reason}")
                
                return result
                
            except CounterValidationError as e:
                # Add override context to error
                e.message += f"\n\nNote: {e.result.value} errors cannot be overridden."
                raise
    
    # ==================== UTILITY METHODS ====================
    
    def get_current_counter(self) -> int:
        """Get current global counter value."""
        state = self.db.get_counter_state()
        return state['current_counter']
    
    def get_expected_counter(self) -> int:
        """Get next expected counter value."""
        current = self.get_current_counter()
        if current == self.MAX_COUNTER or current == 0:
            return 1
        return current + 1
    
    def get_counter_state(self) -> Dict[str, Any]:
        """Get complete counter state."""
        return self.db.get_counter_state()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get counter system statistics."""
        return self.db.get_statistics()
    
    def reset_counter(self, admin_user: str, reason: str = "Manual reset") -> bool:
        """
        Manually reset counter (admin only).
        
        Args:
            admin_user: Admin username
            reason: Reason for reset
            
        Returns:
            True if successful
        """
        self.logger.warning(f"Manual counter reset requested by {admin_user}: {reason}")
        return self.db.reset_counter(admin_user, reason)
    
    def get_scan_history(self, limit: int = 100, offset: int = 0,
                        reference_id: Optional[str] = None, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get scan history with filtering."""
        return self.db.get_scan_history(limit, offset, reference_id, user_id)  # type: ignore
    
    def get_override_history(self, limit: int = 100, offset: int = 0,
                            user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get override history with filtering."""
        # Check if method exists, otherwise return empty list
        if hasattr(self.db, 'get_override_history'):
            return self.db.get_override_history(limit, offset, user_id)  # type: ignore[attr-defined]
        else:
            # Fallback: get from scan_history where override_applied = True
            history = self.db.get_scan_history(limit=limit, offset=offset, user_id=user_id, override_only=True)  # type: ignore
            return history
    
    def backup_database(self, backup_path: Optional[str] = None) -> bool:
        """Create database backup."""
        if backup_path is None:
            # Generate default backup path
            from datetime import datetime
            import os
            data_dir = os.path.dirname(self.db.db_path) if hasattr(self.db, 'db_path') else "data"
            backup_path = os.path.join(data_dir, f"counter_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db")
        
        if hasattr(self.db, 'backup_database'):
            return self.db.backup_database(backup_path)  # type: ignore
        else:
            # Fallback: use UnifiedDatabase backup method
            self.logger.warning("backup_database method not available, using fallback")
            return False
    
    def close(self):
        """Close database connection."""
        if self.db and hasattr(self.db, 'close'):
            self.db.close()  # type: ignore


# Module-level convenience function
def create_counter_manager(db_path: str = "data/counter.db") -> GlobalCounterManager:
    """
    Factory function to create GlobalCounterManager instance.
    
    Args:
        db_path: Path to counter database
        
    Returns:
        GlobalCounterManager instance
    """
    return GlobalCounterManager(db_path)

