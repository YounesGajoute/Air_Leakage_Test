#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Comprehensive Unified Database Module for Multi-Chamber Test Application.

This module consolidates all database functionality into a single comprehensive
module, including:
- Unified database management
- User authentication and management
- Test result storage and retrieval
- Reference profile management
- Calibration data management
- Counter system management
- Migration tools
- Adapter classes for backward compatibility

Database: techmac_unified.db
Location: multi_chamber_test/data/techmac_unified.db
Version: 1.0.0
"""

import sqlite3
import os
import sys
import logging
import hashlib
import json
import shutil
import csv
import threading
import time
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union
from contextlib import contextmanager
from pathlib import Path

# Import constants if available
try:
    import sys
    import os
    # Add parent directory to path for config imports
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    sys.path.insert(0, backend_dir)
    
    from config.constants import USER_ROLES, PRESSURE_DEFAULTS, TIME_DEFAULTS, DEFAULT_PASSWORD
except ImportError:
    USER_ROLES = {}
    PRESSURE_DEFAULTS = {}
    TIME_DEFAULTS = {'TEST_DURATION': 90}
    DEFAULT_PASSWORD = "9012"

# =============================================================================
# UNIFIED DATABASE MANAGER
# =============================================================================

class UnifiedDatabase:
    """
    Unified database manager for all application data.
    
    This class provides a single interface for managing users, test results,
    references, calibration data, and system settings.
    """
    
    # Database version for schema migrations
    CURRENT_VERSION = 1
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the unified database manager.
        
        Args:
            db_path: Path to the database file. If None, uses default path.
        """
        self.logger = logging.getLogger('UnifiedDatabase')
        self._setup_logger()
        
        if db_path is None:
            # Default path in data directory
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
            data_dir = os.path.join(base_dir, "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "techmac_unified.db")
        
        self.db_path = db_path
        self.logger.info(f"Initializing unified database at: {db_path}")
        
        # Initialize database schema
        self._init_database()
    
    def _setup_logger(self):
        """Configure logging for the database manager."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    @contextmanager
    def get_connection(self):
        """
        Context manager for database connections.
        
        Ensures proper connection handling and enables foreign keys.
        
        Yields:
            sqlite3.Connection: Database connection
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
        except Exception as e:
            conn.rollback()
            self.logger.error(f"Database operation failed: {e}")
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize the database schema if it doesn't exist."""
        try:
            # Check if database exists
            db_exists = os.path.exists(self.db_path)
            
            if db_exists:
                # Check version and migrate if needed
                current_version = self._get_database_version()
                if current_version < self.CURRENT_VERSION:
                    self.logger.info(f"Migrating database from version {current_version} to {self.CURRENT_VERSION}")
                    self._migrate_database(current_version, self.CURRENT_VERSION)
                    return
                elif current_version == self.CURRENT_VERSION:
                    self.logger.info("Database is up to date")
                    return
                else:
                    self.logger.warning(f"Database version {current_version} is newer than expected {self.CURRENT_VERSION}")
                    return
            
            self.logger.info("Creating new unified database schema")
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create all tables
                self._create_core_tables(cursor)
                self._create_reference_tables(cursor)
                self._create_calibration_tables(cursor)
                self._create_test_result_tables(cursor)
                self._create_configuration_tables(cursor)
                self._create_utility_tables(cursor)
                
                # Create default data
                self._insert_default_data(cursor)
                
                conn.commit()
                self.logger.info("Unified database schema created successfully")
                
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
            raise
    
    def _create_core_tables(self, cursor):
        """Create core user and authentication tables."""
        
        # roles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_name TEXT UNIQUE NOT NULL,
                level INTEGER NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CHECK (role_name IN ('ADMIN', 'MAINTENANCE', 'OPERATOR', 'NONE'))
            )
        ''')
        
        # users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                id_number TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role_id INTEGER NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                created_by INTEGER,
                FOREIGN KEY (role_id) REFERENCES roles(id),
                FOREIGN KEY (created_by) REFERENCES users(id),
                CHECK (username != ''),
                CHECK (id_number != '')
            )
        ''')
        
        # role_permissions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS role_permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                permission_type TEXT NOT NULL,
                permission_value TEXT NOT NULL,
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
                UNIQUE (role_id, permission_type)
            )
        ''')
        
        # sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # audit_log table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id INTEGER,
                username TEXT,
                event_type TEXT NOT NULL,
                event_category TEXT NOT NULL,
                event_details TEXT,
                success INTEGER NOT NULL DEFAULT 1,
                ip_address TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (event_type != ''),
                CHECK (event_category IN ('AUTH', 'TEST', 'CALIBRATION', 'SETTINGS', 'REFERENCE', 'SYSTEM'))
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_role ON users(role_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_users_active ON users(is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_role_permissions_role ON role_permissions(role_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(session_token)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_active ON sessions(is_active, expires_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_log(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_category ON audit_log(event_category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_audit_type ON audit_log(event_type)')
    
    def _create_reference_tables(self, cursor):
        """Create reference profile tables."""
        
        # test_references table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_references (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                barcode TEXT UNIQUE NOT NULL,
                description TEXT,
                test_duration INTEGER NOT NULL DEFAULT 90,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by INTEGER,
                last_used TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (barcode != ''),
                CHECK (test_duration > 0)
            )
        ''')
        
        # reference_chamber_settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reference_chamber_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reference_id INTEGER NOT NULL,
                chamber_number INTEGER NOT NULL,
                pressure_target REAL NOT NULL DEFAULT 150.0,
                pressure_threshold REAL NOT NULL DEFAULT 5.0,
                pressure_tolerance REAL NOT NULL DEFAULT 2.0,
                is_enabled INTEGER NOT NULL DEFAULT 1,
                FOREIGN KEY (reference_id) REFERENCES test_references(id) ON DELETE CASCADE,
                UNIQUE (reference_id, chamber_number),
                CHECK (chamber_number BETWEEN 1 AND 3),
                CHECK (pressure_target >= 0),
                CHECK (pressure_threshold >= 0),
                CHECK (pressure_tolerance >= 0)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_barcode ON test_references(barcode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_active ON test_references(is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_references_last_used ON test_references(last_used)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ref_chamber_reference ON reference_chamber_settings(reference_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ref_chamber_number ON reference_chamber_settings(chamber_number)')
    
    def _create_calibration_tables(self, cursor):
        """Create calibration tables."""
        
        # calibration_events table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS calibration_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                performed_by INTEGER,
                calibration_type TEXT NOT NULL DEFAULT 'offset',
                notes TEXT,
                FOREIGN KEY (performed_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (calibration_type IN ('offset', 'full', 'verification'))
            )
        ''')
        
        # chamber_offsets table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_offsets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                calibration_event_id INTEGER,
                chamber_number INTEGER NOT NULL,
                offset_value REAL NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (calibration_event_id) REFERENCES calibration_events(id) ON DELETE SET NULL,
                CHECK (chamber_number BETWEEN 1 AND 3),
                CHECK (offset_value BETWEEN -100.0 AND 100.0)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_calibration_timestamp ON calibration_events(performed_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_calibration_user ON calibration_events(performed_by)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_chamber ON chamber_offsets(chamber_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_active ON chamber_offsets(chamber_number, is_active)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_offsets_event ON chamber_offsets(calibration_event_id)')
    
    def _create_test_result_tables(self, cursor):
        """Create test result tables."""
        
        # test_runs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                operator_id INTEGER NOT NULL,
                reference_id INTEGER,
                reference_barcode TEXT,
                test_mode TEXT NOT NULL DEFAULT 'manual',
                test_duration INTEGER NOT NULL,
                overall_result INTEGER NOT NULL DEFAULT 0,
                notes TEXT,
                exported INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (operator_id) REFERENCES users(id) ON DELETE RESTRICT,
                FOREIGN KEY (reference_id) REFERENCES test_references(id) ON DELETE SET NULL,
                CHECK (test_mode IN ('manual', 'reference', 'calibration')),
                CHECK (test_duration > 0)
            )
        ''')
        
        # chamber_test_results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_run_id INTEGER NOT NULL,
                chamber_number INTEGER NOT NULL,
                is_enabled INTEGER NOT NULL DEFAULT 0,
                pressure_target REAL NOT NULL DEFAULT 0.0,
                pressure_threshold REAL NOT NULL DEFAULT 0.0,
                pressure_tolerance REAL NOT NULL DEFAULT 0.0,
                initial_pressure REAL NOT NULL DEFAULT 0.0,
                final_pressure REAL NOT NULL DEFAULT 0.0,
                min_pressure REAL NOT NULL DEFAULT 0.0,
                max_pressure REAL NOT NULL DEFAULT 0.0,
                average_pressure REAL NOT NULL DEFAULT 0.0,
                result INTEGER NOT NULL DEFAULT 0,
                failure_reason TEXT,
                FOREIGN KEY (test_run_id) REFERENCES test_runs(id) ON DELETE CASCADE,
                UNIQUE (test_run_id, chamber_number),
                CHECK (chamber_number BETWEEN 1 AND 3)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_timestamp ON test_runs(timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_operator ON test_runs(operator_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_reference ON test_runs(reference_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_barcode ON test_runs(reference_barcode)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_test_runs_result ON test_runs(overall_result)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_test ON chamber_test_results(test_run_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_chamber ON chamber_test_results(chamber_number)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_chamber_results_result ON chamber_test_results(result)')
    
    def _create_configuration_tables(self, cursor):
        """Create configuration and settings tables."""
        
        # system_settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT UNIQUE NOT NULL,
                setting_value TEXT NOT NULL,
                setting_type TEXT NOT NULL DEFAULT 'string',
                description TEXT,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                modified_by INTEGER,
                FOREIGN KEY (modified_by) REFERENCES users(id) ON DELETE SET NULL,
                CHECK (setting_key != ''),
                CHECK (setting_type IN ('string', 'integer', 'float', 'boolean', 'json'))
            )
        ''')
        
        # chamber_configurations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS chamber_configurations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chamber_number INTEGER UNIQUE NOT NULL,
                pressure_target REAL NOT NULL DEFAULT 150.0,
                pressure_threshold REAL NOT NULL DEFAULT 5.0,
                pressure_tolerance REAL NOT NULL DEFAULT 2.0,
                is_enabled INTEGER NOT NULL DEFAULT 1,
                inlet_pin INTEGER,
                outlet_pin INTEGER,
                description TEXT,
                last_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                CHECK (chamber_number BETWEEN 1 AND 3)
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_settings_key ON system_settings(setting_key)')
    
    def _create_utility_tables(self, cursor):
        """Create utility tables."""
        
        # database_version table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS database_version (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                version INTEGER NOT NULL,
                migration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                description TEXT
            )
        ''')
    
    def _insert_default_data(self, cursor):
        """Insert default data into the database."""
        
        # Insert default roles
        default_roles = [
            (1, 'ADMIN', 3, 'Full system access'),
            (2, 'MAINTENANCE', 2, 'Calibration and settings access'),
            (3, 'OPERATOR', 1, 'Basic test operation'),
            (4, 'NONE', 0, 'No access (login only)')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO roles (id, role_name, level, description) VALUES (?, ?, ?, ?)',
            default_roles
        )
        
        # Insert default role permissions
        default_permissions = [
            # ADMIN - full access
            (1, 'tabs', json.dumps(['login', 'main', 'settings', 'calibration', 'reference'])),
            (1, 'permissions', json.dumps(['basic_operations', 'calibration', 'settings', 'user_management'])),
            # MAINTENANCE - calibration and settings
            (2, 'tabs', json.dumps(['login', 'main', 'settings', 'calibration', 'reference'])),
            (2, 'permissions', json.dumps(['basic_operations', 'calibration', 'settings'])),
            # OPERATOR - basic operations only
            (3, 'tabs', json.dumps(['login', 'main'])),
            (3, 'permissions', json.dumps(['basic_operations'])),
            # NONE - login only
            (4, 'tabs', json.dumps(['login'])),
            (4, 'permissions', json.dumps([]))
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO role_permissions (role_id, permission_type, permission_value) VALUES (?, ?, ?)',
            default_permissions
        )
        
        # Insert default users (with password "9012")
        default_password_hash = hashlib.sha256("9012".encode()).hexdigest()
        default_users = [
            ('admin', 'admin', default_password_hash, 1),
            ('maintenance', 'maintenance', default_password_hash, 2),
            ('operator', 'operator', default_password_hash, 3)
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO users (username, id_number, password_hash, role_id) VALUES (?, ?, ?, ?)',
            default_users
        )
        
        # Insert default system settings
        default_settings = [
            ('test_duration', '90', 'integer', 'Default test duration in seconds'),
            ('test_mode', 'reference', 'string', 'Default test mode'),
            ('require_login', 'false', 'boolean', 'Require login for system access'),
            ('session_timeout', '600', 'integer', 'Session timeout in seconds'),
            ('max_pressure', '600', 'integer', 'Maximum allowable pressure in mbar'),
            ('auto_export', 'false', 'boolean', 'Automatically export test results'),
            ('calibration_method', 'offset_only', 'string', 'Calibration method')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO system_settings (setting_key, setting_value, setting_type, description) VALUES (?, ?, ?, ?)',
            default_settings
        )
        
        # Insert default chamber configurations
        default_chambers = [
            (1, 150.0, 5.0, 2.0, 1, 24, 27, 'Chamber 1'),
            (2, 150.0, 5.0, 2.0, 1, 6, 22, 'Chamber 2'),
            (3, 150.0, 5.0, 2.0, 1, 13, 17, 'Chamber 3')
        ]
        
        cursor.executemany(
            'INSERT OR IGNORE INTO chamber_configurations (chamber_number, pressure_target, pressure_threshold, pressure_tolerance, is_enabled, inlet_pin, outlet_pin, description) VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            default_chambers
        )
        
        # Insert database version
        cursor.execute(
            'INSERT OR IGNORE INTO database_version (id, version, description) VALUES (?, ?, ?)',
            (1, self.CURRENT_VERSION, 'Initial unified database schema')
        )
        
        self.logger.info("Default data inserted successfully")
    
    def _get_database_version(self) -> int:
        """Get the current database version."""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT version FROM database_version WHERE id = 1')
                result = cursor.fetchone()
                return result[0] if result else 0
        except sqlite3.OperationalError:
            return 0
    
    def _migrate_database(self, from_version: int, to_version: int):
        """
        Migrate database from one version to another.
        
        Args:
            from_version: Current database version
            to_version: Target database version
        """
        self.logger.info(f"Migrating database from version {from_version} to {to_version}")
        
        # Placeholder for future migrations
        # Each migration would be implemented as a separate method
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE database_version SET version = ?, migration_date = ? WHERE id = 1',
                (to_version, datetime.now())
            )
            conn.commit()
        
        self.logger.info("Database migration completed successfully")
    
    def vacuum(self) -> bool:
        """
        Vacuum the database to optimize storage and performance.
        
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                conn.execute('VACUUM')
            self.logger.info("Database vacuumed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error vacuuming database: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """
        Get information about the database.
        
        Returns:
            Dictionary containing database information
        """
        try:
            info = {
                'database_path': self.db_path,
                'file_size': os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0,
                'version': self._get_database_version()
            }
            
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get table counts
                tables = [
                    'users', 'test_runs', 'chamber_test_results',
                    'test_references', 'reference_chamber_settings',
                    'calibration_events', 'chamber_offsets',
                    'audit_log', 'sessions'
                ]
                
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    info[f'{table}_count'] = cursor.fetchone()[0]
                
                # Get SQLite version
                cursor.execute('SELECT sqlite_version()')
                info['sqlite_version'] = cursor.fetchone()[0]
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting database info: {e}")
            return {
                'database_path': self.db_path,
                'error': str(e)
            }
    
    def backup_database(self, backup_path: str) -> bool:
        """
        Create a backup of the database.
        
        Args:
            backup_path: Path to save the backup file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            shutil.copy2(self.db_path, backup_path)
            self.logger.info(f"Database backed up to: {backup_path}")
            return True
        except Exception as e:
            self.logger.error(f"Error backing up database: {e}")
            return False


# =============================================================================
# COUNTER DATABASE
# =============================================================================

class CounterDatabase:
    """
    Dedicated database for counter system - separate from test results for performance.
    
    Features:
    - Global counter state management
    - Complete scan history with duplicate detection
    - Override audit trail
    - Automatic backup and archiving
    - Thread-safe operations
    """
    
    def __init__(self, db_path: str = "data/counter.db"):
        """
        Initialize the counter database.
        
        Args:
            db_path: Path to the counter database file
        """
        self.logger = logging.getLogger('CounterDatabase')
        self.db_path = db_path
        self._lock = threading.RLock()
        
        # Ensure data directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
        self.logger.info(f"Counter database initialized: {db_path}")
    
    def _init_database(self):
        """Create database tables and indexes if they don't exist."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                # Enable WAL mode for better concurrency
                cursor.execute("PRAGMA journal_mode=WAL;")
                cursor.execute("PRAGMA synchronous=NORMAL;")
                cursor.execute("PRAGMA wal_autocheckpoint=1000;")
                cursor.execute("PRAGMA foreign_keys=ON;")
                
                # Table 1: counter_state (single row - global state)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS counter_state (
                        id INTEGER PRIMARY KEY CHECK (id = 1),
                        current_counter INTEGER NOT NULL DEFAULT 0,
                        last_barcode TEXT,
                        last_reference_id TEXT,
                        reset_pending BOOLEAN NOT NULL DEFAULT 0,
                        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        scan_count INTEGER NOT NULL DEFAULT 0,
                        version INTEGER NOT NULL DEFAULT 1
                    )
                """)
                
                # Initialize counter_state if empty
                cursor.execute("SELECT COUNT(*) FROM counter_state")
                if cursor.fetchone()[0] == 0:
                    cursor.execute("""
                        INSERT INTO counter_state 
                        (id, current_counter, last_barcode, last_reference_id, reset_pending, scan_count, version)
                        VALUES (1, 0, NULL, NULL, 0, 0, 1)
                    """)
                    self.logger.info("Initialized counter_state with counter = 0")
                
                # Table 2: scan_history (one record per scan)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS scan_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        barcode TEXT UNIQUE NOT NULL,
                        reference_id TEXT NOT NULL,
                        counter_value INTEGER NOT NULL,
                        scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        user_id TEXT,
                        username TEXT,
                        override_applied BOOLEAN NOT NULL DEFAULT 0,
                        override_reason TEXT,
                        test_result_id INTEGER,
                        test_result TEXT,
                        reset_event BOOLEAN NOT NULL DEFAULT 0,
                        created_at INTEGER NOT NULL
                    )
                """)
                
                # Indexes for scan_history
                cursor.execute("""
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_scan_barcode 
                    ON scan_history(barcode)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_counter 
                    ON scan_history(counter_value)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_time 
                    ON scan_history(scanned_at DESC)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_reference 
                    ON scan_history(reference_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_user 
                    ON scan_history(user_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_scan_override 
                    ON scan_history(override_applied) WHERE override_applied = 1
                """)
                
                # Table 3: counter_overrides (one record per override)
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS counter_overrides (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        barcode TEXT NOT NULL,
                        override_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        override_user_id TEXT NOT NULL,
                        override_username TEXT NOT NULL,
                        reason TEXT NOT NULL,
                        comment TEXT,
                        original_error TEXT NOT NULL,
                        expected_counter INTEGER,
                        scanned_counter INTEGER,
                        test_result_id INTEGER,
                        created_at INTEGER NOT NULL
                    )
                """)
                
                # Indexes for counter_overrides
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_user 
                    ON counter_overrides(override_user_id)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_time 
                    ON counter_overrides(override_timestamp DESC)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_barcode 
                    ON counter_overrides(barcode)
                """)
                cursor.execute("""
                    CREATE INDEX IF NOT EXISTS idx_override_reason 
                    ON counter_overrides(reason)
                """)
                
                conn.commit()
                self.logger.info("Counter database schema initialized successfully")
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error initializing database: {e}")
                raise
            finally:
                conn.close()
    
    def get_counter_state(self) -> Dict[str, Any]:
        """Get the current global counter state."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    SELECT current_counter, last_barcode, last_reference_id, 
                           reset_pending, last_updated, scan_count, version
                    FROM counter_state WHERE id = 1
                """)
                
                row = cursor.fetchone()
                if row:
                    return {
                        'current_counter': row['current_counter'],
                        'last_barcode': row['last_barcode'],
                        'last_reference_id': row['last_reference_id'],
                        'reset_pending': bool(row['reset_pending']),
                        'last_updated': row['last_updated'],
                        'scan_count': row['scan_count'],
                        'version': row['version']
                    }
                else:
                    self.logger.error("Counter state row missing!")
                    return {
                        'current_counter': 0,
                        'last_barcode': None,
                        'last_reference_id': None,
                        'reset_pending': False,
                        'last_updated': None,
                        'scan_count': 0,
                        'version': 1
                    }
            finally:
                conn.close()
    
    def update_counter_state(self, new_counter: int, barcode: str, 
                           reference_id: str, expected_version: int) -> bool:
        """Update the global counter state with optimistic locking."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                # Check for automatic reset (99999 -> 00001)
                reset_pending = (new_counter >= 99999)
                if reset_pending:
                    new_counter = 0  # Will be incremented to 1 on next scan
                    self.logger.info("Counter reached 99999 - automatic reset to 00000")
                
                # Update with version check (optimistic locking)
                cursor.execute("""
                    UPDATE counter_state 
                    SET current_counter = ?,
                        last_barcode = ?,
                        last_reference_id = ?,
                        reset_pending = ?,
                        last_updated = CURRENT_TIMESTAMP,
                        scan_count = scan_count + 1,
                        version = version + 1
                    WHERE id = 1 AND version = ?
                """, (new_counter, barcode, reference_id, reset_pending, expected_version))
                
                if cursor.rowcount == 0:
                    # Version conflict - another scan occurred
                    self.logger.warning(f"Version conflict updating counter state (expected v{expected_version})")
                    conn.rollback()
                    return False
                
                conn.commit()
                self.logger.debug(f"Counter updated: {new_counter}, barcode: {barcode}")
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error updating counter state: {e}")
                return False
            finally:
                conn.close()
    
    def reset_counter(self, admin_user: str, reason: str = "Manual reset") -> bool:
        """Manually reset the counter to 0 (admin only)."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                self.logger.warning(f"Manual counter reset by {admin_user}: {reason}")
                
                cursor.execute("""
                    UPDATE counter_state 
                    SET current_counter = 0,
                        reset_pending = 0,
                        last_updated = CURRENT_TIMESTAMP,
                        version = version + 1
                    WHERE id = 1
                """)
                
                conn.commit()
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error resetting counter: {e}")
                return False
            finally:
                conn.close()
    
    def add_scan_record(self, barcode: str, reference_id: str, counter_value: int,
                       user_id: str, username: str, override_applied: bool = False,
                       override_reason: Optional[str] = None, test_result_id: Optional[int] = None,
                       test_result: Optional[str] = None, reset_event: bool = False) -> bool:
        """Add a scan record to history."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                created_at = int(time.time())
                
                cursor.execute("""
                    INSERT INTO scan_history 
                    (barcode, reference_id, counter_value, user_id, username,
                     override_applied, override_reason, test_result_id, test_result,
                     reset_event, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (barcode, reference_id, counter_value, user_id, username,
                      override_applied, override_reason, test_result_id, test_result,
                      reset_event, created_at))  # type: ignore[arg-type]
                
                conn.commit()
                self.logger.debug(f"Scan record added: {barcode}")
                return True
                
            except sqlite3.IntegrityError as e:
                conn.rollback()
                if "UNIQUE constraint failed" in str(e):
                    self.logger.warning(f"Duplicate barcode detected: {barcode}")
                else:
                    self.logger.error(f"Integrity error adding scan record: {e}")
                return False
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error adding scan record: {e}")
                return False
            finally:
                conn.close()
    
    def check_barcode_exists(self, barcode: str) -> bool:
        """Check if a barcode already exists in history (duplicate detection)."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM scan_history WHERE barcode = ?
                """, (barcode,))
                
                count = cursor.fetchone()[0]
                return count > 0
                
            finally:
                conn.close()
    
    def get_scan_history(self, limit: int = 100, offset: int = 0,
                        reference_id: Optional[str] = None, user_id: Optional[str] = None,
                        override_only: bool = False) -> List[Dict[str, Any]]:
        """Get scan history with optional filtering."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            try:
                query = "SELECT * FROM scan_history WHERE 1=1"
                params = []
                
                if reference_id:
                    query += " AND reference_id = ?"
                    params.append(reference_id)
                
                if user_id:
                    query += " AND user_id = ?"
                    params.append(user_id)
                
                if override_only:
                    query += " AND override_applied = 1"
                
                query += " ORDER BY scanned_at DESC LIMIT ? OFFSET ?"
                params.extend([limit, offset])
                
                cursor.execute(query, params)
                
                return [dict(row) for row in cursor.fetchall()]
                
            finally:
                conn.close()
    
    def add_override_record(self, barcode: str, override_user_id: str,
                          override_username: str, reason: str, original_error: str,
                          expected_counter: Optional[int] = None, scanned_counter: Optional[int] = None,
                          comment: Optional[str] = None, test_result_id: Optional[int] = None) -> bool:
        """Record a quality override action."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                created_at = int(time.time())
                
                cursor.execute("""
                    INSERT INTO counter_overrides
                    (barcode, override_user_id, override_username, reason, original_error,
                     expected_counter, scanned_counter, comment, test_result_id, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (barcode, override_user_id, override_username, reason, original_error,
                      expected_counter, scanned_counter, comment, test_result_id, created_at))  # type: ignore[arg-type]
                
                conn.commit()
                self.logger.warning(f"Override recorded: {barcode} by {override_username} - {reason}")
                return True
                
            except Exception as e:
                conn.rollback()
                self.logger.error(f"Error adding override record: {e}")
                return False
            finally:
                conn.close()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get counter system statistics."""
        with self._lock:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            try:
                stats = {}
                
                # Current counter state
                state = self.get_counter_state()
                stats['current_counter'] = state['current_counter']
                stats['last_barcode'] = state['last_barcode']
                stats['total_scans'] = state['scan_count']
                
                # Today's scans
                cursor.execute("""
                    SELECT COUNT(*) FROM scan_history 
                    WHERE DATE(scanned_at) = DATE('now')
                """)
                stats['scans_today'] = cursor.fetchone()[0]
                
                # Total overrides
                cursor.execute("SELECT COUNT(*) FROM counter_overrides")
                stats['total_overrides'] = cursor.fetchone()[0]
                
                # Overrides today
                cursor.execute("""
                    SELECT COUNT(*) FROM counter_overrides 
                    WHERE DATE(override_timestamp) = DATE('now')
                """)
                stats['overrides_today'] = cursor.fetchone()[0]
                
                return stats
                
            except Exception as e:
                self.logger.error(f"Error getting statistics: {e}")
                return {}
            finally:
                conn.close()


# =============================================================================
# ADAPTER CLASSES (Backward Compatibility)
# =============================================================================

class UnifiedUserDB:
    """
    Adapter class that provides UserDB interface using unified database.
    
    This class wraps the unified database and provides the same methods
    as the old UserDB class, allowing for seamless migration.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified user database adapter."""
        self.logger = logging.getLogger('UnifiedUserDB')
        self.db = get_unified_database(db_path)
        
    def authenticate_user(self, username: str, password: str) -> Optional[str]:
        """Authenticate a user with username and password."""
        if not username or not password:
            return None
            
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT r.role_name, u.id
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.username = ? AND u.password_hash = ? AND u.is_active = 1
                ''', (username, password_hash))
                
                result = cursor.fetchone()
                
                cursor.execute('''
                    INSERT INTO audit_log (user_id, username, event_type, event_category, success)
                    VALUES (?, ?, 'login', 'AUTH', ?)
                ''', (result[1] if result else None, username, 1 if result else 0))
                
                if result:
                    cursor.execute('''
                        UPDATE users SET last_login = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (result[1],))
                
                conn.commit()
                
                return result[0] if result else None
                
        except Exception as e:
            self.logger.error(f"Error authenticating user: {e}")
            return None
    
    def create_user(self, username: str, id_number: str, password: str, role: str) -> bool:
        """Create or update a user."""
        try:
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    self.logger.error(f"Invalid role: {role}")
                    return False
                role_id = role_row[0]
                
                cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                existing = cursor.fetchone()
                
                if existing:
                    cursor.execute('''
                        UPDATE users 
                        SET password_hash = ?, role_id = ?, id_number = ?
                        WHERE username = ?
                    ''', (password_hash, role_id, id_number, username))
                else:
                    cursor.execute('''
                        INSERT INTO users (username, id_number, password_hash, role_id)
                        VALUES (?, ?, ?, ?)
                    ''', (username, id_number, password_hash, role_id))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error creating user: {e}")
            return False
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get information about a user."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT u.id, u.username, u.id_number, r.role_name, u.created_at, u.last_login
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    WHERE u.username = ?
                ''', (username,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row[0],
                        'username': row[1],
                        'id_number': row[2],
                        'role': row[3],
                        'created_at': row[4],
                        'last_login': row[5]
                    }
                return None
                
        except Exception as e:
            self.logger.error(f"Error getting user: {e}")
            return None
    
    def get_all_users(self) -> List[Tuple[str, str]]:
        """Get all users in the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT u.username, r.role_name
                    FROM users u
                    JOIN roles r ON u.role_id = r.id
                    ORDER BY u.username
                ''')
                return cursor.fetchall()
                
        except Exception as e:
            self.logger.error(f"Error getting all users: {e}")
            return []
    
    def reset_user_password(self, username: str, new_password: str) -> bool:
        """Reset a user's password."""
        try:
            password_hash = hashlib.sha256(new_password.encode()).hexdigest()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE users SET password_hash = ? WHERE username = ?
                ''', (password_hash, username))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error resetting password: {e}")
            return False
    
    def update_user_role(self, username: str, new_role: str) -> bool:
        """Update a user's role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (new_role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return False
                role_id = role_row[0]
                
                cursor.execute('''
                    UPDATE users SET role_id = ? WHERE username = ?
                ''', (role_id, username))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error updating user role: {e}")
            return False
    
    def delete_user(self, username: str) -> bool:
        """Delete a user."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM users WHERE username = ?', (username,))
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error deleting user: {e}")
            return False
    
    def get_role_permissions(self, role: str) -> Optional[Dict[str, Any]]:
        """Get permissions for a specific role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, level FROM roles WHERE role_name = ?
                ''', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return None
                
                role_id, level = role_row
                
                cursor.execute('''
                    SELECT permission_type, permission_value
                    FROM role_permissions
                    WHERE role_id = ?
                ''', (role_id,))
                
                permissions = {}
                tabs = []
                perms = []
                
                for perm_row in cursor.fetchall():
                    perm_type, perm_value = perm_row
                    if perm_type == 'tabs':
                        tabs = json.loads(perm_value)
                    elif perm_type == 'permissions':
                        perms = json.loads(perm_value)
                
                return {
                    'role': role,
                    'level': level,
                    'permissions': perms,
                    'tabs': tabs
                }
                
        except Exception as e:
            self.logger.error(f"Error getting role permissions: {e}")
            return None
    
    def get_all_role_permissions(self) -> Dict[str, Dict[str, Any]]:
        """Get permissions for all roles."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT id, role_name, level FROM roles')
                roles = cursor.fetchall()
                
                result = {}
                for role_id, role_name, level in roles:
                    cursor.execute('''
                        SELECT permission_type, permission_value
                        FROM role_permissions
                        WHERE role_id = ?
                    ''', (role_id,))
                    
                    tabs = []
                    perms = []
                    for perm_row in cursor.fetchall():
                        perm_type, perm_value = perm_row
                        if perm_type == 'tabs':
                            tabs = json.loads(perm_value)
                        elif perm_type == 'permissions':
                            perms = json.loads(perm_value)
                    
                    result[role_name] = {
                        'level': level,
                        'permissions': perms,
                        'tabs': tabs
                    }
                
                return result
                
        except Exception as e:
            self.logger.error(f"Error getting all role permissions: {e}")
            return {}
    
    def update_role_permissions(self, role: str, level: Optional[int] = None, 
                               permissions: Optional[List[str]] = None,
                               tabs: Optional[List[str]] = None) -> bool:
        """Update permissions for a specific role."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT id FROM roles WHERE role_name = ?', (role,))
                role_row = cursor.fetchone()
                if not role_row:
                    return False
                role_id = role_row[0]
                
                if level is not None:
                    cursor.execute('UPDATE roles SET level = ? WHERE id = ?', (level, role_id))
                
                if permissions is not None:
                    cursor.execute('''
                        INSERT OR REPLACE INTO role_permissions (role_id, permission_type, permission_value)
                        VALUES (?, 'permissions', ?)
                    ''', (role_id, json.dumps(permissions)))
                
                if tabs is not None:
                    cursor.execute('''
                        INSERT OR REPLACE INTO role_permissions (role_id, permission_type, permission_value)
                        VALUES (?, 'tabs', ?)
                    ''', (role_id, json.dumps(tabs)))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error updating role permissions: {e}")
            return False


class UnifiedReferenceDB:
    """
    Adapter class that provides ReferenceDatabase interface using unified database.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified reference database adapter."""
        self.logger = logging.getLogger('UnifiedReferenceDB')
        # Ensure logger has at least INFO level
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)
        self.db = get_unified_database(db_path)
    
    def save_reference(self, barcode: str, chamber_settings: List[Dict[str, Any]], 
                      test_duration: int = 90) -> bool:
        """Save a reference profile to the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (barcode,))
                existing = cursor.fetchone()
                
                if existing:
                    reference_id = existing[0]
                    cursor.execute('''
                        UPDATE test_references 
                        SET test_duration = ?, last_modified = CURRENT_TIMESTAMP
                        WHERE id = ?
                    ''', (test_duration, reference_id))
                    
                    cursor.execute('''
                        DELETE FROM reference_chamber_settings WHERE reference_id = ?
                    ''', (reference_id,))
                else:
                    cursor.execute('''
                        INSERT INTO test_references (barcode, test_duration)
                        VALUES (?, ?)
                    ''', (barcode, test_duration))
                    reference_id = cursor.lastrowid
                
                for i, settings in enumerate(chamber_settings, 1):
                    cursor.execute('''
                        INSERT INTO reference_chamber_settings
                        (reference_id, chamber_number, pressure_target, pressure_threshold,
                         pressure_tolerance, is_enabled)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (reference_id, i, 
                          settings['pressure_target'],
                          settings['pressure_threshold'],
                          settings['pressure_tolerance'],
                          1 if settings['enabled'] else 0))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving reference: {e}")
            return False
    
    def load_reference(self, barcode: str) -> Optional[Dict[str, Any]]:
        """Load a reference profile from the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Try to find by barcode first
                cursor.execute('''
                    SELECT id, test_duration, barcode
                    FROM test_references
                    WHERE barcode = ? AND is_active = 1
                ''', (barcode,))
                
                ref_row = cursor.fetchone()
                if not ref_row:
                    # Check if reference exists but is inactive
                    cursor.execute('''
                        SELECT id, barcode FROM test_references WHERE barcode = ?
                    ''', (barcode,))
                    inactive_ref = cursor.fetchone()
                    if inactive_ref:
                        msg = f"Reference '{barcode}' exists but is inactive (is_active = 0)"
                        self.logger.warning(msg)
                        print(f"WARNING: {msg}")  # Also print for visibility
                    else:
                        # List available references for debugging - use INFO level so it's always visible
                        cursor.execute('''
                            SELECT barcode FROM test_references WHERE is_active = 1 LIMIT 10
                        ''')
                        available = [row[0] for row in cursor.fetchall()]
                        if available:
                            msg = (
                                f"Reference '{barcode}' not found. "
                                f"Available active references: {', '.join(available)}"
                            )
                            self.logger.info(msg)
                            print(f"INFO: {msg}")  # Also print for visibility
                        else:
                            msg = (
                                f"Reference '{barcode}' not found. "
                                f"No active references found in database."
                            )
                            self.logger.warning(msg)
                            print(f"WARNING: {msg}")  # Also print for visibility
                    return None
                
                reference_id, test_duration, actual_barcode = ref_row
                
                cursor.execute('''
                    UPDATE test_references SET last_used = CURRENT_TIMESTAMP
                    WHERE id = ?
                ''', (reference_id,))
                
                cursor.execute('''
                    SELECT chamber_number, pressure_target, pressure_threshold,
                           pressure_tolerance, is_enabled
                    FROM reference_chamber_settings
                    WHERE reference_id = ?
                    ORDER BY chamber_number
                ''', (reference_id,))
                
                chambers = []
                for row in cursor.fetchall():
                    chambers.append({
                        'pressure_target': row[1],
                        'pressure_threshold': row[2],
                        'pressure_tolerance': row[3],
                        'enabled': bool(row[4])
                    })
                
                conn.commit()
                
                return {
                    'barcode': actual_barcode,  # Use actual barcode from database
                    'test_duration': test_duration,
                    'chambers': chambers
                }
                
        except Exception as e:
            self.logger.error(f"Error loading reference: {e}")
            return None
    
    def get_all_references(self) -> List[Dict[str, Any]]:
        """Get all reference profiles from the database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, barcode, test_duration, created_at, last_used
                    FROM test_references
                    WHERE is_active = 1
                    ORDER BY last_used DESC
                ''')
                
                references = []
                for row in cursor.fetchall():
                    ref_id, barcode, test_duration, created_at, last_used = row
                    
                    cursor.execute('''
                        SELECT chamber_number, pressure_target, pressure_threshold,
                               pressure_tolerance, is_enabled
                        FROM reference_chamber_settings
                        WHERE reference_id = ?
                        ORDER BY chamber_number
                    ''', (ref_id,))
                    
                    chambers = []
                    for ch_row in cursor.fetchall():
                        chambers.append({
                            'pressure_target': ch_row[1],
                            'pressure_threshold': ch_row[2],
                            'pressure_tolerance': ch_row[3],
                            'enabled': bool(ch_row[4])
                        })
                    
                    references.append({
                        'barcode': barcode,
                        'test_duration': test_duration,
                        'created_at': created_at,
                        'last_used': last_used,
                        'chambers': chambers
                    })
                
                return references
                
        except Exception as e:
            self.logger.error(f"Error getting all references: {e}")
            return []
    
    def delete_reference(self, barcode: str) -> bool:
        """Delete a reference profile."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE test_references SET is_active = 0
                    WHERE barcode = ?
                ''', (barcode,))
                
                conn.commit()
                return cursor.rowcount > 0
                
        except Exception as e:
            self.logger.error(f"Error deleting reference: {e}")
            return False
    
    def reference_exists(self, barcode: str) -> bool:
        """Check if a reference exists."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT 1 FROM test_references 
                    WHERE barcode = ? AND is_active = 1
                ''', (barcode,))
                return cursor.fetchone() is not None
                
        except Exception as e:
            self.logger.error(f"Error checking reference existence: {e}")
            return False


class UnifiedCalibrationDB:
    """
    Adapter class that provides CalibrationDatabase interface using unified database.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the unified calibration database adapter."""
        self.logger = logging.getLogger('UnifiedCalibrationDB')
        self.db = get_unified_database(db_path)
    
    def save_chamber_offset(self, chamber_id: int, offset: float) -> bool:
        """
        Save an offset value for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
            offset: Offset value in mbar
        """
        try:
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO calibration_events (calibration_type, notes)
                    VALUES ('offset', 'Automated chamber offset calibration')
                ''')
                event_id = cursor.lastrowid
                
                cursor.execute('''
                    UPDATE chamber_offsets 
                    SET is_active = 0
                    WHERE chamber_number = ? AND is_active = 1
                ''', (chamber_number,))
                
                cursor.execute('''
                    INSERT INTO chamber_offsets
                    (calibration_event_id, chamber_number, offset_value, is_active)
                    VALUES (?, ?, ?, 1)
                ''', (event_id, chamber_number, offset))
                
                conn.commit()
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving chamber offset: {e}")
            return False
    
    def get_active_chamber_offset(self, chamber_id: int) -> Optional[float]:
        """
        Get the active offset for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
        """
        try:
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT offset_value
                    FROM chamber_offsets
                    WHERE chamber_number = ? AND is_active = 1
                    ORDER BY applied_at DESC
                    LIMIT 1
                ''', (chamber_number,))
                
                row = cursor.fetchone()
                return row[0] if row else None
                
        except Exception as e:
            self.logger.error(f"Error getting active chamber offset: {e}")
            return None
    
    def get_chamber_offset_history(self, chamber_id: int, limit: int = 10) -> List[dict]:
        """
        Get offset history for a chamber.
        
        Args:
            chamber_id: 0-based chamber index (0, 1, 2)
            limit: Maximum number of history entries to return
        """
        try:
            chamber_number = chamber_id + 1
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT offset_value, applied_at, is_active
                    FROM chamber_offsets
                    WHERE chamber_number = ?
                    ORDER BY applied_at DESC
                    LIMIT ?
                ''', (chamber_number, limit))
                
                offsets = []
                for row in cursor.fetchall():
                    offsets.append({
                        'offset': row[0],
                        'date': datetime.fromisoformat(row[1]),
                        'is_active': bool(row[2])
                    })
                
                return offsets
                
        except Exception as e:
            self.logger.error(f"Error getting chamber offset history: {e}")
            return []


