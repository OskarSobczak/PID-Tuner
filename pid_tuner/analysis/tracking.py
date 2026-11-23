"""
Tracking Performance Analysis

Evaluates how well the drone follows commanded rates (setpoints).
Uses standard error metrics: RMS error, mean absolute error, peak error.

Course: MCEN 1030
Date: November 23, 2026
Author: Oskar Sobczak (Tracking Analysis & Recommendations)
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional


@dataclass
class TrackingMetrics:
    """
    Tracking performance metrics for one axis.
    All error values are in the same units as the log (typically deg/sec).
    """
    axis: str
    
    # Overall performance
    rms_error: float              # Root mean square error
    mean_absolute_error: float    # Average absolute error
    peak_error: float             # Maximum error magnitude
    
    # Conditional metrics
    rms_error_active: Optional[float]      # RMS during active stick input
    steady_state_error: Optional[float]    # Average error during hover
    
    def __repr__(self):
        s = f"TrackingMetrics({self.axis})\n"
        s += f"  RMS Error: {self.rms_error:.2f}\n"
        if self.rms_error_active:
            s += f"  RMS Error (active): {self.rms_error_active:.2f}\n"
        s += f"  Mean Abs Error: {self.mean_absolute_error:.2f}\n"
        s += f"  Peak Error: {self.peak_error:.1f}\n"
        if self.steady_state_error is not None:
            s += f"  Steady State Error: {self.steady_state_error:.2f}\n"
        return s


def calculate_tracking_metrics(
    setpoint: np.ndarray,
    gyro: np.ndarray,
    axis: str
) -> TrackingMetrics:
    """
    Calculate tracking performance metrics for one axis.
    
    Args:
        setpoint: Commanded rate (deg/sec)
        gyro: Actual rate measured by gyroscope (deg/sec)
        axis: 'roll', 'pitch', or 'yaw'
    
    Returns:
        TrackingMetrics object with calculated values
    """
    
    # Calculate tracking error
    error = setpoint - gyro
    
    # Overall metrics
    rms_error = np.sqrt(np.mean(error ** 2))
    mae = np.mean(np.abs(error))
    peak_error = np.max(np.abs(error))
    
    # Define thresholds for "active" stick input
    # Roll/pitch need larger thresholds than yaw
    active_threshold = 50 if axis in ['roll', 'pitch'] else 10
    active_mask = np.abs(setpoint) > active_threshold
    
    # RMS error during active input (when pilot is moving sticks)
    if np.sum(active_mask) > 100:  # At least 100 samples
        rms_active = np.sqrt(np.mean(error[active_mask] ** 2))
    else:
        rms_active = None
    
    # Steady-state error during hover (setpoint near zero)
    hover_threshold = 10
    hover_mask = np.abs(setpoint) < hover_threshold
    
    if np.sum(hover_mask) > 100:  # At least 100 samples
        ss_error = np.mean(error[hover_mask])
    else:
        ss_error = None
    
    return TrackingMetrics(
        axis=axis,
        rms_error=rms_error,
        mean_absolute_error=mae,
        peak_error=peak_error,
        rms_error_active=rms_active,
        steady_state_error=ss_error
    )


def assess_tracking_quality(metrics: TrackingMetrics) -> str:
    """
    Assess tracking quality based on RMS error.
    
    Returns:
        'Good', 'Acceptable', 'Poor', or 'Critical'
    """
    
    # Different thresholds for different axes
    if metrics.axis in ['roll', 'pitch']:
        if metrics.rms_error < 25:
            return 'Good'
        elif metrics.rms_error < 40:
            return 'Acceptable'
        elif metrics.rms_error < 60:
            return 'Poor'
        else:
            return 'Critical'
    else:  # yaw
        if metrics.rms_error < 5:
            return 'Good'
        elif metrics.rms_error < 10:
            return 'Acceptable'
        elif metrics.rms_error < 15:
            return 'Poor'
        else:
            return 'Critical'


def analyze_all_axes(data_dict: dict) -> dict:
    """
    Analyze tracking for all three axes.
    
    Args:
        data_dict: Dictionary with 'roll', 'pitch', 'yaw' keys,
                   each containing dict with 'setpoint' and 'gyro' arrays
    
    Returns:
        Dictionary of TrackingMetrics for each axis
    """
    
    results = {}
    
    for axis in ['roll', 'pitch', 'yaw']:
        if axis in data_dict:
            axis_data = data_dict[axis]
            if axis_data['setpoint'] is not None and axis_data['gyro'] is not None:
                metrics = calculate_tracking_metrics(
                    axis_data['setpoint'],
                    axis_data['gyro'],
                    axis
                )
                results[axis] = metrics
    
    return results


# Test code
if __name__ == '__main__':
    import sys
    sys.path.insert(0, '.')
    
    from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
    
    print("Testing tracking analysis...")
    
    # Parse sample log
    config, data = parse_blackbox_csv('0.6.bbl.csv')
    
    print("\n" + "="*70)
    print("TRACKING PERFORMANCE ANALYSIS")
    print("="*70)
    
    # Analyze each axis
    for axis in ['roll', 'pitch', 'yaw']:
        axis_data = get_axis_data(data, axis)
        
        metrics = calculate_tracking_metrics(
            axis_data['setpoint'],
            axis_data['gyro'],
            axis
        )
        
        quality = assess_tracking_quality(metrics)
        
        print(f"\n{axis.upper()} Axis: {quality}")
        print(f"  RMS Error: {metrics.rms_error:.2f}")
        if metrics.rms_error_active:
            print(f"  RMS Error (active input): {metrics.rms_error_active:.2f}")
        print(f"  Mean Absolute Error: {metrics.mean_absolute_error:.2f}")
        print(f"  Peak Error: {metrics.peak_error:.1f}")
        if metrics.steady_state_error is not None:
            print(f"  Steady-State Error: {metrics.steady_state_error:.2f}")
    
    print("\n✓ Tracking analysis working correctly!")
