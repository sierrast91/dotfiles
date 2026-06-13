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
        self.p_canvas = tk.Canvas(p_frame, bg=self.BG_GRAPH, highlightthickness=0)
        self.p_canvas.pack(fill="both", expand=True, padx=8, pady=8)
        
        f_frame = ttk.LabelFrame(left_panel, text="  AIRFLOW RATE TRACKER (L/min)  ", style="Lab.TLabelframe")
        f_frame.grid(row=1, column=0, sticky="nsew", padx=4, pady=6)
        self.f_canvas = tk.Canvas(f_frame, bg=self.BG_GRAPH, highlightthickness=0)
        self.f_canvas.pack(fill="both", expand=True, padx=8, pady=8)
        
        # Right Control Panel
        right_panel = ttk.Frame(self.root, padding=12)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        # Numerical Readings Box
        telemetry_box = ttk.LabelFrame(right_panel, text="  PATIENT OBSERVABILITY HUB  ", style="Lab.TLabelframe", padding=10)
        telemetry_box.pack(fill="x", pady=4)
        telemetry_box.columnconfigure(0, weight=1)
        telemetry_box.columnconfigure(1, weight=1)
        
        self.lbl_p_readout = self.create_data_field(telemetry_box, "FILT. PRESSURE", "0.0 cmH2O", 0, 0, self.CLR_FILT)
        self.lbl_v_patient = self.create_data_field(telemetry_box, "PATIENT VOLUME (Vp)", "0 mL", 0, 1, "#00E676")

        # Noise Modulators Group
        noise_frame = ttk.LabelFrame(right_panel, text="  SENSOR NOISE GENERATION MODULES  ", style="Lab.TLabelframe", padding=10)
        noise_frame.pack(fill="x", pady=4)
        self.add_setting_slider(noise_frame, "Pressure Sensor Noise σ", tk.DoubleVar(value=self.state.filter_lab["noise_pressure_amp"]), 0.0, 8.0, 0, "noise_pressure_amp", "filter")
        self.add_setting_slider(noise_frame, "Flow Sensor Noise σ", tk.DoubleVar(value=self.state.filter_lab["noise_flow_amp"]), 0.0, 15.0, 1, "noise_flow_amp", "filter")

        # Digital Filters Calibration Panel
        tuning_frame = ttk.LabelFrame(right_panel, text="  LOW-PASS SIGNAL FILTER CALIBRATION  ", style="Lab.TLabelframe", padding=10)
        tuning_frame.pack(fill="x", pady=4)
        self.add_setting_slider(tuning_frame, "Pressure Smoothing Alpha (α)", tk.DoubleVar(value=self.state.filter_lab["filter_alpha_pressure"]), 0.01, 1.0, 0, "filter_alpha_pressure", "filter")
        self.add_setting_slider(tuning_frame, "Flow Smoothing Alpha (α)", tk.DoubleVar(value=self.state.filter_lab["filter_alpha_flow"]), 0.01, 1.0, 1, "filter_alpha_flow", "filter")

        # System Loop Targets
        targets_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR LOOP BOUNDS  ", style="Lab.TLabelframe", padding=10)
        targets_frame.pack(fill="both", expand=True, pady=4)
        self.add_setting_slider(targets_frame, "PIP Target Limit", tk.DoubleVar(value=self.state.control["pip_target"]), 10, 40, 0, "pip_target", "control")
        self.add_setting_slider(targets_frame, "PEEP Target Floor", tk.DoubleVar(value=self.state.control["peep_target"]), 2, 20, 1, "peep_target", "control")

    def create_data_field(self, parent, label, default_txt, row, col, val_color):
        box = tk.Frame(parent, bg=self.BG_CARD)
        box.grid(row=row, column=col, sticky="nw", padx=6, pady=4)
        tk.Label(box, text=label, bg=self.BG_CARD, fg="#757575", font=('Segoe UI', 8, 'bold')).pack(anchor="w")
        lbl = tk.Label(box, text=default_txt, bg=self.BG_CARD, fg=val_color, font=('Segoe UI', 15, 'bold'))
        lbl.pack(anchor="w")
        return lbl

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, group_mode):
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=4)
        parent.columnconfigure(0, weight=1)
        
        header = tk.Frame(container, bg=self.BG_CARD)
        header.pack(fill="x", side="top")
        tk.Label(header, text=label, bg=self.BG_CARD, font=('Segoe UI', 9)).pack(side="left")
        val_lbl = tk.Label(header, text="", bg=self.BG_CARD, font=('Segoe UI', 9, 'bold'), fg="#FFB300")
        val_lbl.pack(side="right")
        
        def on_slider_write(*args):
            try:
                raw_val = variable.get()
                if group_mode == "control":
                    self.state.control[state_key] = raw_val
                    val_lbl.config(text=f"{int(raw_val)}")
                elif group_mode == "filter":
                    self.state.filter_lab[state_key] = raw_val
                    val_lbl.config(text=f"{raw_val:.2f}")
            except tk.TclError:
                pass
                
        variable.trace_add("write", on_slider_write)
        on_slider_write()
        ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale").pack(fill="x", side="bottom")

    def overlay_plots(self, canvas, tracking_dict, min_y, max_y, ticks, units):
        """Draws static, locked grids alongside real-time comparative waveforms"""
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w < 50 or h < 50: return
        
        # Allocate a 55-pixel left-hand margin for our y-axis values
        graph_left = 55
        graph_width = w - graph_left
        
        step_x = graph_width / max(1, len(tracking_dict["true"]) - 1)
        scale_y = h / max(0.1, max_y - min_y)
        
        # 1. DRAW FIXED BACKGROUND AXES & LABELS
        for tick_val in ticks:
            # Map values correctly where higher integers go up physically toward y=0
            y_pos = h - ((tick_val - min_y) * scale_y)
            
            # Dynamic Label placement & backing horizontal dividers
            canvas.create_line(graph_left, y_pos, w, y_pos, fill=self.GRID_COLOR, dash=(2, 4))
            canvas.create_text(graph_left - 10, y_pos, text=f"{int(tick_val)}", fill=self.TEXT_MUTED, font=('Segoe UI', 8), anchor="e")
            
        # Draw physical bounding border for the plot grid
        canvas.create_line(graph_left, 0, graph_left, h, fill=self.BORDER_COLOR)
        canvas.create_text(graph_left - 10, 15, text=units, fill="#A0A0AA", font=('Segoe UI', 8, 'bold'), anchor="e")

        # 2. RENDER STREAMS WITH FIXED MATRIX TRANSLATION
        for key, color, line_w in [("noisy", self.CLR_NOISY, 1), ("filt", self.CLR_FILT, 2), ("true", self.CLR_TRUE, 2)]:
            history = tracking_dict[key]
            
            pts = []
            for i, v in enumerate(history):
                cx = graph_left + (i * step_x)
                cy = h - ((v - min_y) * scale_y)
                # Keep clipping artifacts isolated inside canvas limits
                cy = max(0, min(h, cy))
                pts.append((cx, cy))
                
            for i in range(len(pts) - 1):
                canvas.create_line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], fill=color, width=line_w)

    def ui_refresh_loop(self):
        if not self.state.system["is_running"]: return
        
        # Pull latest buffers
        p_bundle = {
            "true": self.state.buffers["true_p_hist"],
            "noisy": self.state.buffers["noisy_p_hist"],
            "filt": self.state.buffers["filt_p_hist"]
        }
        f_bundle = {
            "true": self.state.buffers["true_f_hist"],
            "noisy": self.state.buffers["noisy_f_hist"],
            "filt": self.state.buffers["filt_f_hist"]
        }
        
        # Standard clinical constraints for alignment mapping:
        # Pressure ranges between -5 and 45 cmH2O. Flow targets -40 to 80 L/min.
        self.overlay_plots(self.p_canvas, p_bundle, -5.0, 45.0, [0, 10, 20, 30, 40], "cmH2O")
        self.overlay_plots(self.f_canvas, f_bundle, -40.0, 80.0, [-20, 0, 20, 40, 60], "L/min")
        
        # Update text widgets
        v_patient_ml = int(self.state.physics["patient_volume"] * 1000.0)
        self.lbl_p_readout.config(text=f"{self.state.filter_lab['filtered_pressure']:.1f} cmH2O")
        self.lbl_v_patient.config(text=f"{v_patient_ml} mL")
        
        self.root.after(40, self.ui_refresh_loop)

