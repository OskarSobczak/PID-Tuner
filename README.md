# FPV PID Tuner

![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)
![Status](https://img.shields.io/badge/status-stable-brightgreen.svg)

**Automated PID tuning analyzer for FPV drones using Betaflight Blackbox logs.**

Stop guessing with PID tuning. This tool analyzes your Betaflight Blackbox flight logs using control systems theory and signal processing to detect oscillations, measure tracking performance, and recommend specific PID adjustments.

---

## 🎯 Features

- ✅ **GUI Interface** - Easy file selection and visual results display
- ✅ **Exact PID Values** - Specific numbers to input, not percentages
- ✅ **Master Multiplier Detection** - Suggests simplified tuning when appropriate
- ✅ **Oscillation Detection** - Time and frequency-domain analysis to detect wobbles
- ✅ **Tracking Analysis** - RMS error and setpoint following metrics  
- ✅ **Frequency Analysis** - FFT-based detection of I-term, P-term, and resonance issues
- ✅ **Betaflight CLI Commands** - Copy-paste ready commands for your PIDs

---

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/fpv-pid-tuner.git
cd fpv-pid-tuner

# Install dependencies
pip install -r requirements.txt
```

### Usage

**GUI Mode (Recommended):**

```bash
# Launch the GUI
python pid_tuner_gui.py

# Then:
# 1. Click Browse to select your Blackbox CSV file
# 2. Click Analyze to run the analysis
# 3. View exact PID recommendations with CLI commands
```

**Command Line Mode:**

```bash
# Analyze your flight log
python scripts/analyze_log.py your_flight.csv

# Try the included example
python scripts/analyze_log.py examples/0.6.bbl.csv
```

That's it! You'll get a detailed analysis with exact PID values to input.

---

## 📊 Example Output

**GUI Mode:**

```
RECOMMENDED PID CHANGES (EXACT VALUES):
======================================================================

1. ROLL - I gain
   Current:     90.0
   Recommended: 76.5
   Change: -13.5

   Betaflight CLI:
   set roll_i = 765

2. PITCH - I gain
   Current:     95.0
   Recommended: 80.8
   Change: -14.3

   Betaflight CLI:
   set pitch_i = 808
```

**Master Multiplier Example:**

```
NOTE: All PIDs need reduction!
Consider reducing MASTER MULTIPLIER instead:

  Reduce by: 15%
  If currently 100, set to 85

  Betaflight CLI: set simplified_master_multiplier = 85
```

**Command Line Mode:**

```
======================================================================
CONFIGURATION
======================================================================
Firmware: Betaflight 2025.12
PID Loop: 8000 Hz
Current PID Values:
  Roll:  P=26.0 I=9.0 D=16.0 FF=16.0
  Pitch: P=28.0 I=10.0 D=16.0 FF=16.0

======================================================================
OSCILLATION DETECTION
======================================================================
ROLL Axis:
  Oscillation Detected: True
  Severity: Medium
  Confidence: 0.60
  
  Dominant Frequencies:
    3.3 Hz - I-term oscillation (too much I gain)
```

See README_USAGE.md for complete user guide.

---

## 🎓 How It Works

### Analysis Pipeline

1. **Parse Blackbox CSV** - Extracts configuration, PID values, and telemetry
2. **Tracking Analysis** - Compares commanded rates vs actual gyro measurements
3. **Oscillation Detection** - Uses time-domain variance and frequency-domain FFT
4. **Classification** - Identifies oscillation type by frequency:
   - 0-20 Hz: I-term oscillation
   - 20-100 Hz: P-term oscillation  
   - 100-300 Hz: Structural resonance
   - 300+ Hz: High-frequency noise
5. **Recommendations** - Conservative PID adjustments with confidence scores

### Technical Approach

- **RMS Error Calculation** - Quantifies tracking performance
- **FFT Analysis** - Identifies oscillation frequencies in gyro signals
- **Correlation Analysis** - Distinguishes oscillation from aggressive flying
- **Confidence Scoring** - Honest assessment of detection reliability

---

## 📖 Documentation

- **[User Guide](docs/USER_GUIDE.md)** - Complete usage instructions and troubleshooting
- **[Technical Specification](docs/TECHNICAL_SPECIFICATION.md)** - Algorithm details and theory
- **[Project Roadmap](docs/PROJECT_ROADMAP.md)** - Future development plans
- **[Developer Guide](docs/GETTING_STARTED.md)** - Setup for contributors

---

## 🛠️ Requirements

- **Python 3.10 or higher**
- pandas >= 3.0
- numpy >= 2.0
- scipy >= 1.18
- matplotlib >= 3.7

All dependencies are listed in [requirements.txt](requirements.txt).

---

## 📂 Project Structure

```
fpv-pid-tuner/
├── pid_tuner/          # Main package
│   ├── core/           # CSV parser
│   └── analysis/       # Analysis algorithms
├── tests/              # Unit tests
├── scripts/            # CLI tool
├── examples/           # Sample logs
├── docs/               # Documentation
├── pid_tuner_gui.py    # GUI application (main)
└── requirements.txt    # Dependencies
```

---

## 🔬 What Makes This Different

### Exact Values, Not Percentages
- Shows actual PID numbers to input (e.g., "set roll_i = 765")
- Not vague percentage recommendations
- Copy-paste ready Betaflight CLI commands
- Master multiplier detection for simplified tuning

### User-Friendly GUI
- File browser for easy log selection
- Visual results display
- High-DPI display support
- Works on Windows/Mac/Linux

### Multiple Detection Methods
- Time-domain variance analysis
- Frequency-domain FFT analysis
- Cross-validates across methods
- Reduces false positives

### Data-Driven Decisions
- Based on control systems theory
- Uses actual flight data, not guesses
- Quantifies performance with metrics
- Explains trade-offs

---

## 💡 Tips for Best Results

### Recording Test Flights
1. Start with hover (tests I-term)
2. Do smooth maneuvers (general tuning)
3. Include aggressive moves (tests P/D gains)
4. Fly different patterns (circles, figure-8s)
5. Record 30-60 seconds

### Making Changes
1. Change one parameter at a time
2. Start with 10% adjustments
3. Test fly after each change
4. Keep notes on what you changed
5. Save before/after logs for comparison

---

## 🤝 Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests if applicable
5. Commit (`git commit -m 'Add amazing feature'`)
6. Push to branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

See [GETTING_STARTED.md](docs/GETTING_STARTED.md) for development setup.

---

## 🗺️ Roadmap

### ✅ Phase 1 Complete (v1.0.0)
- Blackbox CSV parser
- Tracking analysis
- Oscillation detection with FFT
- GUI with file browser
- Exact PID value recommendations
- Master multiplier detection
- Betaflight CLI commands
- High-DPI display support
- Unit tests and documentation

### 🔄 Phase 2 (Future Ideas)
- Graph visualization of oscillations
- Batch processing multiple logs
- Export recommendations to file
- Compare before/after flights
- Filter optimization suggestions
- P/I/D contribution breakdown

### 🔮 Phase 3 (Long-term)
- Support for INAV and ArduPilot
- Machine learning for tune style classification
- Cloud-based log analysis
- Mobile app version

See [PROJECT_ROADMAP.md](docs/PROJECT_ROADMAP.md) for detailed timeline.

---

## ⚠️ Limitations

This tool **cannot**:
- Fix mechanical issues (bent props, loose screws, bad bearings)
- Account for personal preference (some pilots like softer/harder tunes)
- Optimize filters (focuses on PID gains only)
- Determine absolute optimal values (provides relative adjustments)
- Replace test flights (always validate recommendations in the air!)

---

## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built for the FPV community
- Uses control systems theory from aerospace engineering
- Signal processing techniques from DSP literature
- Inspired by countless hours of manual PID tuning

---

## 📞 Support

- **Documentation:** Check [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
- **Issues:** Open an issue on GitHub
- **Questions:** Start a discussion

---

## 🎓 Learn More

### Related Projects
- [Betaflight](https://github.com/betaflight/betaflight) - Flight controller firmware
- [Blackbox Explorer](https://github.com/betaflight/blackbox-log-viewer) - Log viewer

### Resources
- [Betaflight PID Tuning Guide](https://betaflight.com/docs/wiki/tuning)
- [Control Systems Theory](https://en.wikipedia.org/wiki/PID_controller)
- [Signal Processing with Python](https://docs.scipy.org/doc/scipy/tutorial/signal.html)

---

## 📈 Status

**Current Version:** 1.0.0  
**Status:** Stable - Ready for Use  
**Last Updated:** January 2025

**Tested with:**
- Betaflight 4.3, 4.4, 4.5
- Python 3.10, 3.11, 3.12, 3.14
- Windows 10/11, macOS, Linux

**Class Project - Automated PID Tuning System**

---

<p align="center">
  <b>Happy Tuning! 🚁</b>
</p>

<p align="center">
  If this tool helped you, please ⭐ star the repo!
</p>
