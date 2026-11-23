"""
FPV PID Tuner - GUI Application

Analyzes Betaflight Blackbox CSV logs and provides PID tuning recommendations.

Features:
- Oscillation detection using time-domain and frequency-domain analysis
- Tracking performance metrics
- Exact PID value recommendations (not percentages)
- Master multiplier suggestions when appropriate
- High-DPI display support

Course: MCEN 1030
Date: November 23, 2026
Authors:
  - Oskar Sobczak (GUI & Recommendations)
  - Brody Kruger (CSV Parser & Data Extraction)
  - Eli Levin (Oscillation Detection & FFT Analysis)
"""

import sys
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext
from pathlib import Path
import io
import numpy as np
import traceback

# Fix DPI BEFORE any tkinter imports
try:
    from ctypes import windll, c_int
    windll.shcore.SetProcessDpiAwareness(c_int(2))
except:
    try:
        windll.user32.SetProcessDPIAware()
    except:
        pass

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

from pid_tuner.core.parser import parse_blackbox_csv, get_axis_data
from pid_tuner.analysis.tracking import calculate_tracking_metrics, assess_tracking_quality
from pid_tuner.analysis.oscillation import analyze_oscillation_complete, classify_oscillation_frequency


class PIDTunerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("FPV PID Tuner - Analysis Tool")
        self.root.geometry("900x700")
        
        self.file_path = None
        self.config = None
        self.data = None
        
        self.create_widgets()
        
    def create_widgets(self):
        # Top frame
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X)
        
        ttk.Label(top_frame, text="Select Blackbox CSV File:", font=('Arial', 10, 'bold')).pack(side=tk.LEFT)
        self.file_label = ttk.Label(top_frame, text="No file selected", foreground="gray")
        self.file_label.pack(side=tk.LEFT, padx=10)
        ttk.Button(top_frame, text="Browse...", command=self.browse_file).pack(side=tk.LEFT)
        ttk.Button(top_frame, text="Analyze", command=self.analyze).pack(side=tk.RIGHT, padx=5)
        
        ttk.Separator(self.root, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)
        
        # Current PIDs
        mid_frame = ttk.LabelFrame(self.root, text="Current PID Configuration", padding="10")
        mid_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.current_pids_text = tk.Text(mid_frame, height=4, font=('Consolas', 10))
        self.current_pids_text.pack(fill=tk.X)
        self.current_pids_text.insert(1.0, "Load a file to see current PIDs...")
        self.current_pids_text.config(state=tk.DISABLED)
        
        # Results
        results_frame = ttk.LabelFrame(self.root, text="Analysis Results", padding="10")
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.results_text = scrolledtext.ScrolledText(results_frame, font=('Consolas', 10), wrap=tk.WORD)
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Recommendations
        rec_frame = ttk.LabelFrame(self.root, text="PID Recommendations (EXACT VALUES)", padding="10")
        rec_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.recommendations_text = tk.Text(rec_frame, height=8, font=('Consolas', 10, 'bold'), foreground='darkgreen')
        self.recommendations_text.pack(fill=tk.X)
        self.recommendations_text.insert(1.0, "Run analysis to see recommendations...")
        self.recommendations_text.config(state=tk.DISABLED)
        
        # Status
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select Blackbox CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        
        if filename:
            self.file_path = filename
            self.file_label.config(text=Path(filename).name, foreground="black")
            self.status_var.set(f"Selected: {Path(filename).name}")
            
            try:
                self.config, self.data = parse_blackbox_csv(filename)
                self.show_current_pids()
            except Exception as e:
                self.status_var.set(f"Error loading file: {e}")
    
    def show_current_pids(self):
        if self.config:
            self.current_pids_text.config(state=tk.NORMAL)
            self.current_pids_text.delete(1.0, tk.END)
            
            text = f"Firmware: {self.config.firmware_version}  |  Loop: {self.config.loop_freq_hz:.0f} Hz\n\n"
            text += f"Roll:   P={self.config.roll_pid.P:5.1f}  I={self.config.roll_pid.I:5.1f}  D={self.config.roll_pid.D:5.1f}  FF={self.config.roll_pid.FF:5.1f}\n"
            text += f"Pitch:  P={self.config.pitch_pid.P:5.1f}  I={self.config.pitch_pid.I:5.1f}  D={self.config.pitch_pid.D:5.1f}  FF={self.config.pitch_pid.FF:5.1f}\n"
            text += f"Yaw:    P={self.config.yaw_pid.P:5.1f}  I={self.config.yaw_pid.I:5.1f}  D={self.config.yaw_pid.D:5.1f}  FF={self.config.yaw_pid.FF:5.1f}\n"
            
            self.current_pids_text.insert(1.0, text)
            self.current_pids_text.config(state=tk.DISABLED)
    
    def analyze(self):
        if not self.file_path:
            self.status_var.set("Please select a file first")
            return
        
        self.status_var.set("Analyzing... Please wait...")
        self.root.update()
        
        try:
            # Check if data needs to be loaded (avoid DataFrame boolean context)
            if self.config is None or self.data is None:
                self.config, self.data = parse_blackbox_csv(self.file_path)
            
            sample_rate = self.config.loop_freq_hz / 4
            
            self.results_text.delete(1.0, tk.END)
            self.recommendations_text.config(state=tk.NORMAL)
            self.recommendations_text.delete(1.0, tk.END)
            
            output = io.StringIO()
            recommendations = []
            
            # Flight info
            duration = (self.data['time'].iloc[-1] - self.data['time'].iloc[0]) / 1_000_000
            output.write(f"FLIGHT ANALYSIS\n{'='*70}\n")
            output.write(f"Duration: {duration:.2f} seconds\n")
            output.write(f"Samples: {len(self.data):,}\n\n")
            
            # Tracking analysis
            output.write(f"TRACKING PERFORMANCE\n{'-'*70}\n")
            
            for axis in ['roll', 'pitch', 'yaw']:
                try:
                    axis_data = get_axis_data(self.data, axis)
                    
                    # Check for None values individually
                    if axis_data.get('setpoint') is None or axis_data.get('gyro') is None:
                        output.write(f"\n{axis.upper()}: Data not available\n")
                        continue
                    
                    # Ensure numpy arrays
                    setpoint = np.asarray(axis_data['setpoint'])
                    gyro = np.asarray(axis_data['gyro'])
                    
                    metrics = calculate_tracking_metrics(setpoint, gyro, axis)
                    quality = assess_tracking_quality(metrics)
                    
                    output.write(f"\n{axis.upper()} Axis: {quality}\n")
                    output.write(f"  RMS Error: {metrics.rms_error:.2f}\n")
                    if metrics.rms_error_active:
                        output.write(f"  RMS Error (active): {metrics.rms_error_active:.2f}\n")
                    output.write(f"  Peak Error: {metrics.peak_error:.1f}\n")
                    
                except Exception as e:
                    output.write(f"\n{axis.upper()}: Error - {str(e)}\n")
            
            # Oscillation detection
            output.write(f"\n\nOSCILLATION DETECTION\n{'-'*70}\n")
            
            for axis in ['roll', 'pitch', 'yaw']:
                try:
                    axis_data = get_axis_data(self.data, axis)
                    
                    if axis_data.get('gyro') is None or axis_data.get('setpoint') is None:
                        output.write(f"\n{axis.upper()}: Data not available\n")
                        continue
                    
                    # Ensure numpy arrays
                    gyro = np.asarray(axis_data['gyro'])
                    setpoint = np.asarray(axis_data['setpoint'])
                    
                    result = analyze_oscillation_complete(gyro, setpoint, axis, sample_rate)
                    
                    time_result = result['time_domain']
                    peaks = result['peaks']
                    
                    output.write(f"\n{axis.upper()} Axis:\n")
                    output.write(f"  Oscillation Detected: {time_result.detected}\n")
                    if time_result.detected:
                        output.write(f"  Severity: {time_result.severity}\n")
                        output.write(f"  Confidence: {time_result.confidence:.2f}\n")
                    output.write(f"  Variance: {time_result.mean_variance:.2f}\n")
                    
                    if peaks and len(peaks) > 0:
                        output.write(f"\n  Dominant Frequencies:\n")
                        for freq, power in peaks[:3]:
                            classification = classify_oscillation_frequency(freq)
                            output.write(f"    {freq:.1f} Hz - {classification}\n")
                    
                    # Generate recommendations
                    if time_result.detected and time_result.severity in ['Medium', 'High', 'Critical']:
                        if peaks and peaks[0][0] < 20:
                            current_i = getattr(getattr(self.config, f'{axis}_pid'), 'I')
                            recommended_i = current_i * 0.85
                            recommendations.append({
                                'axis': axis,
                                'param': 'I',
                                'current': current_i,
                                'recommended': recommended_i,
                                'reason': 'Low-frequency I-term oscillation'
                            })
                        elif peaks and peaks[0][0] < 100:
                            current_p = getattr(getattr(self.config, f'{axis}_pid'), 'P')
                            recommended_p = current_p * 0.90
                            recommendations.append({
                                'axis': axis,
                                'param': 'P',
                                'current': current_p,
                                'recommended': recommended_p,
                                'reason': 'P-term oscillation detected'
                            })
                    
                except Exception as e:
                    output.write(f"\n{axis.upper()}: Error - {str(e)}\n")
                    traceback.print_exc()
            
            # Display results
            self.results_text.insert(1.0, output.getvalue())
            
            # Display recommendations
            if recommendations:
                rec_text = "RECOMMENDED PID CHANGES (EXACT VALUES):\n" + "="*70 + "\n\n"
                
                # Check for master multiplier
                all_need_reduction = all(rec['recommended'] < rec['current'] for rec in recommendations)
                if all_need_reduction and len(recommendations) > 1:
                    avg_reduction = sum((rec['current'] - rec['recommended']) / rec['current'] for rec in recommendations) / len(recommendations)
                    
                    if avg_reduction > 0.10:
                        rec_text += "NOTE: All PIDs need reduction!\n"
                        rec_text += "Consider reducing MASTER MULTIPLIER instead:\n\n"
                        rec_text += f"  Reduce by: {int(avg_reduction * 100)}%\n"
                        rec_text += f"  If currently 100, set to {int(100 * (1 - avg_reduction))}\n\n"
                        rec_text += f"  Betaflight CLI: set simplified_master_multiplier = {int(100 * (1 - avg_reduction))}\n\n"
                        rec_text += "-"*70 + "\nOR INDIVIDUAL CHANGES:\n\n"
                
                for i, rec in enumerate(recommendations, 1):
                    rec_text += f"{i}. {rec['axis'].upper()} - {rec['param']} gain\n"
                    rec_text += f"   Current:     {rec['current']:.1f}\n"
                    rec_text += f"   Recommended: {rec['recommended']:.1f}\n"
                    rec_text += f"   Change: {rec['recommended'] - rec['current']:+.1f}\n\n"
                    
                    bf_value = int(rec['recommended'] * 10)
                    rec_text += f"   Betaflight CLI:\n"
                    rec_text += f"   set {rec['axis']}_{rec['param'].lower()} = {bf_value}\n\n"
                
                self.recommendations_text.insert(1.0, rec_text)
            else:
                self.recommendations_text.insert(1.0, "No issues detected! Your tune looks good.")
            
            self.recommendations_text.config(state=tk.DISABLED)
            self.status_var.set("Analysis complete!")
            
        except Exception as e:
            error_msg = f"ERROR: {str(e)}\n\n"
            error_msg += "Full traceback:\n"
            error_msg += traceback.format_exc()
            
            self.status_var.set(f"Error during analysis")
            self.results_text.delete(1.0, tk.END)
            self.results_text.insert(1.0, error_msg)


def main():
    root = tk.Tk()
    app = PIDTunerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
