# FPV PID Tuner

Automated PID tuning tool for FPV drones using Betaflight Blackbox logs.

**Course:** MCEN 1030  
**Date:** November 23, 2026  
**Team:**
- Oskar Sobczak
- Brody Kruger  
- Eli Levin

---

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the GUI
python pid_tuner_gui.py
```

1. Click **Browse** and select your Blackbox CSV file
2. Click **Analyze**
3. View exact PID recommendations with Betaflight CLI commands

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

## Requirements

- Python 3.10+
- pandas, numpy, scipy, tkinter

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
