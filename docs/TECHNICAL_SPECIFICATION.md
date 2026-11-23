# Technical Specification: Automated PID Tuning System

## 1. System Overview

### 1.1 Purpose
Analyze Betaflight Blackbox flight logs to detect tuning issues and recommend PID adjustments based on control systems theory and signal processing.

### 1.2 Core Principles
- **Accuracy over completeness:** Only report issues we can reliably detect
- **Conservative recommendations:** Suggest safe, incremental changes
- **Transparency:** Explain every recommendation with supporting evidence
- **Modularity:** Independent analysis modules that can be tested separately

---

## 2. Data Model

### 2.1 Input Data Structure

#### Metadata (from CSV header)
```python
@dataclass
class FlightControllerConfig:
    firmware_version: str
    loop_time_us: int
    loop_freq_hz: float
    
    # PID values for each axis
    roll_pid: PIDGains
    pitch_pid: PIDGains
    yaw_pid: PIDGains
    
    # Filter configuration
    dterm_lpf_hz: int
    dterm_lpf2_hz: int
    gyro_lpf_hz: int
    dyn_notch_range: Tuple[int, int]
    dyn_notch_count: int
    
    # Rate configuration
    rc_rates: List[float]
    rates: List[float]
    tpa_rate: float
    tpa_breakpoint: int
    
    # Motor configuration
    motor_output_range: Tuple[int, int]
    dshot_bidir: bool

@dataclass
class PIDGains:
    P: float
    I: float
    D: float
    FF: float
```

#### Telemetry Data
```python
@dataclass
class FlightData:
    # Core PID loop data (2kHz sample rate)
    time: np.ndarray           # Microseconds
    loop_iteration: np.ndarray # Loop counter
    
    # Setpoints (commanded rates)
    setpoint_roll: np.ndarray
    setpoint_pitch: np.ndarray
    setpoint_yaw: np.ndarray
    
    # Gyro measurements (actual rates)
    gyro_roll: np.ndarray
    gyro_pitch: np.ndarray
    gyro_yaw: np.ndarray
    
    # Unfiltered gyro (for noise analysis)
    gyro_unfilt_roll: np.ndarray
    gyro_unfilt_pitch: np.ndarray
    gyro_unfilt_yaw: np.ndarray
    
    # PID term outputs
    pid_p_roll: np.ndarray
    pid_i_roll: np.ndarray
    pid_d_roll: np.ndarray  # Derived if not present
    pid_ff_roll: np.ndarray
    # ... similar for pitch and yaw
    
    # Total PID output
    pid_sum_roll: np.ndarray
    pid_sum_pitch: np.ndarray
    pid_sum_yaw: np.ndarray
    
    # Tracking error
    error_roll: np.ndarray
    error_pitch: np.ndarray
    error_yaw: np.ndarray
    
    # Motor outputs
    motor_1: np.ndarray
    motor_2: np.ndarray
    motor_3: np.ndarray
    motor_4: np.ndarray
    
    # RPM data (if available)
    erpm_1: np.ndarray
    erpm_2: np.ndarray
    erpm_3: np.ndarray
    erpm_4: np.ndarray
    
    # RC commands
    rc_roll: np.ndarray
    rc_pitch: np.ndarray
    rc_yaw: np.ndarray
    rc_throttle: np.ndarray
    
    # Power telemetry
    vbat: np.ndarray
    current: np.ndarray
```

### 2.2 Analysis Output Structure

```python
@dataclass
class AnalysisResult:
    axis: str  # 'roll', 'pitch', or 'yaw'
    issue_type: IssueType
    severity: Severity  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    confidence: float  # 0.0 to 1.0
    description: str
    evidence: Dict[str, Any]
    recommendation: Optional[PIDRecommendation]

@dataclass
class PIDRecommendation:
    axis: str
    parameter: str  # 'P', 'I', 'D', 'FF'
    current_value: float
    recommended_value: float
    change_percent: float
    rationale: str
    confidence: float
    priority: int  # Order to apply changes

class IssueType(Enum):
    P_OSCILLATION = "P-term oscillation"
    I_OSCILLATION = "I-term oscillation"
    D_NOISE = "D-term noise amplification"
    POOR_TRACKING = "Poor setpoint tracking"
    UNDERDAMPED = "Underdamped response"
    OVERDAMPED = "Overdamped response"
    OVERSHOOT = "Excessive overshoot"
    SLOW_RESPONSE = "Slow response"
    MOTOR_SATURATION = "Motor saturation"
    PROPWASH = "Propwash oscillation"
    MECHANICAL_NOISE = "Mechanical vibration"
    FILTER_ISSUE = "Filtering problem"

class Severity(Enum):
    CRITICAL = 1  # Unflyable or dangerous
    HIGH = 2      # Significant performance impact
    MEDIUM = 3    # Noticeable but manageable
    LOW = 4       # Minor improvement possible
    INFO = 5      # Informational, no action needed
```

