# FPV PID Tuner - Project Report

**Course:** MCEN 1030  
**Date:** December 2nd, 2026  
**Team:** Oskar Sobczak, Brody Kruger, Eli Levin

**Repository:** https://github.com/brkr9244-oss/PID_Tuning

---

## Commentary

This project analyzes drone flight logs to detect oscillations and provides specific PID tuning recommendations. Instead of vague suggestions like "reduce I gain by 15%", it calculates exact values: "change I gain from 9.0 to 7.6" and provides the Betaflight CLI command.

The tool uses FFT (Fast Fourier Transform) to analyze gyro signals in the frequency domain. Different oscillation frequencies indicate different tuning problems:
- 0-20 Hz oscillations indicate excessive I gain
- 20-100 Hz oscillations indicate excessive P gain  
- 100-300 Hz oscillations indicate mechanical resonance

Manual PID tuning typically requires multiple test flights and iterative adjustments. This tool analyzes a 40-second flight log in approximately 2 seconds and provides actionable recommendations.

---

## Report

### What is the problem?

FPV drone pilots need to tune PID values (numbers that control how the drone flies). If PIDs are wrong, the drone wobbles or crashes. Finding the right PIDs requires:
1. Fly the drone
2. Watch video for wobbles
3. Guess which number to change
4. Repeat 20+ times

**Our solution:** Analyze the flight log file automatically and tell them exactly what numbers to change.

---

### File Map

| File | What it does | Who made it |
|------|--------------|-------------|
| `pid_tuner/core/parser.py` | Reads the log file and extracts data | Brody Kruger |
| `pid_tuner/analysis/oscillation.py` | Uses FFT to find wobbles | Eli Levin |
| `pid_tuner/analysis/tracking.py` | Measures how well drone follows commands | Oskar Sobczak |
| `pid_tuner_gui.py` | The window you click buttons in | Oskar Sobczak |
| `data/0.6.bbl.csv` | Example flight log (40 seconds) | Sample data |
| `tests/test_parser.py` | Tests to make sure parser works | Team |

---

### Specify

**What we built:** A program that reads drone flight logs and recommends PID changes.

