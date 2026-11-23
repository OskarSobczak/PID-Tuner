# Getting Started - Development Guide

This guide will help you begin development on the Automated PID Tuning Tool.

---

## Quick Start Summary

**You are here:** Planning phase complete, ready to begin Phase 1 implementation.

**Next milestone:** Working CLI tool that analyzes Blackbox logs and reports basic metrics.

**Time to first working prototype:** 2-3 weeks

---

## Step 1: Review the Documentation (30-60 minutes)

Read in this order:

1. **EXECUTIVE_SUMMARY.md** ← Start here for overview
2. **FEASIBILITY_ANALYSIS.md** ← Detailed findings  
3. **TECHNICAL_SPECIFICATION.md** ← Algorithm details
4. **PROJECT_ROADMAP.md** ← Development timeline
5. **README.md** ← Project overview

**Key takeaway:** This project is feasible and the approach is sound.

---

## Step 2: Set Up Development Environment (30 minutes)

### Create Project Structure

```bash
cd "c:\Users\osobczak\Downloads\Coding PID tuner"

# Create package structure
mkdir pid_tuner
mkdir pid_tuner\core
mkdir pid_tuner\analysis  
mkdir pid_tuner\tuning
mkdir pid_tuner\ui
mkdir pid_tuner\utils
mkdir tests
mkdir tests\data
mkdir docs
mkdir examples

# Create __init__.py files
New-Item pid_tuner\__init__.py
New-Item pid_tuner\core\__init__.py
New-Item pid_tuner\analysis\__init__.py
New-Item pid_tuner\tuning\__init__.py
New-Item pid_tuner\ui\__init__.py
New-Item pid_tuner\utils\__init__.py
New-Item tests\__init__.py
```

### Set Up Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install pandas numpy scipy matplotlib pytest pytest-cov

# Create requirements.txt
pip freeze > requirements.txt
```

### Initialize Git Repository

```bash
git init
git add .
git commit -m "Initial project structure"
```

---

## Step 3: First Code - CSV Parser (Day 1-2)

Create `pid_tuner/core/parser.py`:

```python
"""
Betaflight Blackbox CSV Parser
"""

from dataclasses import dataclass
from typing import Dict, Tuple
import pandas as pd
import numpy as np


@dataclass
class PIDGains:
    """PID gain values for one axis"""
    P: float
    I: float
    D: float
    FF: float = 0.0


@dataclass  
class FlightControllerConfig:
    """Flight controller configuration from log metadata"""
    firmware_version: str
    loop_time_us: int
    loop_freq_hz: float
    
    roll_pid: PIDGains
    pitch_pid: PIDGains
    yaw_pid: PIDGains
    
    dterm_lpf_hz: int = 0
    gyro_lpf_hz: int = 0


