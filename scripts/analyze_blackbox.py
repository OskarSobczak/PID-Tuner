"""
Blackbox CSV Data Analysis - Feasibility Study
Analyzes the structure and content of Betaflight Blackbox logs
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

def parse_blackbox_csv(filepath):
    """
    Parse Betaflight Blackbox CSV with metadata header
    Returns metadata dict and dataframe
    """
    metadata = {}
    data_start_line = 0
    
    # Read file to find metadata and data start
    with open(filepath, 'r') as f:
        for i, line in enumerate(f):
            if line.startswith('"loopIteration"'):
                data_start_line = i
                break
            # Parse metadata
            parts = line.strip().split('","')
            if len(parts) >= 2:
                key = parts[0].strip('"')
                value = parts[1].strip('"')
                metadata[key] = value
    
    # Read the actual data
    df = pd.read_csv(filepath, skiprows=data_start_line)
    
    return metadata, df

def extract_pid_config(metadata):
    """Extract current PID configuration from metadata"""
    pid_config = {}
    
    # Parse PID values (format: "P,I,D,FF,unused")
    for axis in ['roll', 'pitch', 'yaw']:
        key = f'{axis}PID'
        if key in metadata:
            values = metadata[key].split(',')
            pid_config[axis] = {
                'P': float(values[0]),
                'I': float(values[1]),
                'D': float(values[2]),
                'FF': float(values[3]) if len(values) > 3 else 0
            }
    
    # Extract other relevant parameters
    pid_config['looptime'] = int(metadata.get('looptime', 125))
    pid_config['loop_freq_hz'] = 1000000 / pid_config['looptime']
    pid_config['dterm_lpf_hz'] = int(metadata.get('dterm_lpf_hz', 0))
    pid_config['gyro_lpf_hz'] = int(metadata.get('gyro_lowpass_hz', 0))
    
    return pid_config

def analyze_data_availability(df):
    """Analyze what data is available in the log"""
    print("=" * 70)
    print("BLACKBOX DATA AVAILABILITY ANALYSIS")
    print("=" * 70)
    
    print(f"\nTotal samples: {len(df):,}")
    print(f"Duration: {(df['time'].iloc[-1] - df['time'].iloc[0]) / 1000000:.2f} seconds")
    print(f"Sample rate: {len(df) / ((df['time'].iloc[-1] - df['time'].iloc[0]) / 1000000):.1f} Hz")
    
    print("\n" + "-" * 70)
    print("CRITICAL CONTROL LOOP DATA:")
    print("-" * 70)
    
    # Check for essential PID analysis columns
    essential_columns = {
        'Setpoints (commanded rates)': ['setpoint[0]', 'setpoint[1]', 'setpoint[2]'],
        'Gyro measurements (actual rates)': ['gyroADC[0]', 'gyroADC[1]', 'gyroADC[2]'],
        'PID outputs - P term': ['axisP[0]', 'axisP[1]', 'axisP[2]'],
        'PID outputs - I term': ['axisI[0]', 'axisI[1]', 'axisI[2]'],
        'PID outputs - D term': ['axisD[0]', 'axisD[1]', 'axisD[2]'],
        'PID outputs - Feedforward': ['axisF[0]', 'axisF[1]', 'axisF[2]'],
        'Total PID output': ['axisSum[0]', 'axisSum[1]', 'axisSum[2]'],
        'Tracking error': ['axisError[0]', 'axisError[1]', 'axisError[2]'],
    }
    
    for category, cols in essential_columns.items():
        available = all(col in df.columns for col in cols)
        status = "✓ AVAILABLE" if available else "✗ MISSING"
        print(f"{status:15} {category}")
        
        if available:
            # Show data statistics
            for col in cols:
                if df[col].notna().sum() > 0:
                    axis_name = ['Roll', 'Pitch', 'Yaw'][int(col[-2])]
                    print(f"                  {axis_name:6} - Range: [{df[col].min():7.1f}, {df[col].max():7.1f}], "
                          f"Mean: {df[col].mean():7.1f}, Std: {df[col].std():7.1f}")
    
    print("\n" + "-" * 70)
    print("MOTOR AND POWER DATA:")
    print("-" * 70)
    
    motor_cols = {
        'Motor outputs': ['motor[0]', 'motor[1]', 'motor[2]', 'motor[3]'],
        'Motor RPM (eRPM)': ['eRPM[0]', 'eRPM[1]', 'eRPM[2]', 'eRPM[3]'],
        'Battery voltage': ['vbatLatest'],
        'Current draw': ['amperageLatest'],
    }
    
    for category, cols in motor_cols.items():
        available = all(col in df.columns for col in cols)
        status = "✓ AVAILABLE" if available else "✗ MISSING"
        print(f"{status:15} {category}")
    
    print("\n" + "-" * 70)
    print("ADDITIONAL SENSORS:")
    print("-" * 70)
    
    other_cols = {
        'Unfiltered gyro': ['gyroUnfilt[0]', 'gyroUnfilt[1]', 'gyroUnfilt[2]'],
        'Accelerometer': ['accSmooth[0]', 'accSmooth[1]', 'accSmooth[2]'],
        'RC commands': ['rcCommand[0]', 'rcCommand[1]', 'rcCommand[2]', 'rcCommand[3]'],
        'Debug values': ['debug[0]', 'debug[1]', 'debug[2]', 'debug[3]'],
    }
    
    for category, cols in other_cols.items():
        available = all(col in df.columns for col in cols)
        status = "✓ AVAILABLE" if available else "✗ MISSING"
        print(f"{status:15} {category}")
    
    return df

def identify_flight_segments(df):
    """Identify different types of flight maneuvers"""
    print("\n" + "=" * 70)
    print("FLIGHT SEGMENT IDENTIFICATION")
    print("=" * 70)
    
    # Calculate total stick activity
    df['stick_activity'] = (np.abs(df['setpoint[0]']) + 
                            np.abs(df['setpoint[1]']) + 
                            np.abs(df['setpoint[2]']))
    
    # Identify hover/low activity
    hover_threshold = 50  # Low setpoint values
    hover_mask = df['stick_activity'] < hover_threshold
    hover_pct = (hover_mask.sum() / len(df)) * 100
    
    # Identify aggressive maneuvers
    aggressive_threshold = 300
    aggressive_mask = df['stick_activity'] > aggressive_threshold
    aggressive_pct = (aggressive_mask.sum() / len(df)) * 100
    
    # Identify high throttle
    high_throttle_mask = df['rcCommand[3]'] > 1500
    high_throttle_pct = (high_throttle_mask.sum() / len(df)) * 100
    
    print(f"\nHover/low activity:     {hover_pct:5.1f}% of flight")
    print(f"Moderate stick input:   {100 - hover_pct - aggressive_pct:5.1f}% of flight")
    print(f"Aggressive maneuvers:   {aggressive_pct:5.1f}% of flight")
    print(f"High throttle (>1500):  {high_throttle_pct:5.1f}% of flight")
    
    # Motor saturation analysis
    motor_cols = ['motor[0]', 'motor[1]', 'motor[2]', 'motor[3]']
    if all(col in df.columns for col in motor_cols):
        motor_max = 2047  # From metadata
        motor_data = df[motor_cols]
        saturation_threshold = motor_max * 0.95
        
        saturated = (motor_data > saturation_threshold).any(axis=1)
        saturation_pct = (saturated.sum() / len(df)) * 100
        
        print(f"Motor saturation:       {saturation_pct:5.1f}% of flight")
    
    return df

def analyze_tracking_performance(df):
    """Analyze how well the drone tracks commanded rates"""
    print("\n" + "=" * 70)
    print("SETPOINT TRACKING ANALYSIS")
    print("=" * 70)
    
    axes = ['Roll', 'Pitch', 'Yaw']
    
    for i, axis in enumerate(axes):
        setpoint_col = f'setpoint[{i}]'
        gyro_col = f'gyroADC[{i}]'
        error_col = f'axisError[{i}]'
        
        if all(col in df.columns for col in [setpoint_col, gyro_col]):
            # Calculate error if not present
            if error_col not in df.columns:
                df[error_col] = df[setpoint_col] - df[gyro_col]
            
            error = df[error_col]
            
            # Statistics
            mean_abs_error = np.abs(error).mean()
            rms_error = np.sqrt((error ** 2).mean())
            max_error = np.abs(error).max()
            
            # Find periods with significant stick input
            active_mask = np.abs(df[setpoint_col]) > 50
            if active_mask.sum() > 0:
                active_rms = np.sqrt((error[active_mask] ** 2).mean())
            else:
                active_rms = 0
            
            print(f"\n{axis} axis:")
            print(f"  RMS error (overall):      {rms_error:6.2f}")
            print(f"  RMS error (active input): {active_rms:6.2f}")
            print(f"  Mean absolute error:      {mean_abs_error:6.2f}")
            print(f"  Maximum error:            {max_error:6.2f}")
    
    return df

def detect_oscillations(df):
    """Detect oscillation patterns that indicate tuning issues"""
    print("\n" + "=" * 70)
    print("OSCILLATION DETECTION")
    print("=" * 70)
    
    axes = ['Roll', 'Pitch', 'Yaw']
    
    for i, axis in enumerate(axes):
        gyro_col = f'gyroADC[{i}]'
        error_col = f'axisError[{i}]'
        
        if gyro_col in df.columns:
            gyro = df[gyro_col].values
            
            # Calculate standard deviation in sliding windows
            window_size = 80  # 10ms at 8kHz
            gyro_std = pd.Series(gyro).rolling(window=window_size).std()
            
            # High variance indicates oscillation
            mean_std = gyro_std.mean()
            max_std = gyro_std.max()
            
            # Analyze frequency content would require FFT
            # For now, just report variance
            print(f"\n{axis} axis gyro variance:")
            print(f"  Mean std dev:  {mean_std:6.2f}")
            print(f"  Max std dev:   {max_std:6.2f}")
            
            if error_col in df.columns:
                error = df[error_col].values
                error_std = pd.Series(error).rolling(window=window_size).std()
                print(f"  Error std dev: {error_std.mean():6.2f}")

def main():
    # Find the CSV file
    csv_file = Path("c:/Users/osobczak/Downloads/Coding PID tuner/0.6.bbl.csv")
    
    if not csv_file.exists():
        print(f"Error: Could not find {csv_file}")
        return
    
    print(f"Analyzing: {csv_file.name}")
    print(f"File size: {csv_file.stat().st_size / 1024 / 1024:.1f} MB\n")
    
    # Parse the file
    print("Parsing CSV file...")
    metadata, df = parse_blackbox_csv(csv_file)
    
    # Extract PID configuration
    pid_config = extract_pid_config(metadata)
    
    print("\n" + "=" * 70)
    print("CURRENT PID CONFIGURATION")
    print("=" * 70)
    for axis in ['roll', 'pitch', 'yaw']:
        if axis in pid_config:
            pids = pid_config[axis]
            print(f"\n{axis.upper():5}: P={pids['P']:5.1f}  I={pids['I']:5.1f}  D={pids['D']:5.1f}  FF={pids['FF']:5.1f}")
    
    print(f"\nLoop frequency: {pid_config['loop_freq_hz']:.0f} Hz")
    print(f"D-term LPF: {pid_config['dterm_lpf_hz']} Hz")
    
    # Analyze available data
    df = analyze_data_availability(df)
    
    # Identify flight segments
    df = identify_flight_segments(df)
    
    # Analyze tracking performance
    df = analyze_tracking_performance(df)
    
    # Detect oscillations
    detect_oscillations(df)
    
    print("\n" + "=" * 70)
    print("ANALYSIS COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()
