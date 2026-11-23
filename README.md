# FPV PID Tuner
Author: ________

**Automated PID tuning analyzer for FPV drones using Betaflight Blackbox logs.**

Analyzes flight logs using FFT-based oscillation detection and provides exact PID value recommendations with Betaflight CLI commands.

---

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/brkr9244-oss/PID_Tuning.git
cd PID_Tuning

# Install dependencies
pip install -r requirements.txt
```

### Run the GUI

```bash
python pid_tuner_gui.py
```

Then:
1. Click **Browse** to select your Blackbox CSV file
2. Click **Analyze** to run the analysis
3. View exact PID recommendations with CLI commands

---

## Features

- **GUI Interface** - Easy file selection and visual results
- **Exact PID Values** - Specific numbers to input, not percentages
- **Master Multiplier Detection** - Suggests simplified tuning when appropriate
- **FFT Oscillation Detection** - Identifies I-term, P-term, and resonance issues
- **Betaflight CLI Commands** - Copy-paste ready commands

---

## Example Output

```
RECOMMENDED PID CHANGES (EXACT VALUES):
======================================================================

1. ROLL - I gain
   Current:     90.0
   Recommended: 76.5
   Change: -13.5

   Betaflight CLI:
   set roll_i = 765
```

---

## Project Structure

```
PID_Tuning/
├── pid_tuner_gui.py       # Main GUI application
├── pid_tuner/             # Core analysis package
│   ├── core/              # CSV parsing
│   └── analysis/          # Tracking & oscillation detection
├── tests/                 # Unit tests (4/4 passing)
├── data/                  # Sample flight logs
└── docs/                  # Technical documentation
```

---

## Technical Approach

- **Time-domain variance analysis** - Detects sustained oscillations
- **Frequency-domain FFT analysis** - Identifies oscillation frequencies
- **Correlation-based confidence** - Distinguishes oscillation from aggressive flying
- **Classification by frequency**:
  - 0-20 Hz: I-term oscillation
  - 20-100 Hz: P-term oscillation
  - 100-300 Hz: Structural resonance

---

## Documentation

- [START_HERE.md](START_HERE.md) - Quick start guide
- [docs/TECHNICAL_SPECIFICATION.md](docs/TECHNICAL_SPECIFICATION.md) - Algorithm details
- [docs/FEASIBILITY_ANALYSIS.md](docs/FEASIBILITY_ANALYSIS.md) - Project feasibility study

---

## Requirements

- Python 3.10+
- pandas >= 2.0.0
- numpy >= 1.24.0
- scipy >= 1.10.0

See [requirements.txt](requirements.txt) for complete list.

---

## Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Expected: 4 passed
```

---

## License

MIT License - See [LICENSE](LICENSE) file for details.

---

## Class Project

This tool was developed as an automated PID tuning system for FPV drones, analyzing flight logs to provide data-driven tuning recommendations.

**Course:** MCEN 1030  
**Date:** November 23, 2026  
**Team:**
- Oskar Sobczak (GUI & Recommendations)
- Brody Kruger (CSV Parser & Data Extraction)
- Eli Levin (Oscillation Detection & FFT Analysis)

**Key Features:**
1. GUI interface for easy use
2. Exact PID values instead of percentages
3. Master multiplier detection for simplified tuning

**Repository:** https://github.com/brkr9244-oss/PID_Tuning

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