# =====================================================================
# 5. REAL-TIME SIGNAL PROCESSING & SIMULATION LOOP
# =====================================================================

def hardware_in_the_loop_worker(state):
    circuit = VentCircuit()
    p_filter = DigitalFilter()
    f_filter = DigitalFilter()
    
    while state.system["is_running"]:
        start_tick = time.perf_counter()
        
        dt = state.system["time_step"]
        cur_time = state.system["current_time"]
        
        # Run calculation cycle using the core physics components
        feedback_p_sensor = state.filter_lab["filtered_pressure"]
        duty_blower, duty_valve = VentilationController.run_control_law(state, cur_time, feedback_p_sensor)
        
        _, _, true_p, true_f, vol_lung = circuit.update(dt, duty_blower=duty_blower, duty_valve=duty_valve)
        
        # 1. PUSH CORE PHYSICAL MEASUREMENTS
        state.physics["true_pressure"] = true_p
        state.physics["true_flow"] = true_f
        state.physics["patient_volume"] = vol_lung  # Exposing standard human metric instead of tube metric
        
        # 2. INJECT PROGRAMMED SENSOR NOISE
        noisy_p = SensorNoiseModel.read(true_p, state.filter_lab["noise_pressure_amp"])
        noisy_f = SensorNoiseModel.read(true_f * 60.0, state.filter_lab["noise_flow_amp"]) # scaled to L/min
        
        state.filter_lab["noisy_pressure"] = noisy_p
        state.filter_lab["noisy_flow"] = noisy_f
        
        # 3. RUN LOW-PASS EXPONENTIAL DIGITAL SMOOTHING PIPELINES
        filtered_p = p_filter.low_pass_exponential(noisy_p, state.filter_lab["filter_alpha_pressure"])
        filtered_f = f_filter.low_pass_exponential(noisy_f, state.filter_lab["filter_alpha_flow"])
        
        state.filter_lab["filtered_pressure"] = filtered_p
        state.filter_lab["filtered_flow"] = filtered_f
        
        # 4. STREAM COMPONENT DATA TRAILS INTO SHIFT REGISTERS
        for queue, value in [
            ("true_p_hist", true_p), ("noisy_p_hist", noisy_p), ("filt_p_hist", filtered_p),
            ("true_f_hist", true_f * 60.0), ("noisy_f_hist", noisy_f), ("filt_f_hist", filtered_f)
        ]:
            state.buffers[queue].pop(0)
            state.buffers[queue].append(value)
            
        state.system["current_time"] += dt
        
        overhead = time.perf_counter() - start_tick
        time.sleep(max(0.001, dt - overhead))


if __name__ == "__main__":
    shared_state = VentilatorState()
    
    main_window = tk.Tk()
    ui_application = VentilatorUI(main_window, shared_state)
    
    hil_simulation_thread = threading.Thread(target=hardware_in_the_loop_worker, args=(shared_state,), daemon=True)
    hil_simulation_thread.start()
    
    main_window.mainloop()