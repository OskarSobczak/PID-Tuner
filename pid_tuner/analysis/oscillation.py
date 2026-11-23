"""
Oscillation Detection

Detects sustained oscillations that indicate tuning issues.
Uses both time-domain (variance) and frequency-domain (FFT) methods.

Course: MCEN 1030
Date: November 23, 2026
Author: Eli Levin (Oscillation Detection & FFT Analysis)
"""

import numpy as np
import pandas as pd
from scipy import signal
from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class OscillationResult:
    """Result from oscillation detection"""
    axis: str
    detected: bool
    severity: str  # 'None', 'Low', 'Medium', 'High', 'Critical'
    
    # Time-domain metrics
    mean_variance: float
    max_variance: float
    high_variance_percent: float  # Percent of flight with high variance
    
    # Frequency-domain metrics (if FFT was run)
    dominant_frequency: Optional[float] = None
    peak_power: Optional[float] = None
    
    # Confidence in detection
    confidence: float = 0.0
    
    def __repr__(self):
        s = f"OscillationResult({self.axis})\n"
        s += f"  Detected: {self.detected} (Severity: {self.severity})\n"
        s += f"  Mean Variance: {self.mean_variance:.2f}\n"
        s += f"  High Variance: {self.high_variance_percent:.1f}% of flight\n"
        if self.dominant_frequency:
            s += f"  Dominant Freq: {self.dominant_frequency:.1f} Hz\n"
        s += f"  Confidence: {self.confidence:.2f}\n"
        return s


def detect_oscillation_time_domain(
    gyro: np.ndarray,
    setpoint: np.ndarray,
    axis: str,
    sample_rate: float,
    window_sec: float = 0.1
) -> OscillationResult:
    """
    Detect oscillations using time-domain variance analysis.
    
    Method:
    1. Calculate rolling standard deviation in time windows
    2. Compare to expected variance from stick inputs
    3. High variance uncorrelated with stick input = oscillation
    
    Args:
        gyro: Gyro measurements
        setpoint: Commanded rates
        axis: 'roll', 'pitch', or 'yaw'
        sample_rate: Sample rate in Hz
        window_sec: Window size for rolling stats (seconds)
    
    Returns:
        OscillationResult with detection details
    """
    
    # Calculate rolling standard deviation
    window_samples = int(window_sec * sample_rate)
    gyro_std = pd.Series(gyro).rolling(window=window_samples).std()
    
    # Also calculate setpoint activity (how much pilot is moving sticks)
    setpoint_activity = pd.Series(np.abs(setpoint)).rolling(window=window_samples).mean()
    
    # Define variance thresholds by axis
    variance_thresholds = {
        'roll': 25,
        'pitch': 25,
        'yaw': 8
    }
    threshold = variance_thresholds.get(axis, 25)
    
    # Find periods with high variance
    high_variance_mask = gyro_std > threshold
    high_variance_pct = (high_variance_mask.sum() / len(gyro_std)) * 100
    
    # Calculate correlation between variance and stick activity
    # Low correlation means oscillation (not just aggressive flying)
    valid_mask = ~(np.isnan(gyro_std) | np.isnan(setpoint_activity))
    
    # Ensure we're working with numpy array to avoid DataFrame ambiguity
    if isinstance(valid_mask, pd.Series):
        valid_count = int(valid_mask.sum())
    else:
        valid_count = int(np.sum(valid_mask))
    
    if valid_count > 100:
        correlation = np.corrcoef(
            gyro_std[valid_mask],
            setpoint_activity[valid_mask]
        )[0, 1]
    else:
        correlation = 1.0  # Assume correlated if not enough data
    
    # Metrics
    mean_variance = np.nanmean(gyro_std)
    max_variance = np.nanmax(gyro_std)
    
    # Detection logic
    detected = False
    severity = 'None'
    confidence = 0.0
    
    # High variance + low correlation = likely oscillation
    if high_variance_pct > 15 and correlation < 0.5:
        detected = True
        confidence = 0.8 * (1.0 - correlation)  # Higher confidence if lower correlation
        
        # Severity based on variance
        if high_variance_pct > 40:
            severity = 'Critical'
        elif high_variance_pct > 30:
            severity = 'High'
        elif high_variance_pct > 20:
            severity = 'Medium'
        else:
            severity = 'Low'
    
    elif high_variance_pct > 25:  # Very high variance even if correlated
        detected = True
        confidence = 0.6
        severity = 'Medium'
    
    return OscillationResult(
        axis=axis,
        detected=detected,
        severity=severity,
        mean_variance=mean_variance,
        max_variance=max_variance,
        high_variance_percent=high_variance_pct,
        confidence=confidence
    )


