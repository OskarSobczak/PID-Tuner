# Quick Start Guide

**FPV PID Tuner** - Automated drone tuning tool

**Team:** Oskar Sobczak, Brody Kruger, Eli Levin  
**Course:** MCEN 1030 | **Date:** November 23, 2026

---

## Prerequisites

**You need Python installed first!**

1. Download Python 3.10 or newer: https://www.python.org/downloads/
2. During installation: **CHECK the box "Add Python to PATH"** (very important!)
3. Restart your terminal/PowerShell after installing
4. Verify it works:
   ```bash
   python --version
   ```
   Should show: `Python 3.10.x` or higher

If `python` doesn't work, try `python3`:
```bash
python3 --version
```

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

### Step 2: Install dependencies

Open terminal/PowerShell in the project folder and run:

```bash
pip install -r requirements.txt
```

**If `pip` doesn't work, try:**
```bash
python -m pip install -r requirements.txt
```

**Or:**
```bash
python3 -m pip install -r requirements.txt
```

That's it! Installation complete.

---

## Run the Tool

```bash
python pid_tuner_gui.py
```

**If that doesn't work, try:**
```bash
python3 pid_tuner_gui.py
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

## Troubleshooting

**"python is not recognized" or "pip is not recognized"**

Your Python isn't installed or not in PATH. Fix:

1. Reinstall Python from https://www.python.org/downloads/
2. **CHECK the box "Add Python to PATH"** during installation
3. Restart your terminal/PowerShell
4. Verify: `python --version` should work

If you already installed Python:
- Close and reopen your terminal
- Try `python3` instead of `python`
- Try `python -m pip` instead of just `pip`

**"Module not found" errors**

Dependencies not installed. Run:
```bash
python -m pip install -r requirements.txt
```

**GUI won't open**

- Make sure you're in the project folder (where `pid_tuner_gui.py` is)
- Check you typed the filename correctly: `python pid_tuner_gui.py`
- Try: `python3 pid_tuner_gui.py`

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
