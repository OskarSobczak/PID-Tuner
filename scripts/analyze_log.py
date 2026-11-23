"""
Blackbox Log Analyzer - Command Line Tool

Usage: python analyze_log.py <path_to_blackbox.csv>

Course: MCEN 1030
Date: November 23, 2026
Authors:
  - Oskar Sobczak (GUI & Recommendations)
  - Brody Kruger (CSV Parser & Data Extraction)
  - Eli Levin (Oscillation Detection & FFT Analysis)
"""

import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
from pid_tuner.analysis.tracking import calculate_tracking_metrics, assess_tracking_quality
from pid_tuner.analysis.oscillation import analyze_oscillation_complete, classify_oscillation_frequency


def print_header(title: str):
    """Print a formatted section header"""
    print("\n" + "="*70)
    print(title)
    print("="*70)


def print_subheader(title: str):
    """Print a formatted subsection header"""
    print("\n" + "-"*70)
    print(title)
    print("-"*70)


def analyze_log(filepath: str):
    """Main analysis function"""
    
    # Validate file
    if not Path(filepath).exists():
        print(f"Error: File not found: {filepath}")
        return 1
    
    print(f"Analyzing: {Path(filepath).name}")
    print("Please wait...")
    
    # Parse log
    try:
        config, data = parse_blackbox_csv(filepath)
    except Exception as e:
        print(f"Error parsing log: {e}")
        return 1
    
    # Calculate sample rate (log rate is typically 1/4 of PID loop)
    sample_rate = config.loop_freq_hz / 4
    
    # =========================================================================
    # CONFIGURATION
    # =========================================================================
    print_header("CONFIGURATION")
    
    print(f"\nFirmware: {config.firmware_version}")
    print(f"PID Loop: {config.loop_freq_hz:.0f} Hz ({config.loop_time_us} us)")
    print(f"Log Sample Rate: {sample_rate:.0f} Hz")
    
    duration = (data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000
    print(f"\nFlight Duration: {duration:.2f} seconds")
    print(f"Total Samples: {len(data):,}")
    
    print("\nCurrent PID Values:")
    print(f"  Roll:  {config.roll_pid}")
    print(f"  Pitch: {config.pitch_pid}")
    print(f"  Yaw:   {config.yaw_pid}")
    
    if config.dterm_lpf_hz > 0 or config.dterm_lpf2_hz > 0:
        print("\nD-term Filters:")
        if config.dterm_lpf_hz > 0:
            print(f"  LPF:  {config.dterm_lpf_hz} Hz")
        if config.dterm_lpf2_hz > 0:
            print(f"  LPF2: {config.dterm_lpf2_hz} Hz")
    
    # =========================================================================
    # FLIGHT CHARACTERISTICS
    # =========================================================================
    print_header("FLIGHT CHARACTERISTICS")
    
    # Calculate stick activity
    total_activity = 0
    hover_samples = 0
    aggressive_samples = 0
    
    for i, axis in enumerate(['roll', 'pitch', 'yaw']):
        setpoint_col = f'setpoint[{i}]'
        if setpoint_col in data.columns:
            setpoint = data[setpoint_col].abs()
            
            threshold = 50 if axis in ['roll', 'pitch'] else 10
            aggressive_threshold = 300 if axis in ['roll', 'pitch'] else 30
            
            hover_samples += (setpoint < threshold).sum()
            aggressive_samples += (setpoint > aggressive_threshold).sum()
    
    hover_pct = (hover_samples / (len(data) * 3)) * 100
    aggressive_pct = (aggressive_samples / (len(data) * 3)) * 100
    moderate_pct = 100 - hover_pct - aggressive_pct
    
    print(f"\nFlight Profile:")
    print(f"  Hover/Low Activity:  {hover_pct:5.1f}%")
    print(f"  Moderate Flying:     {moderate_pct:5.1f}%")
    print(f"  Aggressive Maneuvers: {aggressive_pct:5.1f}%")
    
    # Motor analysis
    motor_cols = ['motor[0]', 'motor[1]', 'motor[2]', 'motor[3]']
    if all(col in data.columns for col in motor_cols):
        motors = data[motor_cols].values
        motor_max = config.motor_output_max
        saturation_threshold = motor_max * 0.95
        
        saturated = (motors > saturation_threshold).any(axis=1)
        saturation_pct = (saturated.sum() / len(data)) * 100
        
        print(f"\nMotor Status:")
        print(f"  Saturation: {saturation_pct:5.1f}% of flight")
        if saturation_pct < 1:
            print(f"  Assessment: Good headroom - can increase PIDs if needed")
        elif saturation_pct < 5:
            print(f"  Assessment: Occasional saturation - near limits")
        else:
            print(f"  Assessment: Frequent saturation - hardware limited")
    
    # =========================================================================
    # TRACKING PERFORMANCE
    # =========================================================================
    print_header("TRACKING PERFORMANCE")
    
    tracking_results = {}
    
    for axis in ['roll', 'pitch', 'yaw']:
        axis_data = get_axis_data(data, axis)
        
        if axis_data['setpoint'] is not None and axis_data['gyro'] is not None:
            metrics = calculate_tracking_metrics(
                axis_data['setpoint'],
                axis_data['gyro'],
                axis
            )
            quality = assess_tracking_quality(metrics)
            tracking_results[axis] = (metrics, quality)
            
            print(f"\n{axis.upper()} Axis: {quality}")
            print(f"  RMS Error: {metrics.rms_error:.2f}")
            if metrics.rms_error_active:
                print(f"  RMS Error (active): {metrics.rms_error_active:.2f}")
            print(f"  Mean Absolute Error: {metrics.mean_absolute_error:.2f}")
            print(f"  Peak Error: {metrics.peak_error:.1f}")
            if metrics.steady_state_error is not None:
                print(f"  Steady-State Error: {metrics.steady_state_error:.2f}")
    
    # =========================================================================
    # OSCILLATION DETECTION
    # =========================================================================
    print_header("OSCILLATION DETECTION")
    
    oscillation_results = {}
    
    for axis in ['roll', 'pitch', 'yaw']:
        axis_data = get_axis_data(data, axis)
        
        if axis_data['gyro'] is not None and axis_data['setpoint'] is not None:
            result = analyze_oscillation_complete(
                axis_data['gyro'],
                axis_data['setpoint'],
                axis,
                sample_rate
            )
            
            time_result = result['time_domain']
            peaks = result['peaks']
            oscillation_results[axis] = result
            
            print(f"\n{axis.upper()} Axis:")
            print(f"  Oscillation Detected: {time_result.detected}")
            if time_result.detected:
                print(f"  Severity: {time_result.severity}")
                print(f"  Confidence: {time_result.confidence:.2f}")
            print(f"  Mean Variance: {time_result.mean_variance:.2f}")
            print(f"  High Variance Periods: {time_result.high_variance_percent:.1f}% of flight")
            
            if peaks and len(peaks) > 0:
                print(f"\n  Dominant Frequencies:")
                for i, (freq, power) in enumerate(peaks[:3]):
                    classification = classify_oscillation_frequency(freq)
                    print(f"    {freq:.1f} Hz - {classification}")
    
    # =========================================================================
    # SUMMARY & RECOMMENDATIONS
    # =========================================================================
    print_header("SUMMARY & RECOMMENDATIONS")
    
    issues_found = []
    recommendations = []
    
    # Check tracking
    for axis, (metrics, quality) in tracking_results.items():
        if quality in ['Poor', 'Critical']:
            issues_found.append(f"{axis.upper()}: Poor tracking (RMS error {metrics.rms_error:.1f})")
            if metrics.steady_state_error and abs(metrics.steady_state_error) > 2:
                recommendations.append(f"{axis.upper()}: Consider increasing I gain (steady-state error present)")
            else:
                recommendations.append(f"{axis.upper()}: Consider increasing P or D gain (poor tracking)")
    
    # Check oscillations
    for axis, result in oscillation_results.items():
        time_result = result['time_domain']
        if time_result.detected and time_result.severity in ['Medium', 'High', 'Critical']:
            issues_found.append(f"{axis.upper()}: {time_result.severity} oscillation detected")
            
            peaks = result['peaks']
            if peaks and peaks[0][0] < 20:
                recommendations.append(f"{axis.upper()}: Reduce I gain by 10-15% (low-frequency oscillation)")
            elif peaks and peaks[0][0] < 100:
                recommendations.append(f"{axis.upper()}: Reduce P gain by 5-10% (P-term oscillation)")
    
    # Print results
    if not issues_found:
        print("\n** No major issues detected **")
        print("\nYour tune appears to be working reasonably well.")
        print("Minor improvements may still be possible with fine-tuning.")
    else:
        print("\nIssues Detected:")
        for i, issue in enumerate(issues_found, 1):
            print(f"  {i}. {issue}")
        
        if recommendations:
            print("\nRecommended Actions:")
            for i, rec in enumerate(recommendations, 1):
                print(f"  {i}. {rec}")
            
            print("\nNote: Make changes one at a time and test fly after each adjustment.")
            print("      These are conservative suggestions - you may need multiple iterations.")
    
    # =========================================================================
    print_header("ANALYSIS COMPLETE")
    print()
    
    return 0


def main():
    """Main entry point"""
    
    if len(sys.argv) < 2:
        print("Betaflight Blackbox Log Analyzer")
        print("\nUsage: python analyze_log.py <path_to_blackbox.csv>")
        print("\nExample: python analyze_log.py my_flight.csv")
        return 1
    
    filepath = sys.argv[1]
    return analyze_log(filepath)


if __name__ == '__main__':
    sys.exit(main())