---

## 3. Analysis Algorithms

### 3.1 Tracking Performance Analysis

**Objective:** Quantify how well the drone follows commanded rates.

```python
def analyze_tracking_performance(
    setpoint: np.ndarray,
    gyro: np.ndarray,
    axis: str,
    sample_rate: float
) -> AnalysisResult:
    """
    Calculates tracking error metrics.
    
    Metrics:
    - RMS error (overall and during active input)
    - Mean absolute error
    - Peak error
    - Steady-state error
    
    Thresholds for each axis:
    - Roll/Pitch: RMS < 30 (good), 30-50 (acceptable), >50 (poor)
    - Yaw: RMS < 5 (good), 5-10 (acceptable), >10 (poor)
    """
    
    # Calculate error
    error = setpoint - gyro
    
    # Overall metrics
    rms_error = np.sqrt(np.mean(error ** 2))
    mae = np.mean(np.abs(error))
    peak_error = np.max(np.abs(error))
    
    # Active input metrics (exclude hover)
    active_threshold = 50 if axis in ['roll', 'pitch'] else 10
    active_mask = np.abs(setpoint) > active_threshold
    
    if np.sum(active_mask) > 100:
        rms_active = np.sqrt(np.mean(error[active_mask] ** 2))
    else:
        rms_active = None
    
    # Steady-state error (low setpoint values)
    hover_mask = np.abs(setpoint) < 10
    if np.sum(hover_mask) > 100:
        ss_error = np.mean(error[hover_mask])
    else:
        ss_error = None
    
    # Determine severity
    if axis in ['roll', 'pitch']:
        if rms_error > 50:
            severity = Severity.HIGH
        elif rms_error > 30:
            severity = Severity.MEDIUM
        else:
            severity = Severity.LOW
    else:  # yaw
        if rms_error > 10:
            severity = Severity.HIGH
        elif rms_error > 5:
            severity = Severity.MEDIUM
        else:
            severity = Severity.LOW
    
    # Build result
    evidence = {
        'rms_error_overall': rms_error,
        'rms_error_active': rms_active,
        'mean_absolute_error': mae,
        'peak_error': peak_error,
        'steady_state_error': ss_error
    }
    
    # Generate recommendation if tracking is poor
    recommendation = None
    if severity in [Severity.HIGH, Severity.MEDIUM]:
        recommendation = generate_tracking_recommendation(
            axis, rms_error, rms_active, ss_error
        )
    
    return AnalysisResult(
        axis=axis,
        issue_type=IssueType.POOR_TRACKING,
        severity=severity,
        confidence=0.9,  # High confidence in error metrics
        description=f"Tracking RMS error: {rms_error:.1f}",
        evidence=evidence,
        recommendation=recommendation
    )
```

### 3.2 Oscillation Detection (Time Domain)

**Objective:** Detect sustained oscillations indicating P or I gain too high.

