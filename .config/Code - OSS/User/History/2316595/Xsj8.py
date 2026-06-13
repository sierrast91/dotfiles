"""
HIL-Ventilator Digital Twin & Sensor Filtering Testbench
Version: 1.6.0 (Medically Aligned Grid & Static Axis Engine)
"""

import tkinter as tk
from tkinter import ttk
import time
import threading
import math
import random

# =====================================================================
# 1. PHYSICS ENGINE
# =====================================================================

class Lung:
    def __init__(self, resistance=15.0, compliance=0.02, bpm=15.0, insp_time=1.33, effort=5.0):
        self.resistance = resistance     
        self.compliance = compliance     
        self.volume = 0.0                # L
        self.flow = 0.0                  # L/s
        self.p_in = 0.0
        self.pmus = 0.0 
        self.bpm = bpm
        self.cycle_time = 60.0 / bpm
        self.insp_time = insp_time
        self.effort = effort
        self.time = 0.0

    def _pmus_calc(self):
        phase = self.time % self.cycle_time
        if phase < self.insp_time:
            progress = phase / self.insp_time
            return self.effort * math.sin(math.pi * progress)
        return 0.0
        
    def update(self, p_out, dt):
        self.time += dt
        self.pmus = self._pmus_calc()
        self.p_in = (self.volume / max(0.001, self.compliance)) - self.pmus
        self.flow = (p_out - self.p_in) / self.resistance 
        self.volume += self.flow * dt 
        if self.volume < 0: self.volume = 0.0
        return self.p_in, self.flow, self.volume


class Blower:
    def __init__(self, pmax=50.0, tau=0.15):
        self.pmax = pmax
        self.tau = tau
        self.p_out = 0.0

    def update(self, duty, dt):
        p_target = duty * self.pmax
        self.p_out += (p_target - self.p_out) * (dt / self.tau)
        return self.p_out


class Valve:
    def __init__(self, pmax=45.0, tau=0.08):
        self.pmax = pmax
        self.tau = tau
        self.p_out = 0.0

    def update(self, duty, dt):
        p_target = duty * self.pmax
        self.p_out += (p_target - self.p_out) * (dt / self.tau)
        return self.p_out


class VentCircuit:
    def __init__(self, tube_res=2.0, tube_compliance=0.01):
        self.lung = Lung()
        self.blower = Blower()
        self.valve = Valve()
        self.tube_res = tube_res
        self.tube_compliance = tube_compliance
        self.tube_volume = 0.05  
        self.tube_prs = 5.0
        self.time = 0.0

    def update(self, dt, duty_blower=0.2, duty_valve=0.0):
        sub_steps = 10
        s_dt = dt / sub_steps

        for _ in range(sub_steps):
            self.time += s_dt
            prs_blower = self.blower.update(duty_blower, s_dt)
            prs_valve = self.valve.update(duty_valve, s_dt)
            _, flow_lung, _ = self.lung.update(self.tube_prs, s_dt)

            flow_blower = (prs_blower - self.tube_prs) / self.tube_res
            if self.tube_prs > prs_valve:
                flow_valve = (self.tube_prs - prs_valve) / self.tube_res
            else:
                flow_valve = 0.0  

            flow_net = flow_blower - flow_valve - flow_lung
            self.tube_volume += flow_net * s_dt
            self.tube_volume = max(0.001, self.tube_volume)
            self.tube_prs = self.tube_volume / self.tube_compliance

        return prs_blower, prs_valve, self.tube_prs, self.lung.flow, self.lung.volume

# =====================================================================
# 2. SENSOR & DIGITAL FILTER CORES
# =====================================================================

class SensorNoiseModel:
    @staticmethod
    def read(true_value, noise_amplitude):
        """Injects randomized white noise into pristine physics channels"""
        if noise_amplitude <= 0:
            return true_value
        noise = random.gauss(0, noise_amplitude)
        return true_value + noise


class DigitalFilter:
    def __init__(self):
        self.prev_ema = None
        self.window = []

    def low_pass_exponential(self, current_value, alpha):
        """EMA Filter: Lower alpha = stronger smoothing, higher latency"""
        if self.prev_ema is None:
            self.prev_ema = current_value
            return current_value
        self.prev_ema = (alpha * current_value) + ((1.0 - alpha) * self.prev_ema)
        return self.prev_ema

    def moving_average(self, current_value, window_size):
        """Symmetric box filter smoothing buffer arrays"""
        size = max(1, int(window_size))
        self.window.append(current_value)
        if len(self.window) > size:
            self.window.pop(0)
        return sum(self.window) / len(self.window)

