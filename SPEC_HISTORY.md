# Spec History - Changes Since Proposal

**Course:** MCEN 1030  
**Date:** November 23, 2026  
**Team:**
- Oskar Sobczak (GUI & Recommendations)
- Brody Kruger (CSV Parser & Data Extraction)
- Eli Levin (Oscillation Detection & FFT Analysis)

---

## Original Proposal (November 2026)


**Goal:** Automated PID tuning tool for FPV drones

**Features planned:**
- Parse Betaflight Blackbox CSV logs
- Detect oscillations using FFT
- Recommend PID adjustments
- Command-line interface

**Assumptions:**
- Blackbox logs contain required telemetry data
- FFT can identify oscillation frequencies
- 8kHz PID loop is standard
- Conservative 10-15% adjustments are safe

---

## Changes Made

### Addition 1: GUI Interface (November 2026)
**Reason:** User feedback - "what is the possibility of making this a tool/program where a window will open?"

**Impact:** 
- Added tkinter GUI with file browser
- Visual results display instead of terminal output
- More accessible to non-technical pilots

**Tradeoff:** Increased code complexity (270 lines for GUI), but significantly better user experience.

---

### Addition 2: Exact PID Values (November 2026)
**Reason:** User request - "rather than increase by 15 percent, is there a chance to tell it exactly what to do, like the exact value?"

**Impact:**
- Changed from percentage recommendations to exact values
- Added Betaflight CLI commands (e.g., `set roll_i = 765`)
- Eliminated manual calculation errors

**Tradeoff:** None - this is strictly better for usability.

---

### Addition 3: Master Multiplier Detection (November 2026)
**Reason:** User question - "does the program ever take into account of lowering the master multiplier?"

**Impact:**
- Detects when all PIDs need reduction >10%
- Suggests simplified master multiplier adjustment
- Provides alternative to changing individual gains

**Tradeoff:** Additional logic complexity, but offers simpler tuning path.

---

### Bug Fix 1: DataFrame Ambiguity Error (December 2026)
**Reason:** GUI crashed with "truth value of DataFrame is ambiguous" error

**Root cause:** Using `not self.data` tries to evaluate DataFrame as boolean

**Solution:**
```python
# BEFORE (broken)
if not self.data:
    
# AFTER (fixed)
if self.data is None:
```

**Impact:** Critical bug - blocked all GUI functionality

---

### Bug Fix 2: High-DPI Display Scaling (November 2026)
**Reason:** User report - "everything on this looks fuzzy"

**Solution:** Added Windows DPI awareness before tkinter import
```python
from ctypes import windll, c_int
windll.shcore.SetProcessDpiAwareness(c_int(2))
```

**Impact:** Crisp text on high-DPI displays

---

### Organizational Changes (December 2026)
**Reason:** Preparation for GitHub upload and class submission

**Changes:**
- Cleaned root directory to 6 essential files
- Organized reference materials into folders
- Removed duplicate files
- Updated .gitignore to exclude internal docs

**Impact:** Professional project structure, clear separation of code vs documentation

---

## Assumptions Status

| Original Assumption | Status | Notes |
|---------------------|--------|-------|
| Blackbox logs have required data | ✓ Valid | All test logs contained gyro + setpoint columns |
| FFT can identify oscillation frequencies | ✓ Valid | Successfully detects 3-10 Hz I-term oscillations |
| 8kHz PID loop is standard | ✓ Valid | Works across 4-8kHz range, auto-detects sample rate |
| Conservative adjustments are safe | ✓ Valid | 10-15% reductions confirmed as good starting point |
| Command-line interface is sufficient | ✗ Invalid | GUI interface strongly preferred by users |
| Percentage recommendations are clear | ✗ Invalid | Exact values with CLI commands are more practical |

---

## Stretch Goals

### Achieved ✅
- GUI interface instead of CLI only
- Exact PID values with Betaflight CLI commands
- Master multiplier detection
- High-DPI display support
- Professional project structure

### Not Implemented ❌
- Real-time streaming analysis (out of scope)
- Filter optimization (focused on PID gains only)
- Batch processing multiple logs (future work)
- Before/after flight comparison (future work)
- Graph visualization (future work)

---

## Timeline

**November 2026:**
- Initial implementation (parser, analysis algorithms)
- Added GUI based on user feedback
- Added exact values and master multiplier
- Fixed high-DPI scaling issue

**December 2026:**
- Fixed critical DataFrame ambiguity bug
- Cleaned up project structure
- Prepared for GitHub upload
- Wrote final report and documentation

---

## Lessons Learned

1. **User feedback matters:** GUI and exact values came from user requests and significantly improved usability

2. **Test in production environment:** DataFrame bug only appeared in GUI context, not in isolated unit tests

3. **Pandas requires careful handling:** DataFrame boolean evaluation is ambiguous - always use explicit `is None` checks

4. **Professional structure matters:** Clean organization makes project easier to understand and maintain

5. **Conservative is good:** 10-15% PID adjustments strike right balance between effectiveness and safety

---

## Spec Changes Summary

**Major additions:**
- GUI interface (270 lines)
- Exact PID value recommendations
- Master multiplier detection logic

**Bug fixes:**
- DataFrame boolean evaluation (2 locations)
- High-DPI display scaling

**Organizational:**
- Project structure cleanup
- Documentation consolidation
- GitHub preparation

**Scope reductions:**
- Removed real-time streaming (out of scope for class timeline)
- Deferred filter optimization (focused on PID gains)
- Deferred batch processing (single-file analysis sufficient)

---

**Current Status:** Complete and functional  
**Code Stats:** ~820 lines (excluding documentation)  
**Tests:** 4/4 passing  
**Ready for:** Class submission and GitHub open source release
