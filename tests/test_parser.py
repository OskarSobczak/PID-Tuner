"""
Tests for the CSV parser module

Course: MCEN 1030
Date: November 23, 2026
Team: Oskar Sobczak, Brody Kruger, Eli Levin
"""

import pytest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pid_tuner.core.parser import parse_blackbox_csv, PIDGains, get_axis_data

# Find sample log file
project_root = Path(__file__).parent.parent
SAMPLE_LOG = project_root / 'data' / '0.6.bbl.csv'
if not SAMPLE_LOG.exists():
    SAMPLE_LOG = project_root / '0.6.bbl.csv'


def test_parse_sample_log():
    """Test parsing the sample log file"""
    config, data = parse_blackbox_csv(str(SAMPLE_LOG))
    
    # Check configuration
    assert config.firmware_version == '2025.12'
    assert config.loop_freq_hz == 8000
    assert config.loop_time_us == 125
    
    # Check PID values
    assert config.roll_pid.P == 26.0
    assert config.roll_pid.I == 9.0
    assert config.roll_pid.D == 16.0
    
    assert config.pitch_pid.P == 28.0
    assert config.yaw_pid.P == 26.0
    
    # Check data
    assert len(data) > 70000
    assert 'gyroADC[0]' in data.columns
    assert 'setpoint[0]' in data.columns
    assert 'axisP[0]' in data.columns


def test_pid_gains():
    """Test PIDGains dataclass"""
    pid = PIDGains(P=25.0, I=10.0, D=15.0, FF=5.0)
    
    assert pid.P == 25.0
    assert pid.I == 10.0
    assert pid.D == 15.0
    assert pid.FF == 5.0
    
    # Test default FF value
    pid2 = PIDGains(P=20.0, I=8.0, D=12.0)
    assert pid2.FF == 0.0


def test_get_axis_data():
    """Test extracting axis data"""
    config, data = parse_blackbox_csv(str(SAMPLE_LOG))
    
    # Get roll axis data
    roll_data = get_axis_data(data, 'roll')
    
    assert roll_data['setpoint'] is not None
    assert roll_data['gyro'] is not None
    assert roll_data['error'] is not None
    assert roll_data['P'] is not None
    assert roll_data['I'] is not None
    
    # Check data is actually populated
    assert len(roll_data['setpoint']) > 0
    assert len(roll_data['gyro']) > 0


def test_derived_signals():
    """Test that derived signals are calculated"""
    config, data = parse_blackbox_csv(str(SAMPLE_LOG))
    
    # D-term should be calculated (was missing in raw log)
    assert 'axisD[0]' in data.columns
    assert data['axisD[0]'].notna().any()
    
    # Error should be calculated
    for i in range(3):
        assert f'axisError[{i}]' in data.columns


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
