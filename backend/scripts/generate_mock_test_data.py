#!/usr/bin/env python3
"""
Generate mock test results for testing
Creates 50 test records with realistic data
"""
import sys
import os
import random
from datetime import datetime, timedelta

# Add backend directory to path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, backend_dir)

from database.database import UnifiedDatabase, UnifiedTestResultDB


def generate_mock_test_results(count=50):
    """Generate mock test results"""
    db = UnifiedDatabase()
    test_db = UnifiedTestResultDB()
    
    # Get available operators
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT id, username FROM users ORDER BY id')
        operators = cursor.fetchall()
        
        if not operators:
            # Create a default operator if none exists
            cursor.execute('''
                INSERT INTO users (username, password_hash, id_number, role_id, is_active)
                VALUES (?, ?, ?, ?, ?)
            ''', ('operator', 'dummy_hash', 'OP001', 1, 1))
            conn.commit()
            cursor.execute('SELECT id, username FROM users WHERE username = ?', ('operator',))
            operators = cursor.fetchall()
        
        # Get available references
        cursor.execute('SELECT id, barcode FROM test_references ORDER BY id LIMIT 10')
        references = cursor.fetchall()
    
    # Test modes (must match database constraint: 'manual', 'reference', 'calibration')
    test_modes = ['manual', 'reference', 'calibration']
    
    # Pressure targets (typical values)
    pressure_targets = [2.5, 3.0, 2.0, 2.8, 3.5]
    pressure_thresholds = [0.1, 0.15, 0.2, 0.12, 0.18]
    pressure_tolerances = [0.05, 0.08, 0.1, 0.06, 0.09]
    
    # Generate test results over the last 30 days
    base_time = datetime.now()
    
    successful_count = 0
    failed_count = 0
    
    for i in range(count):
        # Random timestamp within last 30 days
        days_ago = random.randint(0, 30)
        hours_ago = random.randint(0, 23)
        minutes_ago = random.randint(0, 59)
        timestamp = base_time - timedelta(days=days_ago, hours=hours_ago, minutes=minutes_ago)
        
        # Random operator
        operator_id, operator_name = random.choice(operators)
        
        # Random reference (70% chance of having one)
        reference_id = None
        reference_barcode = None
        if random.random() < 0.7 and references:
            ref = random.choice(references)
            reference_id = ref[0]
            reference_barcode = ref[1]
        
        # Random test mode
        test_mode = random.choice(test_modes)
        
        # Random test duration (15-90 seconds)
        test_duration = random.randint(15, 90)
        
        # Generate chamber results
        num_chambers = random.choice([2, 3])  # 2 or 3 chambers active
        chambers = []
        overall_result = True
        
        for chamber_idx in range(num_chambers):
            # Pressure target, threshold, tolerance
            target = random.choice(pressure_targets)
            threshold = random.choice(pressure_thresholds)
            tolerance = random.choice(pressure_tolerances)
            
            # Generate realistic final pressure (within tolerance for pass, outside for fail)
            # 85% pass rate
            if random.random() < 0.85:
                # Pass: final pressure within tolerance
                variance = random.uniform(-tolerance * 0.8, tolerance * 0.8)
                final_pressure = target + variance
                result = True
            else:
                # Fail: final pressure outside tolerance
                if random.random() < 0.5:
                    # Below target
                    final_pressure = target - random.uniform(tolerance * 1.1, tolerance * 2.0)
                else:
                    # Above target
                    final_pressure = target + random.uniform(tolerance * 1.1, tolerance * 2.0)
                result = False
                overall_result = False
            
            # Generate pressure readings over time
            initial_pressure = random.uniform(0.0, 0.5)
            min_pressure = min(initial_pressure, final_pressure * 0.95)
            max_pressure = max(initial_pressure, final_pressure * 1.05)
            average_pressure = (initial_pressure + final_pressure) / 2
            
            chambers.append({
                'chamber_id': chamber_idx,
                'enabled': True,
                'pressure_target': target,
                'pressure_threshold': threshold,
                'pressure_tolerance': tolerance,
                'initial_pressure': initial_pressure,
                'final_pressure': final_pressure,
                'min_pressure': min_pressure,
                'max_pressure': max_pressure,
                'average_pressure': average_pressure,
                'result': result
            })
        
        # Create test record
        test_record = {
            'timestamp': timestamp.isoformat(),
            'operator_id': operator_name,
            'reference': reference_barcode or 'N/A',
            'test_mode': test_mode,
            'test_duration': test_duration,
            'overall_result': overall_result,
            'chambers': chambers
        }
        
        # Save test result
        success = test_db.save_test_result(test_record)
        
        if success:
            if overall_result:
                successful_count += 1
            else:
                failed_count += 1
            print(f"✓ Created test {i+1}/{count}: {timestamp.strftime('%Y-%m-%d %H:%M:%S')} - {'PASS' if overall_result else 'FAIL'} - {test_mode}")
        else:
            print(f"✗ Failed to create test {i+1}/{count}")
    
    print(f"\n{'='*60}")
    print(f"Summary:")
    print(f"  Total tests created: {count}")
    print(f"  Passed: {successful_count}")
    print(f"  Failed: {failed_count}")
    print(f"{'='*60}")


if __name__ == "__main__":
    print("Generating 50 mock test results...")
    print("=" * 60)
    try:
        generate_mock_test_results(50)
        print("\n✓ Mock test data generation completed successfully!")
    except Exception as e:
        print(f"\n✗ Error generating mock data: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