```python
def detect_oscillations_time_domain(
    gyro: np.ndarray,
    setpoint: np.ndarray,
    sample_rate: float,
    axis: str
) -> List[AnalysisResult]:
    """
    Detects oscillations using time-domain methods.
    
    Methods:
    1. Zero-crossing analysis
    2. Variance in sliding windows
    3. Autocorrelation
    4. Peak detection after step inputs
    """
    
    results = []
    
    # Method 1: Sliding window variance
    window_size = int(0.1 * sample_rate)  # 100ms windows
    gyro_std = pd.Series(gyro).rolling(window=window_size).std()
    
    # Define variance thresholds
    variance_threshold = {
        'roll': 25,
        'pitch': 25,
        'yaw': 8
    }
    
    high_variance_mask = gyro_std > variance_threshold[axis]
    high_variance_pct = np.sum(high_variance_mask) / len(gyro_std) * 100
    
    if high_variance_pct > 10:  # More than 10% of flight
        # This might be oscillation or just aggressive flying
        # Need to distinguish
        
        # Check if variance correlates with setpoint activity
        setpoint_activity = pd.Series(np.abs(setpoint)).rolling(window=window_size).mean()
        
        # Calculate correlation
        valid_mask = ~(np.isnan(gyro_std) | np.isnan(setpoint_activity))
        correlation = np.corrcoef(
            gyro_std[valid_mask],
            setpoint_activity[valid_mask]
        )[0, 1]
        
        # If variance is high but NOT correlated with stick input,
        # it's likely an oscillation
        if correlation < 0.5:
            results.append(AnalysisResult(
                axis=axis,
                issue_type=IssueType.P_OSCILLATION,
                severity=Severity.HIGH,
                confidence=0.7,
                description=f"Sustained oscillation detected ({high_variance_pct:.1f}% of flight)",
                evidence={
                    'variance_pct': high_variance_pct,
                    'correlation_with_input': correlation,
                    'mean_std': np.nanmean(gyro_std)
                },
                recommendation=PIDRecommendation(
                    axis=axis,
                    parameter='P',
                    current_value=None,  # Filled in by optimizer
                    recommended_value=None,
                    change_percent=-10,  # Reduce by 10%
                    rationale="Reduce P gain to dampen oscillation",
                    confidence=0.7,
                    priority=1
                )
            ))
    
    # Method 2: Detect ringing after step inputs
    step_indices = detect_step_inputs(setpoint, sample_rate)
    
    for step_idx in step_indices:
        ringing_analysis = analyze_step_response(
            gyro, setpoint, step_idx, sample_rate
        )
        
        if ringing_analysis['overshoot'] > 15:  # More than 15% overshoot
            results.append(AnalysisResult(
                axis=axis,
                issue_type=IssueType.UNDERDAMPED,
                severity=Severity.MEDIUM,
                confidence=0.8,
                description=f"Overshoot: {ringing_analysis['overshoot']:.1f}%",
                evidence=ringing_analysis,
                recommendation=PIDRecommendation(
                    axis=axis,
                    parameter='D',
                    current_value=None,
                    recommended_value=None,
                    change_percent=15,  # Increase D by 15%
                    rationale="Increase D gain to reduce overshoot",
                    confidence=0.8,
                    priority=2
                )
            ))
    
    return results
```

### 3.3 Frequency Domain Analysis

**Objective:** Identify oscillation frequencies and noise characteristics.

```python
def analyze_frequency_spectrum(
    signal: np.ndarray,
    sample_rate: float,
    axis: str,
    signal_type: str  # 'gyro', 'error', or 'gyro_unfilt'
) -> AnalysisResult:
    """
    Perform FFT analysis to identify dominant frequencies.
    
    Frequency bands of interest:
    - 0-20 Hz: I-term oscillations
    - 20-100 Hz: P-term oscillations
    - 100-300 Hz: Structural resonances
    - 300-500 Hz: Motor/propeller noise
    - >500 Hz: D-term noise amplification
    """
    
    # Remove DC component
    signal_ac = signal - np.mean(signal)
    
    # Apply window to reduce spectral leakage
    window = scipy.signal.windows.hann(len(signal_ac))
    signal_windowed = signal_ac * window
    
    # Compute FFT
    fft_vals = np.fft.rfft(signal_windowed)
    fft_freq = np.fft.rfftfreq(len(signal_windowed), 1/sample_rate)
    fft_mag = np.abs(fft_vals)
    
    # Compute power spectral density
    psd = (fft_mag ** 2) / len(signal_windowed)
    
    # Find peaks
    peaks, properties = scipy.signal.find_peaks(
        psd,
        height=np.percentile(psd, 95),  # Only significant peaks
        distance=int(5 * len(psd) / sample_rate)  # At least 5 Hz apart
    )
    
    peak_freqs = fft_freq[peaks]
    peak_magnitudes = psd[peaks]
    
    # Classify peaks
    issues = []
    
    for freq, magnitude in zip(peak_freqs, peak_magnitudes):
        if 0 < freq < 20:
            # I-term oscillation
            issues.append({
                'type': IssueType.I_OSCILLATION,
                'frequency': freq,
                'magnitude': magnitude,
                'parameter': 'I',
                'change_percent': -10
            })
        elif 20 <= freq < 100:
            # P-term oscillation
            issues.append({
                'type': IssueType.P_OSCILLATION,
                'frequency': freq,
                'magnitude': magnitude,
                'parameter': 'P',
                'change_percent': -10
            })
        elif freq >= 300:
            # High frequency noise (possibly D-term or mechanical)
            if signal_type == 'gyro_unfilt':
                # Mechanical noise
                issues.append({
                    'type': IssueType.MECHANICAL_NOISE,
                    'frequency': freq,
                    'magnitude': magnitude,
                    'parameter': None,
                    'change_percent': 0
                })
            else:
                # D-term noise amplification
                issues.append({
                    'type': IssueType.D_NOISE,
                    'frequency': freq,
                    'magnitude': magnitude,
                    'parameter': 'D',
                    'change_percent': -10
                })
    
    # Calculate total power in different bands
    band_power = {
        'low_freq': np.sum(psd[(fft_freq >= 0) & (fft_freq < 20)]),
        'mid_freq': np.sum(psd[(fft_freq >= 20) & (fft_freq < 100)]),
        'high_freq': np.sum(psd[(fft_freq >= 100) & (fft_freq < 300)]),
        'noise': np.sum(psd[fft_freq >= 300])
    }
    
    return {
        'frequencies': fft_freq,
        'psd': psd,
        'peaks': peak_freqs,
        'peak_magnitudes': peak_magnitudes,
        'band_power': band_power,
        'issues': issues
    }
```