class UnifiedTestResultDB:
    """
    Adapter class that provides TestResultDatabase interface using unified database.
    
    This adapter maps the old test_results/chamber_results schema to the new
    test_runs/chamber_test_results schema in the unified database.
    """
    
    MAX_RECORDS = 1000
    
    def __init__(self, db_path: Optional[str] = None, max_records: int = MAX_RECORDS):
        """Initialize the unified test result database adapter."""
        self.logger = logging.getLogger('UnifiedTestResultDB')
        self._setup_logger()
        self.db = get_unified_database(db_path)
        self.max_records = max_records
        self.db_path = self.db.db_path
        self.logger.info(f"UnifiedTestResultDB initialized with max {max_records} records")
    
    def _setup_logger(self):
        """Configure logging for the adapter."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def save_test_result(self, record: Dict[str, Any]) -> bool:
        """Save a test result to the unified database."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                operator_id = record.get('operator_id', 'N/A')
                if isinstance(operator_id, str) and operator_id != 'N/A':
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        operator_id = 1
                elif operator_id == 'N/A':
                    operator_id = 1
                
                reference_barcode = record.get('reference', 'N/A')
                reference_id = None
                if reference_barcode and reference_barcode != 'N/A':
                    cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (reference_barcode,))
                    ref_row = cursor.fetchone()
                    if ref_row:
                        reference_id = ref_row[0]
                
                cursor.execute('''
                    INSERT INTO test_runs 
                    (timestamp, operator_id, reference_id, reference_barcode, test_mode, test_duration, overall_result)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    record['timestamp'],
                    operator_id,
                    reference_id,
                    reference_barcode,
                    record.get('test_mode', 'manual'),
                    record.get('test_duration', 0),
                    1 if record.get('overall_result', False) else 0
                ))
                
                test_run_id = cursor.lastrowid
                
                for chamber in record.get('chambers', []):
                    chamber_id = chamber.get('chamber_id', 0)
                    chamber_number = chamber_id + 1 if chamber_id < 3 else chamber_id
                    
                    cursor.execute('''
                        INSERT INTO chamber_test_results
                        (test_run_id, chamber_number, is_enabled, pressure_target,
                         pressure_threshold, pressure_tolerance, final_pressure, result)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        test_run_id,
                        chamber_number,
                        1 if chamber.get('enabled', False) else 0,
                        chamber.get('pressure_target', 0.0),
                        chamber.get('pressure_threshold', 0.0),
                        chamber.get('pressure_tolerance', 0.0),
                        chamber.get('final_pressure', 0.0),
                        1 if chamber.get('result', False) else 0
                    ))
                
                cursor.execute('SELECT COUNT(*) FROM test_runs')
                total = cursor.fetchone()[0]
                
                if total > self.max_records:
                    overflow = total - self.max_records
                    self.logger.info(f"Rotating {overflow} old test records")
                    
                    cursor.execute('''
                        DELETE FROM test_runs
                        WHERE id IN (
                            SELECT id FROM test_runs
                            ORDER BY timestamp ASC, id ASC
                            LIMIT ?
                        )
                    ''', (overflow,))
                
                conn.commit()
                self.logger.info(f"Saved test result with ID {test_run_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving test result: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _convert_row_to_dict(self, test_row: tuple, chambers: List[tuple]) -> Dict[str, Any]:
        """Convert database rows to the expected dictionary format."""
        test_id, timestamp, operator_id, reference_id, reference_barcode, test_mode, test_duration, overall_result = test_row[:8]
        
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT username FROM users WHERE id = ?', (operator_id,))
                user_row = cursor.fetchone()
                operator_name = user_row[0] if user_row else 'N/A'
        except:
            operator_name = 'N/A'
        
        return {
            'id': test_id,
            'timestamp': timestamp,
            'operator_id': str(operator_id),
            'operator_name': operator_name,
            'reference': reference_barcode or 'N/A',
            'test_mode': test_mode,
            'test_duration': test_duration,
            'overall_result': bool(overall_result),
            'chambers': [
                {
                    'chamber_id': chamber[1] - 1,
                    'enabled': bool(chamber[2]),
                    'pressure_target': chamber[3],
                    'pressure_threshold': chamber[4],
                    'pressure_tolerance': chamber[5],
                    'final_pressure': chamber[6],
                    'result': bool(chamber[7])
                }
                for chamber in chambers
            ]
        }
    
    def get_all_results(self) -> List[Dict[str, Any]]:
        """Get all test results."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    ORDER BY timestamp ASC, id ASC
                ''')
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting all results: {e}")
            return []
    
    def get_recent_results(self, count: int = 10) -> List[Dict[str, Any]]:
        """Get most recent test results."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    ORDER BY timestamp DESC, id DESC
                    LIMIT ?
                ''', (count,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting recent results: {e}")
            return []
    
    def get_results_by_operator(self, operator_id: str) -> List[Dict[str, Any]]:
        """Get results for a specific operator."""
        try:
            if isinstance(operator_id, str) and operator_id != 'N/A':
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        return []
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE operator_id = ?
                    ORDER BY timestamp DESC, id DESC
                ''', (operator_id,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by operator: {e}")
            return []
    
    def get_results_by_reference(self, reference: str) -> List[Dict[str, Any]]:
        """Get results for a specific reference."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE reference_barcode = ?
                    ORDER BY timestamp DESC, id DESC
                ''', (reference,))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by reference: {e}")
            return []
    
    def get_results_by_date_range(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Get results within a date range."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, timestamp, operator_id, reference_id, reference_barcode,
                           test_mode, test_duration, overall_result
                    FROM test_runs
                    WHERE timestamp BETWEEN ? AND ?
                    ORDER BY timestamp DESC, id DESC
                ''', (start_date, end_date))
                
                results = []
                for test_row in cursor.fetchall():
                    test_id = test_row[0]
                    
                    cursor.execute('''
                        SELECT test_run_id, chamber_number, is_enabled, pressure_target,
                               pressure_threshold, pressure_tolerance, final_pressure, result
                        FROM chamber_test_results
                        WHERE test_run_id = ?
                        ORDER BY chamber_number
                    ''', (test_id,))
                    
                    chambers = cursor.fetchall()
                    results.append(self._convert_row_to_dict(test_row, chambers))
                
                return results
                
        except Exception as e:
            self.logger.error(f"Error getting results by date range: {e}")
            return []
    
    def get_test_statistics(self) -> Dict[str, Any]:
        """Get overall test statistics."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM test_runs')
                total_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE overall_result = 1')
                passed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE overall_result = 0')
                failed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT MAX(timestamp) FROM test_runs')
                last_test_time = cursor.fetchone()[0]
                
                return {
                    'total_tests': total_tests,
                    'passed_tests': passed_tests,
                    'failed_tests': failed_tests,
                    'pass_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0,
                    'last_test_time': last_test_time
                }
                
        except Exception as e:
            self.logger.error(f"Error getting test statistics: {e}")
            return {
                'total_tests': 0,
                'passed_tests': 0,
                'failed_tests': 0,
                'pass_rate': 0,
                'last_test_time': None
            }
    
    def get_operator_statistics(self, operator_id: str) -> Dict[str, Any]:
        """Get statistics for a specific operator."""
        try:
            if isinstance(operator_id, str) and operator_id != 'N/A':
                with self.db.get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute('SELECT id FROM users WHERE username = ?', (operator_id,))
                    user_row = cursor.fetchone()
                    if user_row:
                        operator_id = user_row[0]
                    else:
                        return {'total_tests': 0, 'passed_tests': 0, 'failed_tests': 0, 'pass_rate': 0}
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ?', (operator_id,))
                total_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ? AND overall_result = 1', (operator_id,))
                passed_tests = cursor.fetchone()[0]
                
                cursor.execute('SELECT COUNT(*) FROM test_runs WHERE operator_id = ? AND overall_result = 0', (operator_id,))
                failed_tests = cursor.fetchone()[0]
                
                return {
                    'total_tests': total_tests,
                    'passed_tests': passed_tests,
                    'failed_tests': failed_tests,
                    'pass_rate': (passed_tests / total_tests * 100) if total_tests > 0 else 0
                }
                
        except Exception as e:
            self.logger.error(f"Error getting operator statistics: {e}")
            return {'total_tests': 0, 'passed_tests': 0, 'failed_tests': 0, 'pass_rate': 0}
    
    def delete_old_records(self, days_old: int = 90) -> int:
        """Delete records older than specified days."""
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_old)).isoformat()
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM test_runs WHERE timestamp < ?', (cutoff_date,))
                deleted_count = cursor.rowcount
                conn.commit()
                
                self.logger.info(f"Deleted {deleted_count} old test records")
                return deleted_count
                
        except Exception as e:
            self.logger.error(f"Error deleting old records: {e}")
            return 0
    
    def vacuum_database(self) -> bool:
        """Vacuum the database to reclaim space."""
        try:
            with self.db.get_connection() as conn:
                conn.execute('VACUUM')
            self.logger.info("Database vacuumed successfully")
            return True
        except Exception as e:
            self.logger.error(f"Error vacuuming database: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """Get database information."""
        return self.db.get_database_info()
    
    def export_to_json(self, filepath: str, test_ids: Optional[List[int]] = None) -> bool:
        """Export test results to JSON file."""
        try:
            results = self.get_all_results() if test_ids is None else [
                r for r in self.get_all_results() if r['id'] in test_ids
            ]
            
            with open(filepath, 'w') as f:
                json.dump(results, f, indent=2)
            
            self.logger.info(f"Exported {len(results)} test results to {filepath}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting to JSON: {e}")
            return False
    
    def import_from_json(self, filepath: str) -> int:
        """Import test results from JSON file."""
        try:
            with open(filepath, 'r') as f:
                results = json.load(f)
            
            imported_count = 0
            for result in results:
                if self.save_test_result(result):
                    imported_count += 1
            
            self.logger.info(f"Imported {imported_count} test results from {filepath}")
            return imported_count
            
        except Exception as e:
            self.logger.error(f"Error importing from JSON: {e}")
            return 0


# =============================================================================
# MIGRATION TOOL
# =============================================================================

class DatabaseMigration:
    """
    Manager for migrating from old database structure to unified database.
    """
    
    def __init__(self, data_dir: Optional[str] = None):
        """Initialize the migration manager."""
        self.logger = logging.getLogger('DatabaseMigration')
        self._setup_logger()
        
        if data_dir is None:
            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
            data_dir = os.path.join(base_dir, "data")
        
        self.data_dir = data_dir
        
        # Old database paths
        self.old_user_db = os.path.join(data_dir, "techmac_users.db")
        self.old_test_results_db = os.path.join(data_dir, "test_results.db")
        
        desktop_path = os.path.expanduser("~/Desktop")
        self.old_reference_db = self._find_database(
            [os.path.join(desktop_path, "techmac_reference.db"),
             os.path.join(data_dir, "techmac_reference.db")]
        )
        self.old_calibration_db = self._find_database(
            [os.path.join(desktop_path, "techmac_calibration.db"),
             os.path.join(data_dir, "techmac_calibration.db")]
        )
        
        self.old_settings_csv = os.path.join(desktop_path, "techmac_settings.csv")
        if not os.path.exists(self.old_settings_csv):
            self.old_settings_csv = None
        
        self.backup_dir = os.path.join(data_dir, "migration_backup")
        
        self.logger.info("Database migration manager initialized")
    
    def _setup_logger(self):
        """Configure logging for the migration manager."""
        handler = logging.StreamHandler()
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
        
        self.logger.setLevel(logging.INFO)
    
    def _find_database(self, paths: List[str]) -> Optional[str]:
        """Find a database file from a list of possible paths."""
        for path in paths:
            if os.path.exists(path):
                return path
        return None
    
    def check_migration_needed(self) -> Tuple[bool, Dict[str, Any]]:
        """Check if migration is needed and what databases are available."""
        status = {
            'user_db_exists': os.path.exists(self.old_user_db),
            'test_results_db_exists': os.path.exists(self.old_test_results_db),
            'reference_db_exists': self.old_reference_db is not None,
            'calibration_db_exists': self.old_calibration_db is not None,
            'settings_csv_exists': self.old_settings_csv is not None,
            'unified_db_exists': os.path.exists(os.path.join(self.data_dir, "techmac_unified.db"))
        }
        
        migration_needed = (
            (status['user_db_exists'] or status['test_results_db_exists'] or
             status['reference_db_exists'] or status['calibration_db_exists']) and
            not status['unified_db_exists']
        )
        
        return migration_needed, status
    
    def create_backup(self) -> bool:
        """Create backups of all existing databases and settings."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"{self.backup_dir}_{timestamp}"
            os.makedirs(backup_path, exist_ok=True)
            
            self.logger.info(f"Creating backup in: {backup_path}")
            
            backups_created = 0
            
            if os.path.exists(self.old_user_db):
                shutil.copy2(self.old_user_db, os.path.join(backup_path, "techmac_users.db"))
                backups_created += 1
                self.logger.info("Backed up user database")
            
            if os.path.exists(self.old_test_results_db):
                shutil.copy2(self.old_test_results_db, os.path.join(backup_path, "test_results.db"))
                backups_created += 1
                self.logger.info("Backed up test results database")
            
            if self.old_reference_db:
                shutil.copy2(self.old_reference_db, os.path.join(backup_path, "techmac_reference.db"))
                backups_created += 1
                self.logger.info("Backed up reference database")
            
            if self.old_calibration_db:
                shutil.copy2(self.old_calibration_db, os.path.join(backup_path, "techmac_calibration.db"))
                backups_created += 1
                self.logger.info("Backed up calibration database")
            
            if self.old_settings_csv:
                shutil.copy2(self.old_settings_csv, os.path.join(backup_path, "techmac_settings.csv"))
                backups_created += 1
                self.logger.info("Backed up settings CSV")
            
            manifest = {
                'backup_date': datetime.now().isoformat(),
                'files_backed_up': backups_created,
                'backup_path': backup_path
            }
            
            with open(os.path.join(backup_path, "backup_manifest.json"), 'w') as f:
                json.dump(manifest, f, indent=2)
            
            self.logger.info(f"Backup completed: {backups_created} files backed up")
            return True
            
        except Exception as e:
            self.logger.error(f"Error creating backup: {e}")
            return False
    
    def migrate_users(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """Migrate users from old user database to unified database."""
        if not os.path.exists(self.old_user_db):
            self.logger.warning("Old user database not found, skipping user migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating users...")
            
            role_map = {
                'ADMIN': 1,
                'MAINTENANCE': 2,
                'OPERATOR': 3,
                'NONE': 4
            }
            
            old_conn = sqlite3.connect(self.old_user_db)
            old_cursor = old_conn.cursor()
            
            try:
                old_cursor.execute('''
                    SELECT username, id_number, password_hash, role, created_at, last_login
                    FROM users
                ''')
                users = old_cursor.fetchall()
            except sqlite3.OperationalError:
                old_cursor.execute('''
                    SELECT username, password_hash, role, created_at, last_login
                    FROM users
                ''')
                users = [(u[0], u[0], u[1], u[2], u[3], u[4]) for u in old_cursor.fetchall()]
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for user in users:
                    try:
                        username = user[0]
                        id_number = user[1] if user[1] else username
                        password_hash = user[2]
                        role = user[3]
                        created_at = user[4]
                        last_login = user[5]
                        
                        role_id = role_map.get(role, 3)
                        
                        cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
                        existing = cursor.fetchone()
                        
                        if existing:
                            continue
                        
                        cursor.execute('''
                            INSERT INTO users (username, id_number, password_hash, role_id, created_at, last_login)
                            VALUES (?, ?, ?, ?, ?, ?)
                        ''', (username, id_number, password_hash, role_id, created_at, last_login))
                        
                        migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating user {user[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"User migration completed: {migrated_count} users migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during user migration: {e}")
            return 0, 1
    
    def migrate_test_results(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """Migrate test results from old database to unified database."""
        if not os.path.exists(self.old_test_results_db):
            self.logger.warning("Old test results database not found, skipping test results migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating test results...")
            
            old_conn = sqlite3.connect(self.old_test_results_db)
            old_cursor = old_conn.cursor()
            
            old_cursor.execute('''
                SELECT id, timestamp, operator_id, operator_name, reference, 
                       test_mode, test_duration, overall_result
                FROM test_results
            ''')
            test_results = old_cursor.fetchall()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for test in test_results:
                    try:
                        old_test_id = test[0]
                        timestamp = test[1]
                        operator_id_str = test[2]
                        reference_barcode = test[4]
                        test_mode = test[5]
                        test_duration = test[6]
                        overall_result = test[7]
                        
                        cursor.execute('SELECT id FROM users WHERE username = ? OR id_number = ?', 
                                     (operator_id_str, operator_id_str))
                        operator = cursor.fetchone()
                        operator_id = operator[0] if operator else 1
                        
                        reference_id = None
                        if reference_barcode and reference_barcode != 'N/A':
                            cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (reference_barcode,))
                            ref = cursor.fetchone()
                            reference_id = ref[0] if ref else None
                        
                        cursor.execute('''
                            INSERT INTO test_runs 
                            (timestamp, operator_id, reference_id, reference_barcode, 
                             test_mode, test_duration, overall_result)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (timestamp, operator_id, reference_id, reference_barcode,
                             test_mode, test_duration, overall_result))
                        
                        new_test_id = cursor.lastrowid
                        
                        old_cursor.execute('''
                            SELECT chamber_id, enabled, pressure_target, pressure_threshold,
                                   pressure_tolerance, final_pressure, result
                            FROM chamber_results
                            WHERE test_id = ?
                        ''', (old_test_id,))
                        chamber_results = old_cursor.fetchall()
                        
                        for chamber in chamber_results:
                            cursor.execute('''
                                INSERT INTO chamber_test_results
                                (test_run_id, chamber_number, is_enabled, pressure_target,
                                 pressure_threshold, pressure_tolerance, final_pressure, result)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (new_test_id, chamber[0], chamber[1], chamber[2],
                                 chamber[3], chamber[4], chamber[5], chamber[6]))
                        
                        migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating test {test[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            old_conn.close()
            
            self.logger.info(f"Test results migration completed: {migrated_count} tests migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during test results migration: {e}")
            return 0, 1
    
    def migrate_references(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """Migrate reference profiles from old database to unified database."""
        if not self.old_reference_db:
            self.logger.warning("Old reference database not found, skipping reference migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating references...")
            
            old_conn = sqlite3.connect(self.old_reference_db)
            old_cursor = old_conn.cursor()
            
            old_cursor.execute('''
                SELECT barcode, 
                       ch1_pressure_target, ch1_pressure_threshold, ch1_pressure_tolerance, ch1_enabled,
                       ch2_pressure_target, ch2_pressure_threshold, ch2_pressure_tolerance, ch2_enabled,
                       ch3_pressure_target, ch3_pressure_threshold, ch3_pressure_tolerance, ch3_enabled,
                       test_duration, created_at, last_used
                FROM ref_table
            ''')
            references = old_cursor.fetchall()
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                for ref in references:
                    try:
                        barcode = ref[0]
                        test_duration = ref[13]
                        created_at = ref[14]
                        last_used = ref[15]
                        
                        cursor.execute('SELECT id FROM test_references WHERE barcode = ?', (barcode,))
                        existing = cursor.fetchone()
                        
                        if existing:
                            continue
                        
                        cursor.execute('''
                            INSERT INTO test_references (barcode, test_duration, created_at, last_used)
                            VALUES (?, ?, ?, ?)
                        ''', (barcode, test_duration, created_at, last_used))
                        
                        reference_id = cursor.lastrowid
                        
                        chambers = [
                            (1, ref[1], ref[2], ref[3], ref[4]),
                            (2, ref[5], ref[6], ref[7], ref[8]),
                            (3, ref[9], ref[10], ref[11], ref[12])
                        ]
                        
                        for chamber in chambers:
                            cursor.execute('''
                                INSERT INTO reference_chamber_settings
                                (reference_id, chamber_number, pressure_target, pressure_threshold,
                                 pressure_tolerance, is_enabled)
                                VALUES (?, ?, ?, ?, ?, ?)
                            ''', (reference_id, chamber[0], chamber[1], chamber[2], chamber[3], chamber[4]))
                        
                        # Increment count once per reference (not per chamber)
                        migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating reference {ref[0]}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Reference migration completed: {migrated_count} references migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during reference migration: {e}")
            return 0, 1
    
    def migrate_calibration(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """Migrate calibration data from old database to unified database."""
        if not self.old_calibration_db:
            self.logger.warning("Old calibration database not found, skipping calibration migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating calibration data...")
            
            old_conn = sqlite3.connect(self.old_calibration_db)
            old_cursor = old_conn.cursor()
            
            old_cursor.execute('''
                SELECT chamber_id, offset_value, offset_date, is_active
                FROM chamber_offsets
            ''')
            offsets = old_cursor.fetchall()
            
            old_conn.close()
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                events = {}
                for offset in offsets:
                    chamber_id = offset[0]
                    offset_value = offset[1]
                    offset_date = offset[2]
                    is_active = offset[3]
                    
                    if offset_date not in events:
                        events[offset_date] = []
                    
                    events[offset_date].append((chamber_id, offset_value, is_active))
                
                for date, chamber_offsets in events.items():
                    try:
                        cursor.execute('''
                            INSERT INTO calibration_events (performed_at, calibration_type, notes)
                            VALUES (?, ?, ?)
                        ''', (date, 'offset', 'Migrated from old database'))
                        
                        event_id = cursor.lastrowid
                        
                        for chamber_id, offset_value, is_active in chamber_offsets:
                            cursor.execute('''
                                INSERT INTO chamber_offsets
                                (calibration_event_id, chamber_number, offset_value, applied_at, is_active)
                                VALUES (?, ?, ?, ?, ?)
                            ''', (event_id, chamber_id, offset_value, date, is_active))
                            
                            migrated_count += 1
                        
                    except Exception as e:
                        self.logger.error(f"Error migrating calibration event {date}: {e}")
                        error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Calibration migration completed: {migrated_count} offsets migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during calibration migration: {e}")
            return 0, 1
    
    def migrate_settings(self, unified_db: UnifiedDatabase) -> Tuple[int, int]:
        """Migrate settings from CSV file to unified database."""
        if not self.old_settings_csv:
            self.logger.warning("Old settings CSV not found, skipping settings migration")
            return 0, 0
        
        try:
            self.logger.info("Migrating settings...")
            
            migrated_count = 0
            error_count = 0
            
            with unified_db.get_connection() as conn:
                cursor = conn.cursor()
                
                with open(self.old_settings_csv, 'r', newline='') as csvfile:
                    reader = csv.DictReader(csvfile)
                    
                    for row in reader:
                        try:
                            setting_key = row.get('setting', '').strip()
                            setting_value = row.get('value', '').strip()
                            
                            if not setting_key:
                                continue
                            
                            setting_type = 'string'
                            if 'enabled' in setting_key or 'require' in setting_key:
                                setting_type = 'boolean'
                            elif 'duration' in setting_key or 'timeout' in setting_key or 'target' in setting_key or 'threshold' in setting_key or 'tolerance' in setting_key:
                                setting_type = 'integer'
                            elif 'offset' in setting_key:
                                setting_type = 'float'
                            
                            if setting_key.startswith('chamber'):
                                parts = setting_key.split('_', 1)
                                if len(parts) == 2:
                                    chamber_part = parts[0]
                                    setting_name = parts[1]
                                    
                                    chamber_number = int(chamber_part.replace('chamber', ''))
                                    
                                    if setting_name == 'pressure_target':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_target = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'pressure_threshold':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_threshold = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'pressure_tolerance':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET pressure_tolerance = ? 
                                            WHERE chamber_number = ?
                                        ''', (float(setting_value), chamber_number))
                                    elif setting_name == 'enabled':
                                        cursor.execute('''
                                            UPDATE chamber_configurations 
                                            SET is_enabled = ? 
                                            WHERE chamber_number = ?
                                        ''', (int(setting_value), chamber_number))
                            else:
                                cursor.execute('''
                                    INSERT OR REPLACE INTO system_settings 
                                    (setting_key, setting_value, setting_type)
                                    VALUES (?, ?, ?)
                                ''', (setting_key, setting_value, setting_type))
                            
                            migrated_count += 1
                            
                        except Exception as e:
                            self.logger.error(f"Error migrating setting {setting_key}: {e}")
                            error_count += 1
                
                conn.commit()
            
            self.logger.info(f"Settings migration completed: {migrated_count} settings migrated, {error_count} errors")
            return migrated_count, error_count
            
        except Exception as e:
            self.logger.error(f"Error during settings migration: {e}")
            return 0, 1
    
    def perform_full_migration(self) -> Dict[str, Any]:
        """Perform a full migration of all data to the unified database."""
        self.logger.info("=" * 70)
        self.logger.info("Starting full database migration")
        self.logger.info("=" * 70)
        
        results = {
            'start_time': datetime.now().isoformat(),
            'backup_created': False,
            'users_migrated': 0,
            'test_results_migrated': 0,
            'references_migrated': 0,
            'calibration_offsets_migrated': 0,
            'settings_migrated': 0,
            'errors': 0,
            'success': False
        }
        
        try:
            # Step 1: Create backup
            self.logger.info("Step 1: Creating backup...")
            results['backup_created'] = self.create_backup()
            if not results['backup_created']:
                self.logger.error("Backup failed, aborting migration")
                return results
            
            # Step 2: Create unified database
            self.logger.info("Step 2: Creating unified database...")
            unified_db = UnifiedDatabase(os.path.join(self.data_dir, "techmac_unified.db"))
            
            # Step 3: Migrate users
            self.logger.info("Step 3: Migrating users...")
            users_migrated, users_errors = self.migrate_users(unified_db)
            results['users_migrated'] = users_migrated
            results['errors'] += users_errors
            
            # Step 4: Migrate references (before test results for FK integrity)
            self.logger.info("Step 4: Migrating references...")
            refs_migrated, refs_errors = self.migrate_references(unified_db)
            results['references_migrated'] = refs_migrated
            results['errors'] += refs_errors
            
            # Step 5: Migrate test results
            self.logger.info("Step 5: Migrating test results...")
            tests_migrated, tests_errors = self.migrate_test_results(unified_db)
            results['test_results_migrated'] = tests_migrated
            results['errors'] += tests_errors
            
            # Step 6: Migrate calibration data
            self.logger.info("Step 6: Migrating calibration data...")
            cal_migrated, cal_errors = self.migrate_calibration(unified_db)
            results['calibration_offsets_migrated'] = cal_migrated
            results['errors'] += cal_errors
            
            # Step 7: Migrate settings
            self.logger.info("Step 7: Migrating settings...")
            settings_migrated, settings_errors = self.migrate_settings(unified_db)
            results['settings_migrated'] = settings_migrated
            results['errors'] += settings_errors
            
            # Step 8: Vacuum database
            self.logger.info("Step 8: Optimizing database...")
            unified_db.vacuum()
            
            results['success'] = True
            results['end_time'] = datetime.now().isoformat()
            
            self.logger.info("=" * 70)
            self.logger.info("Migration completed successfully!")
            self.logger.info(f"Users migrated: {results['users_migrated']}")
            self.logger.info(f"Test results migrated: {results['test_results_migrated']}")
            self.logger.info(f"References migrated: {results['references_migrated']}")
            self.logger.info(f"Calibration offsets migrated: {results['calibration_offsets_migrated']}")
            self.logger.info(f"Settings migrated: {results['settings_migrated']}")
            self.logger.info(f"Total errors: {results['errors']}")
            self.logger.info("=" * 70)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Fatal error during migration: {e}")
            results['fatal_error'] = str(e)
            results['end_time'] = datetime.now().isoformat()
            return results


# =============================================================================
# SINGLETON INSTANCE
# =============================================================================

_unified_db_instance = None

def get_unified_database(db_path: Optional[str] = None) -> UnifiedDatabase:
    """
    Get the singleton instance of the unified database.
    
    Args:
        db_path: Path to the database file (only used on first call)
        
    Returns:
        UnifiedDatabase: The unified database instance
    """
    global _unified_db_instance
    if _unified_db_instance is None:
        _unified_db_instance = UnifiedDatabase(db_path)
    return _unified_db_instance


# =============================================================================
# EXPORTS
# =============================================================================

__all__ = [
    'UnifiedDatabase',
    'CounterDatabase',
    'UnifiedUserDB',
    'UnifiedReferenceDB',
    'UnifiedCalibrationDB',
    'UnifiedTestResultDB',
    'DatabaseMigration',
    'get_unified_database'
]


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    """
    Main entry point for running the database module as a script.
    
    This allows the module to be executed directly for:
    - Database initialization
    - Migration checks
    - Testing database functionality
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Multi-Chamber Test Database Module',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Initialize database
  python database.py --init
  
  # Check migration status
  python database.py --check-migration
  
  # Run full migration
  python database.py --migrate
  
  # Get database info
  python database.py --info
  
  # Test database connection
  python database.py --test
        """
    )
    
    parser.add_argument('--init', action='store_true',
                       help='Initialize the unified database')
    parser.add_argument('--check-migration', action='store_true',
                       help='Check if migration is needed')
    parser.add_argument('--migrate', action='store_true',
                       help='Run full database migration')
    parser.add_argument('--info', action='store_true',
                       help='Display database information')
    parser.add_argument('--test', action='store_true',
                       help='Test database connection and basic operations')
    parser.add_argument('--db-path', type=str, default=None,
                       help='Path to database file (default: auto-detect)')
    
    args = parser.parse_args()
    
    # If no arguments provided, show help and run test
    if not any([args.init, args.check_migration, args.migrate, args.info, args.test]):
        parser.print_help()
        args.test = True
    
    try:
        if args.init:
            print("=" * 70)
            print("Initializing Unified Database")
            print("=" * 70)
            db = UnifiedDatabase(args.db_path)
            print(f"\n✓ Database initialized successfully at: {db.db_path}")
            info = db.get_database_info()
            print(f"\nDatabase Information:")
            print(f"  Version: {info.get('version', 'N/A')}")
            print(f"  File size: {info.get('file_size', 0):,} bytes")
            print(f"  SQLite version: {info.get('sqlite_version', 'N/A')}")
        
        elif args.check_migration:
            print("=" * 70)
            print("Checking Migration Status")
            print("=" * 70)
            migration = DatabaseMigration()
            needed, status = migration.check_migration_needed()
            
            print(f"\nMigration needed: {'Yes' if needed else 'No'}")
            print(f"\nDatabase Status:")
            print(f"  User DB exists: {status['user_db_exists']}")
            print(f"  Test Results DB exists: {status['test_results_db_exists']}")
            print(f"  Reference DB exists: {status['reference_db_exists']}")
            print(f"  Calibration DB exists: {status['calibration_db_exists']}")
            print(f"  Settings CSV exists: {status['settings_csv_exists']}")
            print(f"  Unified DB exists: {status['unified_db_exists']}")
            
            if needed:
                print("\n⚠ Migration is recommended to consolidate old databases.")
        
        elif args.migrate:
            print("=" * 70)
            print("Running Database Migration")
            print("=" * 70)
            migration = DatabaseMigration()
            needed, status = migration.check_migration_needed()
            
            if not needed:
                print("\n✓ No migration needed. All databases are up to date.")
            else:
                response = input("\nProceed with migration? This will backup existing databases. (yes/no): ")
                if response.lower() in ['yes', 'y']:
                    results = migration.perform_full_migration()
                    
                    print("\n" + "=" * 70)
                    print("Migration Results")
                    print("=" * 70)
                    for key, value in results.items():
                        if key not in ['start_time', 'end_time']:
                            print(f"  {key}: {value}")
                    
                    if results.get('success'):
                        print("\n✓ Migration completed successfully!")
                    else:
                        print("\n✗ Migration completed with errors.")
                else:
                    print("Migration cancelled.")
        
        elif args.info:
            print("=" * 70)
            print("Database Information")
            print("=" * 70)
            db = get_unified_database(args.db_path)
            info = db.get_database_info()
            
            print(f"\nPath: {info['database_path']}")
            print(f"Version: {info.get('version', 'N/A')}")
            print(f"File size: {info.get('file_size', 0):,} bytes")
            print(f"SQLite version: {info.get('sqlite_version', 'N/A')}")
            
            print(f"\nTable Counts:")
            for key, value in info.items():
                if key.endswith('_count'):
                    table_name = key.replace('_count', '')
                    print(f"  {table_name}: {value:,} records")
        
        elif args.test:
            print("=" * 70)
            print("Testing Database Module")
            print("=" * 70)
            
            # Test 1: Initialize database
            print("\n[1/5] Testing database initialization...")
            db = get_unified_database(args.db_path)
            print(f"    ✓ Database initialized at: {db.db_path}")
            
            # Test 2: Get database info
            print("\n[2/5] Testing database info retrieval...")
            info = db.get_database_info()
            print(f"    ✓ Database version: {info.get('version', 'N/A')}")
            print(f"    ✓ File size: {info.get('file_size', 0):,} bytes")
            
            # Test 3: Test user adapter
            print("\n[3/5] Testing UnifiedUserDB adapter...")
            user_db = UnifiedUserDB(args.db_path)
            users = user_db.get_all_users()
            print(f"    ✓ User adapter working ({len(users)} users found)")
            
            # Test 4: Test reference adapter
            print("\n[4/5] Testing UnifiedReferenceDB adapter...")
            ref_db = UnifiedReferenceDB(args.db_path)
            references = ref_db.get_all_references()
            print(f"    ✓ Reference adapter working ({len(references)} references found)")
            
            # Test 5: Test counter database
            print("\n[5/5] Testing CounterDatabase...")
            counter_db = CounterDatabase()
            stats = counter_db.get_statistics()
            print(f"    ✓ Counter database working (counter: {stats.get('current_counter', 0)})")
            
            print("\n" + "=" * 70)
            print("✓ All tests passed! Database module is working correctly.")
            print("=" * 70)
    
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