def parse_blackbox_csv(filepath: str) -> Tuple[FlightControllerConfig, pd.DataFrame]:
    """
    Parse Betaflight Blackbox CSV file.
    
    Returns:
        config: Flight controller configuration
        data: Telemetry dataframe
    """
    
    metadata = {}
    data_start_line = 0
    
    # Read header to extract metadata
    with open(filepath, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            if line.startswith('"loopIteration"'):
                data_start_line = i
                break
            
            # Parse metadata line
            parts = line.strip().split('","')
            if len(parts) >= 2:
                key = parts[0].strip('"')
                value = parts[1].strip('"')
                metadata[key] = value
    
    # Parse PID values
    def parse_pid(pid_string: str) -> PIDGains:
        """Parse PID string like '26,9,16,16,0'"""
        values = [float(x) for x in pid_string.split(',')]
        return PIDGains(
            P=values[0],
            I=values[1], 
            D=values[2],
            FF=values[3] if len(values) > 3 else 0.0
        )
    
    # Build config
    loop_time = int(metadata.get('looptime', 125))
    config = FlightControllerConfig(
        firmware_version=metadata.get('firmware', 'unknown'),
        loop_time_us=loop_time,
        loop_freq_hz=1_000_000 / loop_time,
        roll_pid=parse_pid(metadata.get('rollPID', '0,0,0,0')),
        pitch_pid=parse_pid(metadata.get('pitchPID', '0,0,0,0')),
        yaw_pid=parse_pid(metadata.get('yawPID', '0,0,0,0')),
        dterm_lpf_hz=int(metadata.get('dterm_lpf_hz', 0)),
        gyro_lpf_hz=int(metadata.get('gyro_lowpass_hz', 0))
    )
    
    # Read telemetry data
    df = pd.read_csv(filepath, skiprows=data_start_line)
    
    return config, df


if __name__ == '__main__':
    # Test with sample log
    config, data = parse_blackbox_csv('0.6.bbl.csv')
    
    print("=== Configuration ===")
    print(f"Firmware: {config.firmware_version}")
    print(f"Loop freq: {config.loop_freq_hz:.0f} Hz")
    print(f"\nRoll PID:  P={config.roll_pid.P}  I={config.roll_pid.I}  D={config.roll_pid.D}")
    print(f"Pitch PID: P={config.pitch_pid.P}  I={config.pitch_pid.I}  D={config.pitch_pid.D}")
    print(f"Yaw PID:   P={config.yaw_pid.P}  I={config.yaw_pid.I}  D={config.yaw_pid.D}")
    
    print(f"\n=== Data ===")
    print(f"Samples: {len(data):,}")
    print(f"Duration: {(data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000:.1f} seconds")
    print(f"Columns: {len(data.columns)}")
```

**Test it:**

```bash
cd pid_tuner\core
python parser.py
```

---

## Step 4: Basic Analysis Module (Day 3-4)

Create `pid_tuner/analysis/tracking.py`:

```python
"""
Tracking performance analysis
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import Optional


@dataclass
class TrackingMetrics:
    """Tracking performance metrics for one axis"""
    axis: str
    rms_error: float
    rms_error_active: Optional[float]
    mean_absolute_error: float
    peak_error: float
    steady_state_error: Optional[float]


def analyze_tracking(
    setpoint: np.ndarray,
    gyro: np.ndarray,
    axis: str
) -> TrackingMetrics:
    """
    Calculate tracking performance metrics.
    
    Args:
        setpoint: Commanded rate
        gyro: Actual rate from gyro
        axis: 'roll', 'pitch', or 'yaw'
    
    Returns:
        TrackingMetrics with calculated values
    """
    
    # Calculate error
    error = setpoint - gyro
    
    # Overall metrics
    rms_error = np.sqrt(np.mean(error ** 2))
    mae = np.mean(np.abs(error))
    peak_error = np.max(np.abs(error))
    
    # Active input metrics
    active_threshold = 50 if axis in ['roll', 'pitch'] else 10
    active_mask = np.abs(setpoint) > active_threshold
    
    if np.sum(active_mask) > 100:
        rms_active = np.sqrt(np.mean(error[active_mask] ** 2))
    else:
        rms_active = None
    
    # Steady-state error (hover)
    hover_mask = np.abs(setpoint) < 10
    if np.sum(hover_mask) > 100:
        ss_error = np.mean(error[hover_mask])
    else:
        ss_error = None
    
    return TrackingMetrics(
        axis=axis,
        rms_error=rms_error,
        rms_error_active=rms_active,
        mean_absolute_error=mae,
        peak_error=peak_error,
        steady_state_error=ss_error
    )


def assess_tracking_quality(metrics: TrackingMetrics) -> str:
    """
    Assess tracking quality based on metrics.
    
    Returns:
        'Good', 'Acceptable', or 'Poor'
    """
    
    if metrics.axis in ['roll', 'pitch']:
        if metrics.rms_error < 30:
            return 'Good'
        elif metrics.rms_error < 50:
            return 'Acceptable'
        else:
            return 'Poor'
    else:  # yaw
        if metrics.rms_error < 5:
            return 'Good'
        elif metrics.rms_error < 10:
            return 'Acceptable'
        else:
            return 'Poor'
```

---

## Step 5: CLI Tool (Day 5)

Create `analyze_log.py` in root directory:

```python
"""
Command-line tool for analyzing Blackbox logs
"""

import sys
from pathlib import Path
from pid_tuner.core.parser import parse_blackbox_csv
from pid_tuner.analysis.tracking import analyze_tracking, assess_tracking_quality


def main():
    if len(sys.argv) < 2:
        print("Usage: python analyze_log.py <blackbox_csv_file>")
        sys.exit(1)
    
    filepath = sys.argv[1]
    
    if not Path(filepath).exists():
        print(f"Error: File not found: {filepath}")
        sys.exit(1)
    
    print("Parsing log file...")
    config, data = parse_blackbox_csv(filepath)
    
    print("\n" + "="*70)
    print("BETAFLIGHT BLACKBOX ANALYSIS")
    print("="*70)
    
    # Configuration
    print(f"\nFirmware: {config.firmware_version}")
    print(f"Loop frequency: {config.loop_freq_hz:.0f} Hz")
    print(f"Duration: {(data['time'].iloc[-1] - data['time'].iloc[0]) / 1_000_000:.1f} seconds")
    print(f"Samples: {len(data):,}")
    
    # Current PIDs
    print("\n" + "-"*70)
    print("CURRENT PID VALUES")
    print("-"*70)
    print(f"Roll:  P={config.roll_pid.P:5.1f}  I={config.roll_pid.I:5.1f}  D={config.roll_pid.D:5.1f}")
    print(f"Pitch: P={config.pitch_pid.P:5.1f}  I={config.pitch_pid.I:5.1f}  D={config.pitch_pid.D:5.1f}")
    print(f"Yaw:   P={config.yaw_pid.P:5.1f}  I={config.yaw_pid.I:5.1f}  D={config.yaw_pid.D:5.1f}")
    
    # Tracking analysis
    print("\n" + "-"*70)
    print("TRACKING PERFORMANCE")
    print("-"*70)
    
    for i, axis in enumerate(['roll', 'pitch', 'yaw']):
        setpoint = data[f'setpoint[{i}]'].values
        gyro = data[f'gyroADC[{i}]'].values
        
        metrics = analyze_tracking(setpoint, gyro, axis)
        quality = assess_tracking_quality(metrics)
        
        print(f"\n{axis.capitalize()} Axis: {quality}")
        print(f"  RMS Error: {metrics.rms_error:.2f}")
        if metrics.rms_error_active:
            print(f"  RMS Error (active): {metrics.rms_error_active:.2f}")
        print(f"  Mean Absolute Error: {metrics.mean_absolute_error:.2f}")
        print(f"  Peak Error: {metrics.peak_error:.1f}")
        if metrics.steady_state_error:
            print(f"  Steady-State Error: {metrics.steady_state_error:.2f}")
    
    print("\n" + "="*70)
    print("Analysis complete!")
    print("="*70)


if __name__ == '__main__':
    main()
```

**Test it:**

```bash
python analyze_log.py "0.6.bbl.csv"
```

---

## Step 6: Add Tests (Day 6)

Create `tests/test_parser.py`:

```python
"""
Tests for CSV parser
"""

import pytest
import numpy as np
from pid_tuner.core.parser import parse_blackbox_csv, PIDGains


def test_parse_sample_log():
    """Test parsing the sample log"""
    config, data = parse_blackbox_csv('0.6.bbl.csv')
    
    # Check config
    assert config.firmware_version == '2025.12'
    assert config.loop_freq_hz == 8000
    
    # Check PIDs
    assert config.roll_pid.P == 26.0
    assert config.roll_pid.I == 9.0
    assert config.roll_pid.D == 16.0
    
    # Check data
    assert len(data) > 70000  # Should have ~78k samples
    assert 'gyroADC[0]' in data.columns
    assert 'setpoint[0]' in data.columns


def test_pid_gains():
    """Test PIDGains dataclass"""
    pid = PIDGains(P=25.0, I=10.0, D=15.0, FF=5.0)
    
    assert pid.P == 25.0
    assert pid.I == 10.0
    assert pid.D == 15.0
    assert pid.FF == 5.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
```

**Run tests:**

```bash
pytest tests/ -v
```

---

## Step 7: Create First Release (Day 7)

At this point you have:
- ✓ CSV parser that extracts configuration and data
- ✓ Basic tracking analysis
- ✓ Working CLI tool
- ✓ Unit tests

**Tag this as v0.1.0:**

```bash
git add .
git commit -m "Phase 1 Milestone: Basic analysis working"
git tag -a v0.1.0 -m "Version 0.1.0 - Basic tracking analysis"
```

---

## What You'll Have After Week 1

A working command-line tool that:

```
> python analyze_log.py 0.6.bbl.csv

======================================================================
BETAFLIGHT BLACKBOX ANALYSIS
======================================================================

Firmware: 2025.12
Loop frequency: 8000 Hz
Duration: 39.7 seconds
Samples: 78,356

----------------------------------------------------------------------
CURRENT PID VALUES
----------------------------------------------------------------------
Roll:  P= 26.0  I=  9.0  D= 16.0
Pitch: P= 28.0  I= 10.0  D= 16.0
Yaw:   P= 26.0  I=  9.0  D=  0.0

----------------------------------------------------------------------
TRACKING PERFORMANCE
----------------------------------------------------------------------

Roll Axis: Acceptable
  RMS Error: 31.18
  RMS Error (active): 38.27
  Mean Absolute Error: 19.46
  Peak Error: 199.0
  Steady-State Error: 0.72

Pitch Axis: Acceptable
  RMS Error: 32.45
  RMS Error (active): 37.20
  Mean Absolute Error: 18.54
  Peak Error: 522.0
  Steady-State Error: -0.81

Yaw Axis: Good
  RMS Error: 2.95
  Mean Absolute Error: 1.90
  Peak Error: 87.0

======================================================================
Analysis complete!
======================================================================
```

---

## Next Steps (Week 2+)

Once you have the basic tool working:

1. **Add More Analysis**
   - Flight segmentation
   - Oscillation detection
   - FFT analysis

2. **Implement Recommendations**
   - Rule-based system
   - Confidence scoring
   - Output formatting

3. **Build GUI**
   - Choose framework (PyQt6 recommended)
   - Design main window
   - Add plotting

4. **Collect Test Data**
   - Get logs from different drones
   - Label known issues
   - Validate recommendations

---

## Development Workflow

### Daily Development Cycle

1. **Morning:** Review progress, plan today's task
2. **Code:** Implement one feature/module
3. **Test:** Write and run unit tests
4. **Validate:** Test with sample log
5. **Commit:** Save working state to git
6. **Document:** Update README or docs

### Weekly Milestones

- End of Week 1: Basic CLI tool working
- End of Week 2: Oscillation detection added
- End of Week 3: Frequency analysis complete
- End of Week 4: Basic recommendations working

---

## Helpful Commands

```bash
# Run all tests
pytest tests/ -v

# Run tests with coverage
pytest tests/ --cov=pid_tuner --cov-report=html

# Check code style (optional)
pip install flake8
flake8 pid_tuner/

# Format code (optional)
pip install black
black pid_tuner/

# Run analysis on sample log
python analyze_log.py "0.6.bbl.csv"

# Generate documentation (future)
pip install sphinx
sphinx-build -b html docs/ docs/_build
```

---

## Troubleshooting

### Common Issues

**Import errors:**
```bash
# Make sure you're in project root
cd "c:\Users\osobczak\Downloads\Coding PID tuner"

# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Check PYTHONPATH
$env:PYTHONPATH = (Get-Location).Path
```

**CSV parsing fails:**
- Check file encoding (should be UTF-8)
- Verify CSV format matches Betaflight Blackbox Explorer export
- Check for corrupt or incomplete log

**Tests fail:**
- Ensure sample log (0.6.bbl.csv) is in project root
- Check file paths in tests
- Verify all dependencies installed

---

## Resources

### Documentation
- [NumPy Documentation](https://numpy.org/doc/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [SciPy Documentation](https://docs.scipy.org/doc/scipy/)
- [Matplotlib Documentation](https://matplotlib.org/stable/)

### Betaflight Resources
- [Betaflight Wiki](https://betaflight.com/docs/wiki/tuning)
- [Blackbox Explorer](https://github.com/betaflight/blackbox-log-viewer)
- [PID Tuning Guide](https://oscarliang.com/betaflight-pid-tuning/)

### Control Systems Theory
- Classical PID control
- Step response analysis
- Frequency response analysis
- Bode plots and stability

---

## Get Help

If you get stuck:

1. Check the technical specification (TECHNICAL_SPECIFICATION.md)
2. Review sample analysis script (analyze_blackbox.py)
3. Look at test files for examples
4. Debug with print statements and small datasets
5. Test individual functions in isolation

---

## Celebrate Progress!

After completing the first working version:

- You'll have analyzed your first log automatically
- You'll understand the data structure deeply
- You'll have a foundation for all future features
- You'll have proven the concept works

**Remember:** Start simple, test thoroughly, iterate based on results.

Good luck! 🚀