### 3.4 Step Response Analysis

**Objective:** Characterize transient response to commanded rate changes.

```python
def analyze_step_response(
    gyro: np.ndarray,
    setpoint: np.ndarray,
    step_index: int,
    sample_rate: float
) -> Dict[str, float]:
    """
    Analyze response to a step input.
    
    Metrics:
    - Rise time (10% to 90%)
    - Settling time (within 5% of final value)
    - Overshoot percentage
    - Settling oscillations
    - Damping ratio estimate
    """
    
    # Extract window around step
    pre_samples = int(0.05 * sample_rate)  # 50ms before
    post_samples = int(0.5 * sample_rate)   # 500ms after
    
    start_idx = max(0, step_index - pre_samples)
    end_idx = min(len(gyro), step_index + post_samples)
    
    gyro_window = gyro[start_idx:end_idx]
    setpoint_window = setpoint[start_idx:end_idx]
    
    # Determine step direction and magnitude
    initial_setpoint = np.mean(setpoint_window[:pre_samples])
    final_setpoint = setpoint_window[pre_samples]
    step_magnitude = final_setpoint - initial_setpoint
    
    if abs(step_magnitude) < 50:
        # Too small to analyze reliably
        return None
    
    # Initial and final gyro values
    initial_gyro = np.mean(gyro_window[:pre_samples])
    
    # Calculate normalized response
    response = (gyro_window - initial_gyro) / step_magnitude
    target = (final_setpoint - initial_gyro) / step_magnitude
    
    # Rise time (10% to 90%)
    t_10 = None
    t_90 = None
    for i in range(pre_samples, len(response)):
        if t_10 is None and response[i] >= 0.1 * target:
            t_10 = (i - pre_samples) / sample_rate
        if t_90 is None and response[i] >= 0.9 * target:
            t_90 = (i - pre_samples) / sample_rate
            break
    
    rise_time = t_90 - t_10 if (t_10 and t_90) else None
    
    # Overshoot
    peak_response = np.max(response[pre_samples:])
    overshoot_pct = (peak_response - target) / target * 100
    
    # Settling time (within 5% of target)
    settling_threshold = 0.05
    settling_time = None
    for i in range(len(response) - 1, pre_samples, -1):
        if abs(response[i] - target) > settling_threshold * target:
            settling_time = (i - pre_samples) / sample_rate
            break
    
    # Estimate damping ratio from overshoot
    if overshoot_pct > 0:
        damping_ratio = -np.log(overshoot_pct / 100) / np.sqrt(
            np.pi**2 + np.log(overshoot_pct / 100)**2
        )
    else:
        damping_ratio = 1.0  # Critically damped or overdamped
    
    return {
        'rise_time': rise_time,
        'settling_time': settling_time,
        'overshoot_pct': overshoot_pct,
        'damping_ratio': damping_ratio,
        'step_magnitude': step_magnitude
    }

def detect_step_inputs(
    setpoint: np.ndarray,
    sample_rate: float,
    threshold: float = 50
) -> List[int]:
    """
    Detect sudden changes in setpoint (pilot stick inputs).
    """
    
    # Calculate derivative of setpoint
    setpoint_diff = np.diff(setpoint)
    
    # Smooth to avoid noise
    window_size = int(0.01 * sample_rate)  # 10ms window
    setpoint_diff_smooth = pd.Series(setpoint_diff).rolling(
        window=window_size, center=True
    ).mean()
    
    # Find peaks in derivative
    peaks, _ = scipy.signal.find_peaks(
        np.abs(setpoint_diff_smooth),
        height=threshold,
        distance=int(0.1 * sample_rate)  # At least 100ms apart
    )
    
    return peaks.tolist()
```

