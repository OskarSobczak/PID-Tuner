# FPV PID Tuner

Automated PID tuning tool for FPV drones using Betaflight Blackbox logs.

**Course:** MCEN 1030  
**Date:** November 23, 2026  
**Team:**
- Oskar Sobczak
- Brody Kruger  
- Eli Levin

---

## Features

- **GUI Interface** - File browser and visual results
- **Exact PID Values** - Shows specific numbers (e.g., "set roll_i = 76"), not percentages
- **Master Multiplier Detection** - Suggests simplified tuning when needed
- **FFT Oscillation Detection** - Identifies I-term, P-term, and resonance issues

---

## Example Output

```
RECOMMENDED PID CHANGES:

1. ROLL - I gain
   Current:     9.0
   Recommended: 7.6
   
   Betaflight CLI:
   set roll_i = 76
```

---

## How It Works

1. **Parser** - Extracts PID values and telemetry from CSV
2. **FFT Analysis** - Detects oscillation frequencies (3-10 Hz = I-term issue)
3. **Recommendations** - Provides exact values and CLI commands

---

## Project Structure

```
pid_tuner_gui.py    # Main application
pid_tuner/          # Analysis code
  ├── core/         # CSV parser (Brody Kruger)
  └── analysis/     # Oscillation (Eli Levin) & Tracking (Oskar Sobczak)
data/               # Sample logs
tests/              # Unit tests
```

---

## License

MIT License