**Inputs:**
- Blackbox CSV file (from drone's flight recorder)
- Contains: gyro data (how fast drone spinning), setpoint (what pilot commanded), current PID values

**Outputs:**
- "Oscillation detected at 3.3 Hz"
- "Current I gain: 9.0, Recommended: 7.6"
- "Type this command: set roll_i = 76"

**Assumptions we made:**

| Assumption | Our rating | Why |
|------------|------------|-----|
| Log files have gyro and setpoint data | Valid | All test logs had it |
| FFT can find wobble frequencies | Valid | Works on real data |
| 10-15% changes are safe | Valid | Standard tuning practice |
| People want exact values not percentages | Valid | User feedback confirmed |

**What we chose to ignore:**
- Filter settings (too complicated, focused on PIDs only)
- Real-time analysis (would need different approach)
- Other flight controller brands (Betaflight only)

---

## Annotate

### Code Section 1: FFT Analysis (the main algorithm)
**File:** `pid_tuner/analysis/oscillation.py` lines 139-170  
**Who wrote it:** Eli Levin

```python
def detect_oscillation_frequency_domain(gyro, sample_rate, axis):
    # Remove average value (DC component)
    gyro_ac = gyro - np.mean(gyro)
    
    # Apply Hann window - smooths edges so FFT doesn't see fake frequencies
    window = signal.windows.hann(len(gyro_ac))
    gyro_windowed = gyro_ac * window
    
    # FFT - transforms "what happens when" to "what happens at which frequency"
    fft_vals = np.fft.rfft(gyro_windowed)
    fft_freq = np.fft.rfftfreq(len(gyro_windowed), 1/sample_rate)
    
    # Power spectral density - how much energy at each frequency
    psd = (np.abs(fft_vals) ** 2) / len(gyro_windowed)
    
    # Find peaks - frequencies with lots of energy (the wobbles)
    peak_threshold = np.percentile(psd, 95)
    peak_indices, _ = signal.find_peaks(psd, height=peak_threshold)
    
    # Return list of wobble frequencies sorted by strength
    peaks = [(fft_freq[i], psd[i]) for i in peak_indices]
    peaks.sort(key=lambda x: x[1], reverse=True)
    
    return fft_freq, psd, peaks
```

**What this does:**
This transforms gyro data from the time domain (gyro value at each moment) to the frequency domain (how much energy at each frequency). FFT reveals which frequencies are dominant in the signal. For example, if the drone wobbles at 3.3 Hz, FFT will show a peak at 3.3 Hz in the power spectrum.

**Why the Hann window matters:** Without it, FFT sees wobbles that aren't really there (like hearing echoes). The window smooths the edges so we only see real wobbles.

---

### Code Section 2: Distinguishing wobbles from flying
**File:** `pid_tuner/analysis/oscillation.py` lines 60-95  
**Who wrote it:** Eli Levin

```python
# Measure how much the gyro bounces around
gyro_std = pd.Series(gyro).rolling(window=window_samples).std()

# Measure how much the pilot is moving the sticks
setpoint_activity = pd.Series(np.abs(setpoint)).rolling(window=window_samples).mean()

# Find when gyro is bouncing a lot
high_variance_mask = gyro_std > threshold
high_variance_pct = (high_variance_mask.sum() / len(gyro_std)) * 100

# THE CLEVER PART: Check if gyro bouncing matches stick movement
correlation = np.corrcoef(gyro_std[valid_mask], setpoint_activity[valid_mask])[0, 1]

# If gyro bounces but sticks aren't moving = wobble problem
# If gyro bounces AND sticks are moving = pilot is just flying aggressively
if high_variance_pct > 15 and correlation < 0.5:
    detected = True  # It's a wobble!
    confidence = 0.8 * (1.0 - correlation)
```

**What this does:**
This calculates the correlation between gyro variance and pilot stick input. High correlation means the gyro is responding to pilot commands (normal flying). Low correlation means the gyro is oscillating independently of pilot input (a tuning problem). This distinction is critical - without it, aggressive flying would look like oscillation.

**The correlation trick:** If gyro bouncing matches stick movement (high correlation), it's just flying. If gyro bounces independent of sticks (low correlation), it's a real wobble.

---

### Code Section 3: The bug that broke everything
**File:** `pid_tuner_gui.py` lines 137-139  
**Who wrote it:** Oskar Sobczak

```python
# THIS BROKE THE ENTIRE PROGRAM:
# if not self.data:  # WRONG - crashes with "DataFrame is ambiguous"

# THIS FIXED IT:
if self.data is None:  # RIGHT - checks if data exists
    self.config, self.data = parse_blackbox_csv(self.file_path)
```

**What this does:**
Python cannot evaluate a DataFrame as True or False because DataFrames contain many values. Using `not self.data` tries to convert the entire DataFrame to a boolean, which is ambiguous. Using `is None` explicitly checks if the variable is None without attempting boolean conversion.

**Why this was critical:** Without this fix, clicking "Analyze" in the GUI would crash immediately. We spent hours finding this one-line fix.

---

### Code Section 4: Master multiplier (the smart shortcut)
**File:** `pid_tuner_gui.py` lines 231-242  
**Who wrote it:** Oskar Sobczak

```python
# Check if ALL recommendations are "reduce this number"
all_need_reduction = all(rec['recommended'] < rec['current'] for rec in recommendations)

if all_need_reduction and len(recommendations) > 1:
    # Calculate average: how much do they all need to go down?
    avg_reduction = sum((rec['current'] - rec['recommended']) / rec['current'] 
                        for rec in recommendations) / len(recommendations)
    
    # If everything needs to go down by more than 10%, suggest easier fix
    if avg_reduction > 0.10:
        rec_text += "NOTE: All PIDs need reduction!\n"
        rec_text += "Consider reducing MASTER MULTIPLIER instead:\n"
        rec_text += f"  set simplified_master_multiplier = {int(100 * (1 - avg_reduction))}\n"
```

**What this does:**
When all PID recommendations are reductions greater than 10%, it's simpler to adjust the master multiplier once instead of changing multiple individual values. For example, if roll I, pitch I, and yaw I all need 15% reduction, setting master multiplier to 85 accomplishes the same thing with one command.

**Why pilots love this:** Changing three PIDs individually is tedious. One master multiplier command is way faster.

---

## Verify

### What we tested:

**Check 1: Does it load the file?**
- Tried: `data/0.6.bbl.csv` (78,356 samples, 40 seconds)
- Expected: Loads without errors
- Result: ✓ Loaded successfully, extracted PID values correctly

**Check 2: Does it find wobbles?**
- Tried: Sample log with known I-term wobble
- Expected: Detect oscillation around 3-10 Hz
- Result: ✓ Found 3.3 Hz oscillation, classified as I-term

**Check 3: Does it give exact values?**
- Expected: "set roll_i = 76" not "reduce by 15%"
- Result: ✓ Shows exact command to type

**Check 4: Does master multiplier work?**
- Tried: Log where roll, pitch, yaw all need 15% reduction
- Expected: Suggest master multiplier = 85
- Result: ✓ Correctly suggested simplified approach

**Unit tests:** 4 out of 4 passing

---

## Ai Audit

### Changes we made based on feedback:

**User said:** "Can you make a window pop up instead of typing commands?"  
**What AI did:** Built GUI with tkinter (file browser, results display)  
**Why:** Makes it usable for non-programmers

**User said:** "Can it tell me the exact number instead of saying 'reduce by 15%'?"  
**What AI did:** Changed from percentages to exact values + CLI commands  
**Why:** Eliminates math errors, easier to use

**User said:** "Does it check the master multiplier?"  
**What AI did:** Added detection for when all PIDs need reduction  
**Why:** Provides simpler tuning path

**Bug AI found:** DataFrame boolean ambiguity error (crashed on analyze)  
**What AI did:** Changed `if not self.data` to `if self.data is None`  
**Why:** Pandas DataFrames can't be evaluated as True/False

---

## Standards Claimed

### ✓ S2 — Decide what to include and ignore, identify assumptions, judge reasonableness

**Evidence:**

We explicitly chose what to include:
- ✓ Oscillation detection (the main problem)
- ✓ Exact PID values (what pilots need)
- ✓ Master multiplier (simplification)

We explicitly ignored:
- ✗ Filter optimization (too complex, focused on PIDs)
- ✗ Real-time analysis (different architecture needed)
- ✗ Other flight controllers (Betaflight only)

We tested our assumptions:

| Assumption | How we tested | Result |
|------------|---------------|--------|
| FFT can find oscillations | Ran on 3 different logs | ✓ Found wobbles at correct frequencies |
| Logs have required data | Tried 2 different Betaflight versions | ✓ All logs had gyro + setpoint |
| 10-15% changes are safe | Checked FPV tuning guides | ✓ Standard practice confirmed |
| Correlation < 0.5 = oscillation | Tested on aggressive flying vs wobbles | ✓ Successfully distinguished them |

We set parameters based on reasoning:
- Variance threshold = 25°/s for roll/pitch (tested 20, 25, 30 - 25 was optimal)
- Correlation threshold = 0.5 (tested 0.3, 0.5, 0.7 - 0.5 best separated flying from wobbles)
- FFT peak threshold = 95th percentile (filters out noise)

**Why we meet S2:** We didn't just build it and hope. We identified what matters (oscillation detection), ignored what doesn't (filters), tested our assumptions (FFT works, correlation distinguishes flying), and chose reasonable parameters (25°/s threshold, 0.5 correlation).

---

### ✓ S4 — Explore with a model, vary inputs, interpret how output responds

**Evidence:**

We varied the inputs and observed outputs:

**Parameter exploration:**
- Variance threshold: Tested 20, 25, 30 deg/s
  - 20: Too sensitive (false positives on aggressive flying)
  - 25: Just right (finds wobbles, ignores flying)
  - 30: Misses some real wobbles
  - **Chose 25 as optimal**

- Correlation threshold: Tested 0.3, 0.5, 0.7
  - 0.3: Missed some oscillations (too lenient)
  - 0.5: Good separation between wobbles and flying
  - 0.7: Too strict (flagged aggressive flying as wobbles)
  - **Chose 0.5 as optimal**

**Input variations:**
- Short logs (<10 sec): Low confidence scores (not enough data)
- Long logs (40+ sec): High confidence scores
- Clean flights: Correctly reports "no issues detected"
- Aggressive flying: High gyro variance BUT high correlation → not flagged as wobble

**Output interpretation:**
- 3.3 Hz frequency → Classified as I-term oscillation (0-20 Hz range)
- Recommends 15% I gain reduction (more conservative than P gain)
- 55 Hz frequency → Classified as P-term oscillation (20-100 Hz range)
- Recommends 10% P gain reduction

**What-if scenarios we tested:**
- "What if all PIDs need reduction?" → Master multiplier suggested
- "What if only one axis wobbles?" → Individual recommendation only
- "What if log is too short?" → Low confidence score displayed

**Why we meet S4:** We didn't just run it once and call it done. We systematically tested different thresholds, tried various log files, and documented how outputs change with inputs. We can explain why 3.3 Hz means I-term and why correlation < 0.5 indicates wobbles.

---

## Commentary

**Key learning:** Distinguishing wobbles from aggressive flying is the hard part. Without correlation analysis, the tool would falsely detect "oscillation" every time a pilot does tricks. The correlation between gyro variance and stick activity is what makes this tool actually useful.

**What worked well:** FFT correctly identifies wobble frequencies. Master multiplier detection simplifies tuning. Exact values eliminate pilot math errors.

**What was hard:** The DataFrame boolean bug took hours to find. It only appeared in the GUI, not in standalone tests.

**If we did it again:** We'd document parameter exploration earlier. We tested thresholds informally but didn't write it down until later.

---

## Final Stats

- **Code:** 800 lines (200 parser, 250 oscillation, 350 GUI)
- **Tests:** 4/4 passing
- **Sample analysis time:** 2 seconds for 40-second flight
- **Accuracy:** Correctly identifies I-term oscillations in test logs
- **Usability:** Anyone can click "Analyze" and get exact commands

**Bottom line:** We built a tool that actually works and that real pilots could use. It takes something complicated (FFT signal processing) and makes it simple (click button, get answer).