# =====================================================================
# 3. GLOBAL HUB ARCHITECTURE
# =====================================================================

class VentilatorState:
    def __init__(self):
        self.system = {"is_running": True, "time_step": 0.02, "current_time": 0.0}
        self.control = {"pip_target": 25.0, "peep_target": 5.0, "rr_bpm": 15, "ie_ratio": 0.33}
        
        self.physics = {
            "lung_resistance": 15.0, "lung_compliance": 0.02, "patient_effort": 6.0,
            "tube_compliance": 0.01, "tube_resistance": 2.0,
            "true_pressure": 5.0, "true_flow": 0.0, "patient_volume": 0.0
        }
        
        # FILTER LAB PROPERTIES
        self.filter_lab = {
            "noise_pressure_amp": 2.5,
            "noise_flow_amp": 4.0,
            "filter_alpha_pressure": 0.20,
            "filter_alpha_flow": 0.20,
            
            "noisy_pressure": 5.0,
            "filtered_pressure": 5.0,
            "noisy_flow": 0.0,
            "filtered_flow": 0.0
        }
        
        # HISTORICAL MATRIX FOR OVERLAY CHARTS
        self.buffers = {
            "true_p_hist": [0.0] * 120, "noisy_p_hist": [0.0] * 120, "filt_p_hist": [0.0] * 120,
            "true_f_hist": [0.0] * 120, "noisy_f_hist": [0.0] * 120, "filt_f_hist": [0.0] * 120
        }


class VentilationController:
    @staticmethod
    def run_control_law(state, current_time, feedback_pressure):
        # The ventilator loops now rely exclusively on filtered sensor values, not true values
        breath_duration = 60.0 / max(1, state.control["rr_bpm"])
        is_inspiring = (current_time % breath_duration) < (breath_duration * state.control["ie_ratio"])
        
        if is_inspiring:
            # Simple proportional scaling up to target PIP limit
            blower_duty = min(1.0, max(0.05, state.control["pip_target"] / 45.0))
            valve_duty = 0.98   
        else:
            blower_duty = 0.08  
            valve_duty = min(0.9, max(0.05, state.control["peep_target"] / 40.0))
            
        return blower_duty, valve_duty

# =====================================================================
# 4. USER INTERFACE ENGINE (WITH MEDICALLY ALIGNED STATIC AXES & Y-LABELS)
# =====================================================================

class VentilatorUI:
    def __init__(self, root, state):
        self.root = root
        self.state = state
        
        self.BG_DARK = "#101012"
        self.BG_CARD = "#17171C"
        self.BG_GRAPH = "#08080A"
        self.BORDER_COLOR = "#2A2A33"
        self.GRID_COLOR = "#1C1C24"
        self.TEXT_MUTED = "#646470"
        
        # OVERLAY COLOR CODING KEYS
        self.CLR_TRUE = "#00E5FF"   # Pristine Telemetry (Cyan)
        self.CLR_NOISY = "#FF1744"  # Raw Defective Sensor Signal (Crimson)
        self.CLR_FILT = "#FFEA00"   # Low-Pass Filter Output (Yellow)
        
        self.root.title("HIL Filter Signal Processing Lab & Twin Workbench")
        self.root.geometry("1300x880")
        self.root.configure(bg=self.BG_DARK)
        
        self.setup_styles()
        self.create_layout()
        self.ui_refresh_loop()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background=self.BG_DARK, foreground="#E2E2E8")
        style.configure('Lab.TLabelframe', background=self.BG_DARK, bordercolor=self.BORDER_COLOR, relief="solid", borderwidth=1)
        style.configure('Lab.TLabelframe.Label', background=self.BG_DARK, foreground="#A0A0AA", font=('Segoe UI', 9, 'bold'))
        style.configure('TLabel', background=self.BG_CARD, foreground="#E2E2E8")
        style.configure('Horizontal.TScale', background=self.BG_CARD, troughcolor=self.BG_DARK, sliderthickness=12, borderwidth=0)

    def create_layout(self):
        self.root.columnconfigure(0, weight=3, minsize=780)
        self.root.columnconfigure(1, weight=1, minsize=460)
        self.root.rowconfigure(0, weight=1)
        
        # Left Panel (Comparative Overlays)
        left_panel = ttk.Frame(self.root, padding=12)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.rowconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)
        
        p_frame = ttk.LabelFrame(left_panel, text="  PRESSURE MONITORING LAB (cmH2O)  ", style="Lab.TLabelframe")
        p_frame.grid(row=0, column=0, sticky="nsew", padx=4, pady=6)