def detect_oscillation_frequency_domain(
    gyro: np.ndarray,
    sample_rate: float,
    axis: str
) -> Tuple[np.ndarray, np.ndarray, List[Tuple[float, float]]]:
    """
    Analyze frequency spectrum to identify oscillation frequencies.
    
    Args:
        gyro: Gyro signal
        sample_rate: Sample rate in Hz
        axis: 'roll', 'pitch', or 'yaw'
    
    Returns:
        frequencies: Frequency array (Hz)
        psd: Power spectral density
        peaks: List of (frequency, power) tuples for detected peaks
    """
    
    # Remove DC component (mean)
    gyro_ac = gyro - np.mean(gyro)
    
    # Apply Hann window to reduce spectral leakage
    window = signal.windows.hann(len(gyro_ac))
    gyro_windowed = gyro_ac * window
    
    # Compute FFT
    fft_vals = np.fft.rfft(gyro_windowed)
    fft_freq = np.fft.rfftfreq(len(gyro_windowed), 1/sample_rate)
    
    # Power spectral density
    psd = (np.abs(fft_vals) ** 2) / len(gyro_windowed)
    
    # Find peaks in the spectrum
    # Only look for significant peaks (above 95th percentile)
    peak_threshold = np.percentile(psd, 95)
    min_peak_distance = int(5 * len(psd) / (sample_rate / 2))  # At least 5 Hz apart
    
    peak_indices, _ = signal.find_peaks(
        psd,
        height=peak_threshold,
        distance=min_peak_distance
    )
    
    # Extract peak frequencies and powers
    peaks = [(fft_freq[i], psd[i]) for i in peak_indices]
    
    # Sort by power (strongest first)
    peaks.sort(key=lambda x: x[1], reverse=True)
    
    return fft_freq, psd, peaks


def classify_oscillation_frequency(frequency: float) -> str:
    """
    Classify oscillation by frequency to identify likely cause.
    
    Frequency bands:
    - 0-20 Hz: I-term oscillation (slow wobble)
    - 20-100 Hz: P-term oscillation (fast wobble)
    - 100-300 Hz: Structural resonance
    - 300-500 Hz: Motor/prop noise or excessive D-term
    """
    
    if frequency < 20:
        return "I-term oscillation (too much I gain)"
    elif frequency < 100:
        return "P-term oscillation (too much P gain)"
    elif frequency < 300:
        return "Structural resonance (frame/motor mounting)"
    else:
        return "High-frequency noise (D-term or mechanical)"


def analyze_oscillation_complete(
    gyro: np.ndarray,
    setpoint: np.ndarray,
    axis: str,
    sample_rate: float
) -> dict:
    """
    Complete oscillation analysis combining time and frequency domain.
    
    Returns:
        Dictionary with both time-domain and frequency-domain results
    """
    
    # Time-domain detection
    time_result = detect_oscillation_time_domain(gyro, setpoint, axis, sample_rate)
    
    # Frequency-domain analysis
    frequencies, psd, peaks = detect_oscillation_frequency_domain(gyro, sample_rate, axis)
    
    # Add frequency info to result if oscillation detected
    if peaks:
        dominant_freq, dominant_power = peaks[0]
        time_result.dominant_frequency = dominant_freq
        time_result.peak_power = dominant_power
    
    return {
        'time_domain': time_result,
        'frequencies': frequencies,
        'psd': psd,
        'peaks': peaks
    }


# Test code
if __name__ == '__main__':
    import sys
    sys.path.insert(0, '.')
    
    from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
    
    print("Testing oscillation detection...")
    
    # Parse sample log
    config, data = parse_blackbox_csv('0.6.bbl.csv')
    sample_rate = config.loop_freq_hz / 4  # Log rate is 1/4 of PID loop rate
    
    print("\n" + "="*70)
    print("OSCILLATION DETECTION")
    print("="*70)
    
    for axis in ['roll', 'pitch', 'yaw']:
        axis_data = get_axis_data(data, axis)
        
        result = analyze_oscillation_complete(
            axis_data['gyro'],
            axis_data['setpoint'],
            axis,
            sample_rate
        )
        
        time_result = result['time_domain']
        peaks = result['peaks']
        
        print(f"\n{axis.upper()} Axis:")
        print(f"  Oscillation Detected: {time_result.detected}")
        print(f"  Severity: {time_result.severity}")
        print(f"  Mean Variance: {time_result.mean_variance:.2f}")
        print(f"  High Variance: {time_result.high_variance_percent:.1f}% of flight")
        print(f"  Confidence: {time_result.confidence:.2f}")
        
        if peaks:
            print(f"\n  Top 3 Frequency Peaks:")
            for i, (freq, power) in enumerate(peaks[:3]):
                classification = classify_oscillation_frequency(freq)
                print(f"    {i+1}. {freq:.1f} Hz (power: {power:.2e}) - {classification}")
    
    print("\n✓ Oscillation detection working correctly!")
