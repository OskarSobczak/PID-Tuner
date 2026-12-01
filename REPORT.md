# FPV PID Tuner - Project Report

**Course:** MCEN 1030  
**Date:** November 23, 2026  
**Team:**
- Oskar Sobczak (GUI & Recommendations)
- Brody Kruger (CSV Parser)
- Eli Levin (Oscillation Detection)

**Repository:** https://github.com/brkr9244-oss/PID_Tuning

---

## Summary

Automated PID tuning tool for FPV drones that analyzes Betaflight flight logs and provides exact PID recommendations. Uses FFT-based oscillation detection to identify tuning issues by frequency: 0-20 Hz = I-term, 20-100 Hz = P-term, 100-300 Hz = resonance.

**Key Feature:** Provides exact values ("set roll_i = 76") instead of percentages, with copy-paste ready Betaflight CLI commands.

---

## Team Contributions

### Brody Kruger - CSV Parser
**File:** `pid_tuner/core/parser.py`

Parses Betaflight Blackbox CSV files:
- Extracts PID configuration from header comments
- Loads flight telemetry (gyro, setpoints, PID terms)
- Calculates derived signals (error = setpoint - gyro)
- Returns clean numpy arrays for analysis

**Key Challenge:** Betaflight stores PIDs as integers divided by 10. Had to correctly convert and handle different CSV formats between Betaflight versions.

### Eli Levin - Oscillation Detection  
**File:** `pid_tuner/analysis/oscillation.py`

Detects oscillations using signal processing:
- **Time-domain:** Variance analysis with correlation filtering
- **Frequency-domain:** FFT with Hann windowing to reduce spectral leakage
- **Classification:** 0-20 Hz (I-term), 20-100 Hz (P-term), 100-300 Hz (resonance)

**Key Challenge:** Distinguishing oscillation from aggressive flying. Solution: correlation analysis - low correlation between gyro variance and stick input indicates oscillation.

### Oskar Sobczak - GUI & Recommendations
**Files:** `pid_tuner_gui.py`, `pid_tuner/analysis/tracking.py`

Built user interface and recommendation system:
- Tkinter GUI with file browser and results display
- RMS error calculation for tracking performance
- PID recommendation logic based on oscillation type
- Master multiplier detection (when all PIDs need reduction >10%)
- Betaflight CLI command generation

**Key Challenge:** DataFrame boolean ambiguity error. Solution: Use `is None` instead of `not dataframe` for conditionals.

---

## Technical Approach

**Oscillation Detection:**
1. Rolling variance detects high gyro variance periods
2. Correlation with stick input filters out aggressive flying
3. FFT transforms gyro to frequency domain
4. Peak detection finds dominant oscillation frequencies
5. Frequency classification determines root cause (I-term, P-term, resonance)

**Recommendation Logic:**
- Frequency < 20 Hz → Reduce I gain by 15%
- Frequency 20-100 Hz → Reduce P gain by 10%
- All PIDs need reduction >10% → Suggest master multiplier

---

## Results

**Sample Analysis (data/0.6.bbl.csv):**
- Detected: Medium oscillation at 3.3 Hz
- Classification: I-term oscillation (too much integral gain)
- Recommendation: Reduce I gain from 9.0 to 7.6
- CLI Command: `set roll_i = 76`

**Testing:**
- 4/4 unit tests passing
- Successfully analyzes 78,356 sample flight (39.7 seconds)
- Correctly identifies I-term oscillation frequency

---

## Code Statistics

- **Total:** ~800 lines
- **Parser:** ~200 lines (Brody)
- **Oscillation:** ~250 lines (Eli)
- **GUI/Tracking:** ~350 lines (Oskar)
- **Tests:** ~150 lines

---

## Key Learnings

1. **Pandas Series boolean ambiguity** - Can't use `not dataframe`, must use `is None`
2. **FFT requires windowing** - Hann window reduces spectral leakage
3. **Correlation is critical** - Distinguishes oscillation from flying
4. **User experience matters** - Exact values > percentages

---

## Conclusion

Successfully created a production-ready PID tuning tool that provides data-driven recommendations with exact values and CLI commands. The tool uses established signal processing techniques (FFT, variance analysis) to detect and classify oscillations, making it practical for real-world use by FPV pilots.
