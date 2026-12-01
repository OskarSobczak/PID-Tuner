"""
Test script to verify DataFrame ambiguity fix

Course: MCEN 1030
Date: November 23, 2026
Team: Oskar Sobczak, Brody Kruger, Eli Levin
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
from pid_tuner.analysis.oscillation import analyze_oscillation_complete
from pid_tuner.analysis.tracking import calculate_tracking_metrics
import numpy as np

print("="*70)
print("TESTING DATAFRAME AMBIGUITY FIX")
print("="*70)

# Parse sample log
print("\n1. Parsing log file...")

# Find the project root (parent of tests/)
project_root = Path(__file__).parent.parent
log_path = project_root / 'data' / '0.6.bbl.csv'

if not log_path.exists():
    # Fallback to old location
    log_path = project_root / '0.6.bbl.csv'

try:
    config, data = parse_blackbox_csv(str(log_path))
    print(f"   ✓ Loaded {len(data):,} samples")
    print(f"   ✓ Duration: {(data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000:.2f} seconds")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    print(f"   Tried: {log_path}")
    sys.exit(1)

sample_rate = config.loop_freq_hz / 4

# Test each axis
for axis in ['roll', 'pitch', 'yaw']:
    print(f"\n2. Testing {axis.upper()} axis...")
    
    try:
        # Get axis data
        axis_data = get_axis_data(data, axis)
        
        if axis_data.get('gyro') is None or axis_data.get('setpoint') is None:
            print(f"   ⚠ Skipped - no data available")
            continue
        
        # Convert to numpy arrays
        gyro = np.asarray(axis_data['gyro'])
        setpoint = np.asarray(axis_data['setpoint'])
        
        print(f"   ✓ Extracted {len(gyro):,} samples")
        
        # Test tracking analysis
        print(f"   Testing tracking analysis...")
        metrics = calculate_tracking_metrics(setpoint, gyro, axis)
        print(f"   ✓ RMS Error: {metrics.rms_error:.2f}")
        
        # Test oscillation analysis (this is where the bug was)
        print(f"   Testing oscillation analysis...")
        result = analyze_oscillation_complete(gyro, setpoint, axis, sample_rate)
        
        time_result = result['time_domain']
        peaks = result['peaks']
        
        print(f"   ✓ Oscillation detected: {time_result.detected}")
        print(f"   ✓ Severity: {time_result.severity}")
        print(f"   ✓ Confidence: {time_result.confidence:.2f}")
        
        if peaks:
            print(f"   ✓ Found {len(peaks)} frequency peaks")
            print(f"   ✓ Dominant: {peaks[0][0]:.1f} Hz")
        
    except Exception as e:
        print(f"   ✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

print("\n" + "="*70)
print("✓ ALL TESTS PASSED - FIX VERIFIED!")
print("="*70)
print("\nThe DataFrame ambiguity error has been fixed.")
print("GUI should now work correctly.")
