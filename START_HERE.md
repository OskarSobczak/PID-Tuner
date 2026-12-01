# Quick Start Guide

**FPV PID Tuner** - Automated drone tuning tool

**Team:** Oskar Sobczak, Brody Kruger, Eli Levin  
**Course:** MCEN 1030 | **Date:** November 23, 2026

---

## Download & Install

### Step 1: Download this project

**Option A - Download ZIP (easiest):**
1. Click the green **Code** button on GitHub
2. Click **Download ZIP**
3. Extract the ZIP file to your computer

**Option B - Clone with Git:**
```bash
git clone https://github.com/brkr9244-oss/PID_Tuning.git
cd PID_Tuning
```

### Step 2: Install Python dependencies

```bash
pip install -r requirements.txt
```

That's it! Installation complete.

---

## Run the Tool

```bash
python pid_tuner_gui.py
```

Then:
1. Click **Browse** → Select your Blackbox CSV file
2. Click **Analyze**
3. View exact PID recommendations with Betaflight CLI commands

---

## Test with Sample Data

The project includes a sample flight log in `data/0.6.bbl.csv`

**Expected Result:**
- Oscillation detected at 3.3 Hz (I-term issue)
- Recommendation: Reduce I gain from 9.0 to 7.6
- CLI command: `set roll_i = 76`

---

## Requirements

- **Python 3.10 or higher** ([Download here](https://www.python.org/downloads/))
- **Dependencies:** pandas, numpy, scipy, tkinter (auto-installed via requirements.txt)

---

## Troubleshooting

**"python not found"**
- Install Python from https://www.python.org/downloads/
- Make sure to check "Add Python to PATH" during installation

**"Module not found"**
```bash
pip install -r requirements.txt
```

**GUI won't open**
- Make sure you're in the project folder
- Run: `python pid_tuner_gui.py`

---

## What This Tool Does

1. Loads Betaflight Blackbox CSV files
2. Detects oscillations using FFT analysis
3. Classifies by frequency: I-term (0-20 Hz), P-term (20-100 Hz), resonance (100-300 Hz)
4. Provides exact PID values and copy-paste Betaflight CLI commands

**Key Features:**
- GUI interface (no command line needed)
- Exact values (not percentages)
- Master multiplier detection

---

**See README.md for overview | See REPORT.md for technical details**
