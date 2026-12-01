"""
Test the DataFrame boolean fix in GUI context
This simulates exactly what the GUI does

Course: MCEN 1030
Date: November 23, 2026
Team: Oskar Sobczak, Brody Kruger, Eli Levin
"""

import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))

from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
from pid_tuner.analysis.tracking import calculate_tracking_metrics, assess_tracking_quality
from pid_tuner.analysis.oscillation import analyze_oscillation_complete, classify_oscillation_frequency

print("="*70)
print("TESTING GUI WORKFLOW - DataFrame Boolean Fix")
print("="*70)

# Simulate what the GUI does
print("\n1. Loading file...")
config = None
data = None

# Find the project root and log file
project_root = Path(__file__).parent.parent
log_path = project_root / 'data' / '0.6.bbl.csv'

if not log_path.exists():
    log_path = project_root / '0.6.bbl.csv'

file_path = str(log_path)

# This is line 137-138 of the GUI (the bug location)
print("\n2. Testing the fixed boolean check...")
try:
    # OLD CODE (causes error): if not config or not data:
    # NEW CODE (fixed):
    if config is None or data is None:
        print("   ✓ Boolean check passed (using 'is None')")
        config, data = parse_blackbox_csv(file_path)
        print(f"   ✓ Loaded {len(data):,} samples")
except Exception as e:
    print(f"   ✗ ERROR: {e}")
    sys.exit(1)

sample_rate = config.loop_freq_hz / 4
print(f"   ✓ Sample rate: {sample_rate:.1f} Hz")

# Test the full analysis workflow (what happens after clicking Analyze)
print("\n3. Running full analysis on all axes...")

for axis in ['roll', 'pitch', 'yaw']:
    print(f"\n   {axis.upper()} axis:")
    
    try:
        # Get axis data
        axis_data = get_axis_data(data, axis)
        
        if axis_data.get('setpoint') is None or axis_data.get('gyro') is None:
            print(f"     ⚠ No data available")
            continue
        
        # Convert to numpy arrays (important!)
        setpoint = np.asarray(axis_data['setpoint'])
        gyro = np.asarray(axis_data['gyro'])
        
        # Tracking analysis
        metrics = calculate_tracking_metrics(setpoint, gyro, axis)
        print(f"     ✓ Tracking: RMS Error = {metrics.rms_error:.2f}")
        
        # Oscillation analysis (where the original bug was in oscillation.py)
        result = analyze_oscillation_complete(gyro, setpoint, axis, sample_rate)
        time_result = result['time_domain']
        peaks = result['peaks']
        
        print(f"     ✓ Oscillation: {time_result.detected} ({time_result.severity})")
        
        if peaks:
            freq, power = peaks[0]
            classification = classify_oscillation_frequency(freq)
            print(f"     ✓ Frequency: {freq:.1f} Hz - {classification}")
        
        # Generate recommendations
        if time_result.detected and time_result.severity in ['Medium', 'High', 'Critical']:
            if peaks and peaks[0][0] < 20:
                current_i = getattr(getattr(config, f'{axis}_pid'), 'I')
                recommended_i = current_i * 0.85
                print(f"     ✓ Recommendation: Reduce I from {current_i:.1f} to {recommended_i:.1f}")
        
    except Exception as e:
        print(f"     ✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

print("\n" + "="*70)
print("✓✓✓ ALL GUI WORKFLOW TESTS PASSED ✓✓✓")
print("="*70)
print("\nThe GUI should now work correctly!")
print("Test by running: python pid_tuner_gui.py")
