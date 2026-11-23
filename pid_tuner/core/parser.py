"""
Betaflight Blackbox CSV Parser

Reads Betaflight Blackbox CSV files and extracts:
- Flight controller configuration (PIDs, filters, rates)
- Telemetry data (gyro, setpoints, motors, etc.)

Course: MCEN 1030
Date: November 23, 2026
Author: Brody Kruger (CSV Parser & Data Extraction)
"""

from dataclasses import dataclass
from typing import Dict, Tuple
import pandas as pd
import numpy as np


@dataclass
class PIDGains:
    """PID gain values for one axis (roll, pitch, or yaw)"""
    P: float
    I: float
    D: float
    FF: float = 0.0
    
    def __repr__(self):
        return f"P={self.P:.1f} I={self.I:.1f} D={self.D:.1f} FF={self.FF:.1f}"


@dataclass
class FlightControllerConfig:
    """Flight controller configuration extracted from log header"""
    firmware_version: str
    loop_time_us: int  # Microseconds per loop
    loop_freq_hz: float  # Loop frequency in Hz
    
    # PID values for each axis
    roll_pid: PIDGains
    pitch_pid: PIDGains
    yaw_pid: PIDGains
    
    # Filter settings
    dterm_lpf_hz: int = 0
    dterm_lpf2_hz: int = 0
    gyro_lpf_hz: int = 0
    
    # Rate configuration
    rc_rates: str = ""
    rates: str = ""
    
    # Motor configuration
    motor_output_min: int = 158
    motor_output_max: int = 2047


def parse_blackbox_csv(filepath: str) -> Tuple[FlightControllerConfig, pd.DataFrame]:
    """
    Parse a Betaflight Blackbox CSV file.
    
    Args:
        filepath: Path to the .csv file exported from Blackbox Explorer
        
    Returns:
        config: Flight controller configuration
        data: DataFrame with telemetry (gyro, setpoints, motors, etc.)
    """
    
    metadata = {}
    data_start_line = 0
    
    # Read file header to extract metadata
    with open(filepath, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f):
            # Data section starts when we hit the column headers
            if line.startswith('"loopIteration"'):
                data_start_line = line_num
                break
            
            # Parse metadata lines (format: "key","value")
            parts = line.strip().split('","')
            if len(parts) >= 2:
                key = parts[0].strip('"')
                value = parts[1].strip('"')
                metadata[key] = value
    
    # Helper to parse PID strings like "26,9,16,16,0"
    def parse_pid(pid_string: str) -> PIDGains:
        values = [float(x) for x in pid_string.split(',')]
        return PIDGains(
            P=values[0],
            I=values[1],
            D=values[2],
            FF=values[3] if len(values) > 3 else 0.0
        )
    
    # Helper to parse motor output range like "158,2047"
    def parse_motor_range(range_string: str) -> Tuple[int, int]:
        values = range_string.split(',')
        return int(values[0]), int(values[1])
    
    # Build configuration object
    loop_time = int(metadata.get('looptime', 125))
    motor_min, motor_max = parse_motor_range(metadata.get('motorOutput', '158,2047'))
    
    config = FlightControllerConfig(
        firmware_version=metadata.get('firmware', 'unknown'),
        loop_time_us=loop_time,
        loop_freq_hz=1_000_000 / loop_time,
        roll_pid=parse_pid(metadata.get('rollPID', '0,0,0,0')),
        pitch_pid=parse_pid(metadata.get('pitchPID', '0,0,0,0')),
        yaw_pid=parse_pid(metadata.get('yawPID', '0,0,0,0')),
        dterm_lpf_hz=int(metadata.get('dterm_lpf_hz', 0)),
        dterm_lpf2_hz=int(metadata.get('dterm_lpf2_hz', 0)),
        gyro_lpf_hz=int(metadata.get('gyro_lowpass_hz', 0)),
        rc_rates=metadata.get('rc_rates', ''),
        rates=metadata.get('rates', ''),
        motor_output_min=motor_min,
        motor_output_max=motor_max
    )
    
    # Read telemetry data starting from the header line
    df = pd.read_csv(filepath, skiprows=data_start_line)
    
    # Calculate derived signals if missing
    df = _calculate_derived_signals(df)
    
    return config, df


