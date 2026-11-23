# PID Tuner - User Guide

## Quick Start

### Installation

1. Make sure Python 3.10+ is installed
2. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running Analysis

```bash
python analyze_log.py your_flight_log.csv
```

That's it! The tool will analyze your Blackbox log and provide recommendations.

---

## Understanding the Output

### 1. Configuration Section

Shows your current PID values, loop rate, and flight duration.

```
CONFIGURATION
======================================================================
Firmware: 2025.12
PID Loop: 8000 Hz (125 us)

Current PID Values:
  Roll:  P=26.0 I=9.0 D=16.0 FF=16.0
  Pitch: P=28.0 I=10.0 D=16.0 FF=16.0
  Yaw:   P=26.0 I=9.0 D=0.0 FF=0.0
```

**What to look for:**
- Make note of your current PIDs before making changes
- Higher loop rates (8kHz) allow more aggressive tuning

---

### 2. Flight Characteristics

Analyzes what type of flying you did.

```
Flight Profile:
  Hover/Low Activity:   71.3%
  Moderate Flying:      28.5%
  Aggressive Maneuvers:   0.2%

Motor Status:
  Saturation:   0.0% of flight
  Assessment: Good headroom - can increase PIDs if needed
```

**What this means:**
- **Hover** - Minimal stick input, testing I-term and steady-state behavior
- **Moderate** - Normal flying, good for general tuning assessment
- **Aggressive** - Hard maneuvers, tests P/D gains and motor limits

**Motor Saturation:**
- <1%: Good - You have headroom to increase PIDs
- 1-5%: Okay - Near the limit, be careful increasing PIDs
- >5%: Limited - Hardware maxed out, reduce PIDs or can't go higher

**Tip:** For best analysis, include some aggressive maneuvers in your test flight!

---

### 3. Tracking Performance

Measures how well your drone follows stick commands.

```
ROLL Axis: Acceptable
  RMS Error: 31.18
  RMS Error (active): 38.27
  Mean Absolute Error: 19.46
  Peak Error: 199.0
  Steady-State Error: 0.53
```

**Quality Ratings:**
- **Good**: Tracking well, minimal improvements possible
- **Acceptable**: Decent performance, can be improved
- **Poor**: Significant tracking errors, needs tuning
- **Critical**: Very poor tracking, urgent tuning needed

**RMS Error** (Root Mean Square):
- Lower is better
- Roll/Pitch: <25 is good, 25-40 acceptable, >40 poor
- Yaw: <5 is good, 5-10 acceptable, >10 poor

**Steady-State Error:**
- Should be close to zero
- Non-zero value means I-term may be too low

---

### 4. Oscillation Detection

Looks for sustained wobbles/vibrations.

```
ROLL Axis:
  Oscillation Detected: True
  Severity: Medium
  Confidence: 0.60
  Mean Variance: 24.70
  High Variance Periods: 36.1% of flight

  Dominant Frequencies:
    3.3 Hz - I-term oscillation (too much I gain)
    10.4 Hz - I-term oscillation (too much I gain)
```

**Severity Levels:**
- **None**: No oscillation detected
- **Low**: Minor wobble, might be acceptable
- **Medium**: Noticeable wobble, should address
- **High**: Significant oscillation, needs fixing
- **Critical**: Severe oscillation, dangerous

**Frequency Classification:**
- **0-20 Hz**: I-term oscillation (slow wobble)
- **20-100 Hz**: P-term oscillation (fast wobble)
- **100-300 Hz**: Structural resonance (frame flex)
- **300+ Hz**: High-frequency noise (D-term or mechanical)

**Confidence:**
- 0.8-1.0: Very confident in detection
- 0.6-0.8: Fairly confident
- 0.4-0.6: Uncertain
- <0.4: Low confidence, might be false positive

---

### 5. Summary & Recommendations

Actionable suggestions based on the analysis.

```
Issues Detected:
  1. ROLL: Medium oscillation detected
  2. PITCH: Medium oscillation detected

Recommended Actions:
  1. ROLL: Reduce I gain by 10-15% (low-frequency oscillation)
  2. PITCH: Reduce I gain by 10-15% (low-frequency oscillation)
```

**How to apply:**

If it says "Reduce I gain by 10-15%":
- Current I gain: 9.0
- Calculate 10%: 9.0 × 0.10 = 0.9
- New I gain: 9.0 - 0.9 = 8.1

In Betaflight CLI:
```
set roll_i = 81
save
```
(Note: Betaflight uses integers, so 8.1 becomes 81)

---

## Common Scenarios & Solutions

### Scenario 1: Wobbles After Aggressive Maneuvers (Propwash)

**Symptoms:**
- Oscillation after flips/rolls/dives
- Looks bouncy when descending

**What to try:**
1. Reduce I gain by 10-15%
2. Enable I-term relax (usually already on)
3. Slightly increase D gain (5-10%)

### Scenario 2: Feels "Mushy" or Slow to Respond

**Symptoms:**
- Poor tracking (high RMS error)
- Drone feels sluggish
- Slow rise time

**What to try:**
1. Increase P gain by 10-15%
2. Increase D gain by 10-15%
3. Check if motors are saturating first!