### 3.5 Motor Saturation Analysis

```python
def analyze_motor_saturation(
    motor_outputs: np.ndarray,  # Shape: (n_samples, 4)
    motor_range: Tuple[int, int],
    pid_outputs: Dict[str, np.ndarray],
    sample_rate: float
) -> List[AnalysisResult]:
    """
    Detect motor saturation and loss of control authority.
    """
    
    motor_min, motor_max = motor_range
    saturation_threshold = motor_max * 0.95
    
    # Detect saturation events
    saturated = np.any(motor_outputs > saturation_threshold, axis=1)
    saturation_pct = np.sum(saturated) / len(saturated) * 100
    
    results = []
    
    if saturation_pct > 5:  # More than 5% of flight
        # Find what caused saturation
        # Check correlation with PID output magnitude
        for axis in ['roll', 'pitch', 'yaw']:
            pid_magnitude = np.abs(pid_outputs[axis])
            correlation = np.corrcoef(saturated.astype(float), pid_magnitude)[0, 1]
            
            if correlation > 0.6:
                results.append(AnalysisResult(
                    axis=axis,
                    issue_type=IssueType.MOTOR_SATURATION,
                    severity=Severity.HIGH,
                    confidence=0.8,
                    description=f"Motor saturation during {axis} corrections ({saturation_pct:.1f}% of flight)",
                    evidence={
                        'saturation_pct': saturation_pct,
                        'correlation': correlation
                    },
                    recommendation=PIDRecommendation(
                        axis=axis,
                        parameter='P',
                        current_value=None,
                        recommended_value=None,
                        change_percent=-15,
                        rationale="Reduce PID gains to avoid motor saturation",
                        confidence=0.7,
                        priority=1
                    )
                ))
    
    return results
```

---

## 4. PID Recommendation Engine

### 4.1 Rule-Based System

