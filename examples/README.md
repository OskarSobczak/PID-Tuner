# Examples

Sample Blackbox log and analysis output for testing and demonstration.

---

## Files

### sample_log.csv
**Real Betaflight Blackbox log** (39.7 seconds of flight)

**Specifications:**
- **Firmware:** Betaflight 2025.12
- **Loop Rate:** 8000 Hz (125 μs)
- **Duration:** 39.72 seconds
- **Samples:** 78,356 data points
- **Log Rate:** ~2000 Hz

**Current PIDs:**
- Roll: P=26, I=9, D=16, FF=16
- Pitch: P=28, I=10, D=16, FF=16
- Yaw: P=26, I=9, D=0, FF=0

**Flight Profile:**
- Mostly gentle/moderate flying
- 71% hover/low activity
- 28% moderate maneuvers
- 0.2% aggressive maneuvers

**Known Issues:**
- Medium oscillation on roll and pitch axes
- Low-frequency (3.2-3.3 Hz) I-term wobble

This log is perfect for testing the analyzer's oscillation detection!

---

### sample_output.txt
**Analysis output** from running the tool on sample_log.csv

Shows complete analysis including:
- Configuration parsing
- Flight characteristics
- Tracking performance metrics
- Oscillation detection with FFT
- PID recommendations

Compare this to your own log analysis to understand the output format.

---

## Usage

### Analyze the Sample Log

```bash
# From project root
python scripts/analyze_log.py examples/sample_log.csv

# Expected output matches examples/sample_output.txt
```

### Test Your Installation

This is a good way to verify everything is working:

```bash
cd fpv-pid-tuner
pip install -r requirements.txt
python scripts/analyze_log.py examples/sample_log.csv
```

If you see a detailed analysis report, installation was successful!

---

## Understanding the Sample

### What This Log Demonstrates

✅ **Oscillation Detection**
- The tool correctly identifies medium-severity oscillations
- Frequency analysis shows 3.3 Hz peaks (I-term issue)
- Confidence scoring works appropriately (0.60 = fairly confident)

✅ **Tracking Analysis**
- RMS error calculation: 31.18 (roll), 32.45 (pitch)
- Quality assessment: "Acceptable" rating
- Separate metrics for active vs hover flight

✅ **Motor Analysis**
- No saturation detected (0% of flight)
- Good headroom for PID increases

✅ **Recommendations**
- Suggests reducing I gain by 10-15%
- Provides clear rationale
- Conservative, safe adjustments

### Expected Tool Output

The tool should detect:
1. Medium oscillation on roll axis
2. Medium oscillation on pitch axis
3. Dominant frequencies around 3-3.3 Hz
4. Recommend reducing I gain

If your analysis doesn't match this, something may be wrong with the installation.

---

## Adding Your Own Examples

Want to contribute example logs?

1. Export CSV from Blackbox Explorer
2. Ensure no personal info in craft name, etc.
3. Document the drone specs and known issues
4. Run the analyzer and save output
5. Submit a pull request

Good examples to add:
- Well-tuned quad (baseline)
- Severe P oscillation
- Propwash issues
- Motor saturation
- Different drone types (racing, freestyle, cinematic)

---

## Creating Your Own Test Cases

### Recording Good Test Logs

For diverse analysis results:

**Gentle Flight:**
- Mostly hover and slow movements
- Tests I-term and steady-state tracking
- Should show minimal oscillation

**Moderate Flight:**
- Mix of hover, cruising, gentle rolls
- General-purpose tuning assessment
- Most common type of flight

**Aggressive Flight:**
- Hard flips, rolls, dives
- Tests P/D gains and propwash
- Reveals motor saturation issues

**Oscillation Test:**
- Hover after aggressive moves
- Look for bounce-back
- Tests I-term relax and recovery

### Exporting from Blackbox Explorer

1. Open .BBL log in Blackbox Explorer
2. Select the flight section you want
3. File → Export → CSV
4. Save with descriptive name
5. Run through this tool

---

## Comparing Before/After Tuning

### Workflow

1. **Before:** Record flight with current tune → `before.csv`
2. **Analyze:** `python scripts/analyze_log.py before.csv > before_analysis.txt`
3. **Tune:** Apply recommended PID changes in Betaflight
4. **After:** Record flight with new tune → `after.csv`
5. **Analyze:** `python scripts/analyze_log.py after.csv > after_analysis.txt`
6. **Compare:** Look at RMS error and oscillation severity changes

### What to Look For

**Successful tune:**
- Lower RMS error
- Reduced oscillation severity
- Lower or equal confidence (less certain oscillation exists)
- Dominant frequencies shift or disappear

**Unsuccessful tune:**
- Higher RMS error
- Same or worse oscillation
- Different oscillation frequencies (changed problem type)

---

## Batch Processing Multiple Logs

### PowerShell (Windows)
```powershell
Get-ChildItem -Filter "*.csv" | ForEach-Object {
    python scripts/analyze_log.py $_.FullName > "$($_.BaseName)_analysis.txt"
}
```

### Bash (Linux/Mac)
```bash
for file in *.csv; do
    python scripts/analyze_log.py "$file" > "${file%.csv}_analysis.txt"
done
```

This creates analysis reports for all CSV files in the current directory.

---

## Sample Log Stats

### Data Columns (70 total)
- Time and loop iteration
- Setpoints (roll, pitch, yaw)
- Gyro (filtered and unfiltered)
- PID outputs (P, I, D, F, sum)
- Motor outputs (1-4) and RPM
- RC commands
- Battery voltage and current
- Debug values

### File Size
- CSV: ~22 MB
- Compressed: ~2 MB (if you gzip it)

### Processing Time
- Parsing: <1 second
- Analysis: ~2 seconds
- Total: <3 seconds

---

## Troubleshooting

### "File not found"
Make sure you're in the project root directory:
```bash
cd fpv-pid-tuner
python scripts/analyze_log.py examples/sample_log.csv
```

### "Error parsing log"
The sample log is known-good, so this indicates an installation problem:
```bash
pip install -r requirements.txt --force-reinstall
```

### Different results than expected
Check Python version:
```bash
python --version  # Should be 3.10 or higher
```

---

## License

The sample log is provided under the same MIT license as the project.

Feel free to use it for testing, development, and learning!