def _calculate_derived_signals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate any missing signals that can be derived from existing data.
    
    For example, D-term is often missing but can be calculated as:
    D = PID_total - P - I - FF
    """
    
    # Calculate D-term for each axis if not present
    for i, axis in enumerate(['roll', 'pitch', 'yaw']):
        d_col = f'axisD[{i}]'
        
        # Check if D-term column exists and has data
        if d_col not in df.columns or df[d_col].isna().all():
            # Calculate D = Sum - P - I - F
            sum_col = f'axisSum[{i}]'
            p_col = f'axisP[{i}]'
            i_col = f'axisI[{i}]'
            f_col = f'axisF[{i}]'
            
            if all(col in df.columns for col in [sum_col, p_col, i_col, f_col]):
                df[d_col] = df[sum_col] - df[p_col] - df[i_col] - df[f_col]
    
    # Calculate error if not present (error = setpoint - gyro)
    for i in range(3):
        error_col = f'axisError[{i}]'
        setpoint_col = f'setpoint[{i}]'
        gyro_col = f'gyroADC[{i}]'
        
        if error_col not in df.columns and all(col in df.columns for col in [setpoint_col, gyro_col]):
            df[error_col] = df[setpoint_col] - df[gyro_col]
    
    return df


def get_axis_data(df: pd.DataFrame, axis: str) -> Dict[str, np.ndarray]:
    """
    Extract all data for a specific axis (roll, pitch, or yaw).
    
    Args:
        df: Telemetry dataframe
        axis: 'roll' (0), 'pitch' (1), or 'yaw' (2)
        
    Returns:
        Dictionary with setpoint, gyro, error, P, I, D, F, sum signals
    """
    
    axis_map = {'roll': 0, 'pitch': 1, 'yaw': 2}
    idx = axis_map[axis.lower()]
    
    data = {}
    
    # Core control signals
    for signal_name, col_pattern in [
        ('setpoint', f'setpoint[{idx}]'),
        ('gyro', f'gyroADC[{idx}]'),
        ('gyro_unfilt', f'gyroUnfilt[{idx}]'),
        ('error', f'axisError[{idx}]'),
        ('P', f'axisP[{idx}]'),
        ('I', f'axisI[{idx}]'),
        ('D', f'axisD[{idx}]'),
        ('F', f'axisF[{idx}]'),
        ('sum', f'axisSum[{idx}]')
    ]:
        if col_pattern in df.columns:
            data[signal_name] = df[col_pattern].values
        else:
            data[signal_name] = None
    
    return data


# Test code
if __name__ == '__main__':
    import sys
    
    # Parse the sample log
    filepath = '0.6.bbl.csv'
    print(f"Parsing: {filepath}")
    
    config, data = parse_blackbox_csv(filepath)
    
    print("\n" + "="*70)
    print("CONFIGURATION")
    print("="*70)
    print(f"Firmware: {config.firmware_version}")
    print(f"Loop time: {config.loop_time_us} μs ({config.loop_freq_hz:.0f} Hz)")
    print(f"\nPID Values:")
    print(f"  Roll:  {config.roll_pid}")
    print(f"  Pitch: {config.pitch_pid}")
    print(f"  Yaw:   {config.yaw_pid}")
    print(f"\nFilters:")
    print(f"  D-term LPF:  {config.dterm_lpf_hz} Hz")
    print(f"  D-term LPF2: {config.dterm_lpf2_hz} Hz")
    print(f"  Gyro LPF:    {config.gyro_lpf_hz} Hz")
    
    print("\n" + "="*70)
    print("DATA")
    print("="*70)
    print(f"Samples: {len(data):,}")
    print(f"Duration: {(data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000:.2f} seconds")
    print(f"Sample rate: {len(data) / ((data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000):.1f} Hz")
    print(f"Columns: {len(data.columns)}")
    
    # Test get_axis_data
    print("\n" + "="*70)
    print("ROLL AXIS DATA")
    print("="*70)
    roll_data = get_axis_data(data, 'roll')
    for key, arr in roll_data.items():
        if arr is not None:
            print(f"  {key:12s}: min={arr.min():7.1f}  max={arr.max():7.1f}  mean={arr.mean():7.1f}")
    
    print("\n✓ Parser working correctly!")