```python
class PIDRecommendationEngine:
    """
    Generates PID adjustment recommendations based on detected issues.
    """
    
    def __init__(self, current_pids: Dict[str, PIDGains]):
        self.current_pids = current_pids
        self.recommendations = []
    
    def process_analysis_results(self, results: List[AnalysisResult]) -> List[PIDRecommendation]:
        """
        Convert analysis results into concrete PID recommendations.
        """
        
        # Group by axis
        by_axis = defaultdict(list)
        for result in results:
            by_axis[result.axis].append(result)
        
        # Generate recommendations for each axis
        for axis, axis_results in by_axis.items():
            self._generate_axis_recommendations(axis, axis_results)
        
        # Resolve conflicts and prioritize
        self._resolve_conflicts()
        self._prioritize_recommendations()
        
        return self.recommendations
    
    def _generate_axis_recommendations(self, axis: str, results: List[AnalysisResult]):
        """Generate recommendations for a single axis."""
        
        # Aggregate evidence across multiple detection methods
        issue_counts = defaultdict(int)
        issue_confidences = defaultdict(list)
        
        for result in results:
            issue_counts[result.issue_type] += 1
            issue_confidences[result.issue_type].append(result.confidence)
        
        # P gain recommendations
        if (issue_counts[IssueType.P_OSCILLATION] >= 2 or
            (issue_counts[IssueType.P_OSCILLATION] == 1 and
             np.mean(issue_confidences[IssueType.P_OSCILLATION]) > 0.8)):
            
            self.recommendations.append(PIDRecommendation(
                axis=axis,
                parameter='P',
                current_value=getattr(self.current_pids[axis], 'P'),
                recommended_value=None,  # Calculate below
                change_percent=-10,
                rationale="P-term oscillation detected in multiple analyses",
                confidence=np.mean(issue_confidences[IssueType.P_OSCILLATION]),
                priority=1
            ))
        
        # D gain recommendations
        if issue_counts[IssueType.UNDERDAMPED] > 0:
            self.recommendations.append(PIDRecommendation(
                axis=axis,
                parameter='D',
                current_value=getattr(self.current_pids[axis], 'D'),
                recommended_value=None,
                change_percent=15,
                rationale="Underdamped response with overshoot",
                confidence=np.mean(issue_confidences[IssueType.UNDERDAMPED]),
                priority=2
            ))
        
        if issue_counts[IssueType.D_NOISE] > 0:
            self.recommendations.append(PIDRecommendation(
                axis=axis,
                parameter='D',
                current_value=getattr(self.current_pids[axis], 'D'),
                recommended_value=None,
                change_percent=-10,
                rationale="D-term amplifying high-frequency noise",
                confidence=np.mean(issue_confidences[IssueType.D_NOISE]),
                priority=2
            ))
        
        # I gain recommendations
        if issue_counts[IssueType.POOR_TRACKING] > 0:
            # Check if steady-state error is present
            # (implies I gain too low)
            self.recommendations.append(PIDRecommendation(
                axis=axis,
                parameter='I',
                current_value=getattr(self.current_pids[axis], 'I'),
                recommended_value=None,
                change_percent=10,
                rationale="Poor tracking with steady-state error",
                confidence=0.7,
                priority=3
            ))
    
    def _resolve_conflicts(self):
        """Resolve contradictory recommendations."""
        
        # Check for conflicting changes to same parameter
        by_param = defaultdict(list)
        for rec in self.recommendations:
            key = (rec.axis, rec.parameter)
            by_param[key].append(rec)
        
        resolved = []
        for (axis, param), recs in by_param.items():
            if len(recs) == 1:
                resolved.append(recs[0])
            else:
                # Multiple recommendations for same parameter
                # Weight by confidence
                total_change = sum(r.change_percent * r.confidence for r in recs)
                total_confidence = sum(r.confidence for r in recs)
                avg_change = total_change / total_confidence
                
                # Use the recommendation with highest confidence
                best_rec = max(recs, key=lambda r: r.confidence)
                best_rec.change_percent = avg_change
                best_rec.rationale += " (weighted average of multiple detections)"
                resolved.append(best_rec)
        
        self.recommendations = resolved
    
    def _prioritize_recommendations(self):
        """Order recommendations by priority."""
        
        # Priority order:
        # 1. Critical safety issues (motor saturation)
        # 2. Oscillations (P gain)
        # 3. Damping (D gain)
        # 4. Tracking (I gain)
        
        self.recommendations.sort(key=lambda r: (r.priority, -r.confidence))
    
    def calculate_recommended_values(self):
        """Calculate actual recommended PID values."""
        
        for rec in self.recommendations:
            if rec.current_value is not None:
                new_value = rec.current_value * (1 + rec.change_percent / 100)
                rec.recommended_value = round(new_value, 1)
```

---

## 5. Confidence Scoring

```python
def calculate_confidence(
    detection_method: str,
    data_quality: Dict[str, float],
    flight_characteristics: Dict[str, Any]
) -> float:
    """
    Calculate confidence score for an analysis result.
    
    Factors affecting confidence:
    - Detection method reliability
    - Data quality (noise, sample rate)
    - Flight maneuvers performed
    - Agreement between multiple methods
    """
    
    base_confidence = {
        'rms_error': 0.95,
        'frequency_analysis': 0.85,
        'step_response': 0.80,
        'variance_analysis': 0.70,
        'heuristic': 0.60
    }
    
    confidence = base_confidence.get(detection_method, 0.50)
    
    # Adjust for data quality
    if data_quality['noise_level'] > 0.2:
        confidence *= 0.8
    
    if data_quality['sample_rate'] < 1500:
        confidence *= 0.9
    
    # Adjust for flight characteristics
    if flight_characteristics['aggressive_flight_pct'] < 10:
        # Not enough aggressive maneuvers to assess fully
        confidence *= 0.85
    
    return min(1.0, max(0.0, confidence))
```

---

## 6. Implementation Notes

### 6.1 Performance Considerations

- Use NumPy vectorized operations throughout
- Implement chunked processing for large log files
- Cache FFT results for reuse
- Parallelize independent analysis modules

### 6.2 Testing Strategy

- Unit tests for each analysis function
- Integration tests with known good/bad tune examples
- Regression tests to ensure consistent results
- Validation against expert tuner assessments

### 6.3 Error Handling

- Graceful degradation if data columns missing
- Validate PID recommendations are within reasonable bounds
- Detect and report corrupt or incomplete log files
- Provide fallback analyses if primary method fails

---

## 7. Next Steps

1. Implement core parsing and data structures
2. Build and test individual analysis modules
3. Implement recommendation engine
4. Validate on diverse flight logs
5. Build GUI wrapper

This specification provides the foundation for building a reliable, accurate PID analysis tool.
