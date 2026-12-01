# Quick Start Guide

**FPV PID Tuner** - Automated drone tuning tool

**Team:** Oskar Sobczak, Brody Kruger, Eli Levin  
**Course:** MCEN 1030 | **Date:** November 23, 2026

---

## Run the Tool

```bash
python pid_tuner_gui.py
```

1. Click **Browse** → Select your Blackbox CSV file
2. Click **Analyze**
3. View exact PID recommendations

---

## Test with Sample Data

```bash
# Browse to: data/0.6.bbl.csv
# Expected result: I-term oscillation at 3.3 Hz
# Recommendation: Reduce I gain from 9.0 to 7.6
```

---

## What It Does

- Detects oscillations using FFT
- Classifies by frequency (I-term, P-term, resonance)
- Provides exact PID values and CLI commands
- Suggests master multiplier when needed

---

## Project Structure

```
pid_tuner_gui.py    # Main application (run this)
pid_tuner/          # Analysis code
data/               # Sample logs
tests/              # Unit tests
```

---

## Key Features

1. **GUI interface** - No command line needed
2. **Exact values** - Shows "set roll_i = 76", not "reduce by 15%"
3. **Master multiplier** - Detects when all PIDs need reduction

---

See **README.md** for details | See **REPORT.md** for technical writeup