### Scenario 3: High-Frequency Oscillations/Vibrations

**Symptoms:**
- Peaks at 100+ Hz in frequency analysis
- Hot motors
- Quad feels "nervous"

**What to try:**
1. Reduce D gain by 10-20%
2. Lower D-term filter frequencies
3. Check for mechanical issues (props, motor screws)

### Scenario 4: Bounce-Back After Flips

**Symptoms:**
- Overshoot after fast moves
- Bounces past center

**What to try:**
1. Increase D gain by 15-20%
2. Reduce P gain slightly (5%)

---

## Tips for Best Results

### Recording Good Test Flights

1. **Start with hover** - Tests I-term and steady-state
2. **Do smooth maneuvers** - Gentle rolls, pitches, yaws
3. **Include aggressive moves** - Fast flips, rolls, dives
4. **Fly different patterns** - Circles, figure-8s, propwash tests
5. **Record 30-60 seconds** - More data = better analysis

### Making Changes Safely

1. **Change one thing at a time** - If you change P, I, and D together, you won't know what helped
2. **Make small adjustments** - Start with 10%, not 50%
3. **Test fly after each change** - Verify improvement before making more changes
4. **Keep notes** - Document what you changed and how it felt
5. **Save before/after logs** - Compare analysis results

### When Results Are Unclear

**If confidence is low (<0.6):**
- Record a longer flight
- Include more diverse maneuvers
- Check for mechanical issues first

**If recommendations conflict:**
- Address oscillations first (reduce gains)
- Then improve tracking (increase gains)
- Do multiple iterations

---

## Betaflight CLI Commands Reference

### Reading Current PIDs
```
get roll_p
get roll_i
get roll_d
```

### Setting New PIDs
```
set roll_p = 260      # P = 26.0 (multiply by 10)
set roll_i = 90       # I = 9.0
set roll_d = 160      # D = 16.0
save                  # Don't forget to save!
```

### Common Settings
```
# View all PID values
dump rates

# Reset to defaults (careful!)
defaults

# Save after changes
save
```

---

## Troubleshooting

### "Error parsing log"

**Cause:** File format not recognized or corrupted

**Solution:**
- Make sure you exported CSV from Blackbox Explorer
- Try re-exporting the log
- Check that file isn't truncated/incomplete

### Tool says "No major issues" but quad flies badly

**Possible reasons:**
1. Test flight wasn't aggressive enough
2. Mechanical issues (props, motors, frame)
3. ESC/motor configuration problems
4. Filters set incorrectly

**What to do:**
- Record more aggressive flight
- Physically inspect quad
- Check motor/ESC temps
- Review filter settings

### Confidence scores are all low

**Causes:**
- Short flight duration
- Too much hover, not enough maneuvers
- Very noisy data

**Solutions:**
- Record longer flight (45-60 seconds)
- Include aggressive maneuvers
- Check prop condition

### Recommendations seem too conservative

This is intentional! The tool suggests safe, incremental changes. You may need 2-3 iterations to reach optimal tune. It's better to make multiple small changes than one large change that makes things worse.

---

## Advanced Usage

### Analyzing Multiple Logs

Create a batch script:

```bash
for file in *.csv; do
    python analyze_log.py "$file" > "${file%.csv}_analysis.txt"
done
```

### Comparing Before/After

1. Record flight with current tune → Save as "before.csv"
2. Make PID changes
3. Record flight with new tune → Save as "after.csv"
4. Analyze both:
```bash
python analyze_log.py before.csv > before_analysis.txt
python analyze_log.py after.csv > after_analysis.txt
```
5. Compare RMS errors and oscillation severity

---

## Limitations

### What This Tool CAN'T Do

- **Can't fix mechanical issues** - Bent props, loose screws, bad bearings
- **Can't account for personal preference** - Some pilots like softer/harder tune
- **Can't optimize filters** - Focus is on PID gains
- **Can't determine absolute optimal values** - Only relative adjustments
- **Can't replace test flights** - Always verify in air!

### When to Ignore Recommendations

- If your quad already flies great for your style
- If motors are saturating (hardware limit reached)
- If you have specific racing/freestyle preferences
- If mechanical issues are present

---

## Getting Help

### Check These First

1. Is your log file valid? (Open in Blackbox Explorer)
2. Did you include different flight maneuvers?
3. Are there mechanical issues with the quad?
4. Did you save after making PID changes?

### Common Questions

**Q: Why does it recommend reducing I gain when I have tracking errors?**

A: Oscillation is more critical than perfect tracking. Fix oscillations first, then address tracking with P/D gains.

**Q: Can I change all three axes at once?**

A: You can, but it's better to change them separately so you know what worked.

**Q: How many iterations will I need?**

A: Typically 2-4 rounds of analysis → change → test → repeat for a good tune.

---

## Next Steps

Once you've got a solid tune:
1. Fine-tune rates (stick feel)
2. Optimize filters
3. Adjust TPA (throttle PID attenuation)
4. Test in different conditions (wind, etc.)

Remember: **PID tuning is iterative**. This tool accelerates the process, but perfect tuning still requires flight testing and iteration.

Happy flying! 🚁
