"""
HIL-Ventilator Digital Twin & Control Testbench
Version: 1.1.0 (Modular Base Configuration)
Architecture: Single-File State Hub with Decoupled Physics and Control Blocks
"""

import tkinter as tk
from tkinter import ttk
import time
import threading
import math

class VentilatorTestbench:
    def __init__(self, root):
        self.root = root
        self.root.title("HIL-Ventilator Digital Twin & Control Testbench v1.1.0")
        self.root.geometry("1200x820")
        self.root.configure(bg="#121214")
        
        # --- UI DESIGN CONSTANTS ---
        self.BG_DARK = "#121214"
        self.BG_CARD = "#1A1A1E"
        self.BG_GRAPH = "#0A0A0C"
        self.BORDER_COLOR = "#2C2C35"
        self.COLOR_PRES = "#00E5FF"  # Cyan
        self.COLOR_FLOW = "#00E676"  # Neon Green
        
        # --- 1. SINGLE SOURCE OF TRUTH STATE HUB ---
        self.state = {
            "system": {
                "is_running": True,
                "time_step": 0.04,          # 40ms loop iteration execution
                "current_time": 0.0
            },
            "control": {
                "vent_mode": "PCV",         # Prepared for multi-mode expansions
                "pip_target": 25.0,
                "peep_target": 5.0,
                "rr_bpm": 15,
                "ie_ratio": 0.33,           # 1:2 ratio (I-Time is 33% of total breath cycle)
            },
            "physics": {
                "measured_pressure": 0.0,
                "measured_flow": 0.0,
                "measured_volume": 0.0,
                "lung_resistance": 15.0,    # Default R
                "lung_compliance": 0.02,    # Default C
            },
            "buffers": {
                "pressure_history": [0.0] * 150,
                "flow_history": [0.0] * 150
            },
            "pid_tuning": {
                "kp": 0.8,
                "ki": 1.2,
                "kd": 0.0,
                "integral_error": 0.0,
                "last_error": 0.0
            }
        }
        
        # --- 2. LAYOUT INITIALIZATION ---
        self.setup_styles()
        self.create_layout()
        
        # --- 3. HARDWARE-IN-THE-LOOP THREAD START ---
        self.physics_thread = threading.Thread(target=self.physics_core_loop, daemon=True)
        self.physics_thread.start()
        
        # --- 4. GRAPHICAL UI MAIN LOOP TICKER ---
        self.ui_refresh_loop()

    def setup_styles(self):
        """ Configures modern slate-dark clinical UI aesthetics """
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background=self.BG_DARK, foreground="#E0E0E6")
        
        style.configure('Medical.TLabelframe', background=self.BG_DARK, bordercolor=self.BORDER_COLOR, relief="solid", borderwidth=1)
        style.configure('Medical.TLabelframe.Label', background=self.BG_DARK, foreground="#90A4AE", font=('Segoe UI', 10, 'bold'))
        
        style.configure('TLabel', background=self.BG_CARD, foreground="#E0E0E6", font=('Segoe UI', 10))
        style.configure('Muted.TLabel', background=self.BG_CARD, foreground="#757575", font=('Segoe UI', 9, 'bold'))
        
        style.configure('PressureDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_PRES, font=('Segoe UI', 28, 'bold'))
        style.configure('FlowDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_FLOW, font=('Segoe UI', 28, 'bold'))
        
        style.configure('Horizontal.TScale', background=self.BG_CARD, troughcolor=self.BG_DARK, sliderthickness=14, borderwidth=0)

    def create_layout(self):
        """ Builds layout architecture safely partitioned for expansion modules """
        self.root.columnconfigure(0, weight=3, minsize=750)
        self.root.columnconfigure(1, weight=1, minsize=380)
        self.root.rowconfigure(0, weight=1)
        
        # --- LEFT PANEL: PLOTTING CANVASES ---
        left_panel = ttk.Frame(self.root, padding=15)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.rowconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)
        
        p_frame = ttk.LabelFrame(left_panel, text="  AIRWAY PRESSURE (cmH2O)  ", style="Medical.TLabelframe")
        p_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=8)
        self.p_canvas = tk.Canvas(p_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.p_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        f_frame = ttk.LabelFrame(left_panel, text="  AIRWAY FLOW RATE (L/min)  ", style="Medical.TLabelframe")
        f_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)
        self.f_canvas = tk.Canvas(f_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.f_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        # --- RIGHT PANEL: DATA ENGINE TELEMETRY & CONTROLS ---
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        # Critical Master Alarm Banner Widget
        self.alarm_banner = tk.Label(
            right_panel, 
            text="SYSTEM STATUS: NORMAL", 
            bg="#0F2419", fg="#00E676", 
            font=('Segoe UI', 11, 'bold'),
            height=2, bd=1, relief="solid", highlightbackground=self.BORDER_COLOR
        )
        self.alarm_banner.pack(fill="x", pady=(0, 8))
        
        # Live Numerical Metrics Framework
        telemetry_frame = ttk.LabelFrame(right_panel, text="  LIVE NUMERICS  ", style="Medical.TLabelframe", padding=15)
        telemetry_frame.pack(fill="x", pady=8)
        telemetry_frame.columnconfigure(0, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        
        pip_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        pip_box.grid(row=0, column=0, sticky="nw", padx=5, pady=5)
        ttk.Label(pip_box, text="PIP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_pip = ttk.Label(pip_box, text="0.0", style="PressureDisplay.TLabel")
        self.lbl_pip.pack(anchor="w")
        ttk.Label(pip_box, text="cmH2O", style="Muted.TLabel").pack(anchor="w")
        
        peep_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        peep_box.grid(row=0, column=1, sticky="nw", padx=5, pady=5)
        ttk.Label(peep_box, text="PEEP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_peep = ttk.Label(peep_box, text="0.0", style="FlowDisplay.TLabel")
        self.lbl_peep.pack(anchor="w")
        ttk.Label(peep_box, text="cmH2O", style="Muted.TLabel").pack(anchor="w")
        
        # Ventilator Setting Sliders Panel Scope
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR PARAMETERS  ", style="Medical.TLabelframe", padding=12)
        settings_frame.pack(fill="x", pady=4)
        
        self.sl_pip = tk.DoubleVar(value=self.state["control"]["pip_target"])
        self.sl_peep = tk.DoubleVar(value=self.state["control"]["peep_target"])
        self.sl_rr = tk.DoubleVar(value=self.state["control"]["rr_bpm"])
        
        self.add_setting_slider(settings_frame, "Target PIP Limit (cmH2O)", self.sl_pip, 10, 40, 0, "pip_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Target PEEP Floor (cmH2O)", self.sl_peep, 0, 20, 1, "peep_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Respiratory Rate (BPM)", self.sl_rr, 10, 35, 2, "rr_bpm", is_physics=False)

        # Patient Anatomy Disease Twin Modifiers Panel Scope
        patient_frame = ttk.LabelFrame(right_panel, text="  PATIENT ANATOMICAL TWIN  ", style="Medical.TLabelframe", padding=12)
        patient_frame.pack(fill="both", expand=True, pady=8)
        
        self.sl_res = tk.DoubleVar(value=self.state["physics"]["lung_resistance"])
        # Multiplied integer scaling map to preserve clean Tkinter tracking bounds
        self.sl_comp = tk.DoubleVar(value=self.state["physics"]["lung_compliance"] * 1000.0)
        
        self.add_setting_slider(patient_frame, "Airway Resistance (R: Friction)", self.sl_res, 5, 80, 0, "lung_resistance", is_physics=True)
        self.add_setting_slider(patient_frame, "Lung Compliance (C: Elasticity)", self.sl_comp, 5, 50, 1, "lung_compliance", is_physics=True)

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, is_physics=False):
        """ Dynamic slider injection linking user controls directly to the state parameters """
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=8)
        parent.columnconfigure(0, weight=1)
        
        header_frame = tk.Frame(container, bg=self.BG_CARD)
        header_frame.pack(fill="x", side="top", pady=(0, 2))
        
        ttk.Label(header_frame, text=label).pack(side="left")
        val_lbl = ttk.Label(header_frame, text="", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        def on_slider_write(*args):
            try:
                raw_val = variable.get()
                target_dict = "physics" if is_physics else "control"
                
                # Perform precision scaling operations on compliance if intercepted
                if state_key == "lung_compliance":
                    scaled_val = raw_val / 1000.0
                    self.state[target_dict][state_key] = scaled_val
                    val_lbl.config(text=f"{scaled_val:.3f}")
                else:
                    self.state[target_dict][state_key] = raw_val
                    if raw_val >= 1.0:
                        val_lbl.config(text=f"{raw_val:.1f}" if isinstance(raw_val, float) and not raw_val.is_integer() else f"{int(raw_val)}")
                    else:
                        val_lbl.config(text=f"{raw_val:.2f}")
            except tk.TclError:
                pass
                
        variable.trace_add("write", on_slider_write)
        on_slider_write() # Run initialization update
        
        slider = ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale")
        slider.pack(fill="x", side="bottom")

    # --- 5. HIGHLY MODULAR SUB-FUNCTIONAL CALCULATIONS ---
    
    def calculate_breath_timing(self, current_time, rr, ie_ratio):
        """ Evaluates execution phases based on mathematical cycle thresholds """
        breath_duration = 60.0 / max(1, rr)
        inspiration_duration = breath_duration * ie_ratio
        cycle_time = current_time % breath_duration
        is_inspiring = cycle_time < inspiration_duration
        return is_inspiring, cycle_time, inspiration_duration

    def get_mode_target_pressure(self, is_inspiring, cycle_time, ins_dur, pip, peep):
        """ Handles targeted pressure profiling. Easily extendable to multi-mode ventilation. """
        if self.state["control"]["vent_mode"] == "PCV":
            return pip if is_inspiring else peep
        # Future expansions: Add VCV or PRVC conditionals here safely
        return peep

    def run_pid_controller(self, target_pressure, current_pressure, is_inspiring, dt):
        """ Runs independent closed-loop calculations based on target metrics """
        p_tune = self.state["pid_tuning"]
        error = target_pressure - current_pressure
        
        if is_inspiring:
            p_tune["integral_error"] += error * dt
            p_tune["integral_error"] = max(-5.0, min(p_tune["integral_error"], 10.0)) # Anti-windup
        else:
            p_tune["integral_error"] = 0.0 # Fast dump integration memories on exhaust
            
        derivative_error = (error - p_tune["last_error"]) / dt
        p_tune["last_error"] = error
        
        effort = (p_tune["kp"] * error) + (p_tune["ki"] * p_tune["integral_error"]) + (p_tune["kd"] * derivative_error)
        return max(0.0, min(effort, 60.0))

    def compute_lung_physics(self, blower_cmd, is_inspiring, dt):
        """ Pure mathematical translation of human respiratory physics equations """
        p_core = self.state["physics"]
        R = p_core["lung_resistance"]
        C = p_core["lung_compliance"]
        vol = p_core["measured_volume"]
        peep = self.state["control"]["peep_target"]
        
        elastic_recoil = vol / C
        
        # Fluid connection vector states
        if is_inspiring:
            flow_l_sec = (blower_cmd - elastic_recoil) / R
        else:
            flow_l_sec = (peep - elastic_recoil) / R
            
        vol += flow_l_sec * dt
        vol = max(0.0, vol) # Anti-collapse safe bound
        
        # Re-derive the sensor network line circuit pressures
        airway_pressure = (flow_l_sec * R) + elastic_recoil
        return airway_pressure, flow_l_sec, vol

    def write_telemetry_buffers(self, pressure, flow, volume):
        """ Direct write transactions sending computed telemetry down to structural buffers """
        p_core = self.state["physics"]
        p_core["measured_pressure"] = pressure
        p_core["measured_flow"] = flow
        p_core["measured_volume"] = volume
        
        self.state["buffers"]["pressure_history"].pop(0)
        self.state["buffers"]["pressure_history"].append(pressure)
        
        self.state["buffers"]["flow_history"].pop(0)
        self.state["buffers"]["flow_history"].append(flow * 60.0) # Scale up to L/min metrics

    def physics_core_loop(self):
        """ Refactored deterministic tracking scheduler driving isolated micro-routines """
        while self.state["system"]["is_running"]:
            start_tick = time.perf_counter()
            
            # Unpack environmental and controller states
            dt = self.state["system"]["time_step"]
            cur_time = self.state["system"]["current_time"]
            rr = self.state["control"]["rr_bpm"]
            ie = self.state["control"]["ie_ratio"]
            pip = self.state["control"]["pip_target"]
            peep = self.state["control"]["peep_target"]
            fb_pres = self.state["physics"]["measured_pressure"]
            
            # Step A: Evaluate timing cycles
            is_inspiring, cycle_t, ins_d = self.calculate_breath_timing(cur_time, rr, ie)
            
            # Step B: Identify command goals based on active mode configuration
            target_p = self.get_mode_target_pressure(is_inspiring, cycle_t, ins_d, pip, peep)
            
            # Step C: Run the PID firmware calculations
            blower_voltage = self.run_pid_controller(target_p, fb_pres, is_inspiring, dt)
            
            # Step D: Process fluid dynamics twin calculations
            pres_out, flow_out, vol_out = self.compute_lung_physics(blower_voltage, is_inspiring, dt)
            
            # Step E: Lock state alterations to storage addresses
            self.write_telemetry_buffers(pres_out, flow_out, vol_out)
            
            # Step clock time forward
            self.state["system"]["current_time"] += dt
            
            # Match high-precision clock frame speed overhead boundaries
            overhead = time.perf_counter() - start_tick
            time.sleep(max(0.001, dt - overhead))

    # --- 6. RENDERING MONITORS & GRAPHICS PIPELINE ---

    def draw_single_waveform(self, canvas, history, color, min_y, max_y, grid_lines_count):
        """ Renders scaled linear trace elements onto specified tracking canvas arrays """
        canvas.delete("all")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w < 10 or h < 10:
            return
            
        # Plot structural visual baseline grid coordinates
        for i in range(grid_lines_count + 1):
            y_pos = h - (i * (h / max(1, grid_lines_count)))
            canvas.create_line(0, y_pos, w, y_pos, fill="#1E1E24", dash=(2, 4))
            
        points_count = len(history)
        step_x = w / max(1, points_count - 1)
        scale_y = h / max(0.1, max_y - min_y)
        
        points_coordinates = []
        for idx, val in enumerate(history):
            x = idx * step_x
            y = h - ((val - min_y) * scale_y)
            points_coordinates.append((x, y))
            
        for idx in range(len(points_coordinates) - 1):
            canvas.create_line(
                points_coordinates[idx][0], points_coordinates[idx][1],
                points_coordinates[idx + 1][0], points_coordinates[idx + 1][1],
                fill=color, width=2, capstyle="round", smooth=True
            )

    def draw_graphs(self):
        """ Dispatches asynchronous rendering demands for each individual monitor window """
        self.draw_single_waveform(self.p_canvas, self.state["buffers"]["pressure_history"], self.COLOR_PRES, -5.0, 45.0, 5)
        self.draw_single_waveform(self.f_canvas, self.state["buffers"]["flow_history"], self.COLOR_FLOW, -70.0, 70.0, 6)

    def check_safety_rules(self, measured_pip):
        """ Evaluates sensor data boundaries to flag clinical warnings """
        if measured_pip > 38.0:
            return "⚠️ CRITICAL ALARM: HIGH PRESSURE OCCLUSION HAZARD", "#3A0D0D", "#FF5252"
        elif measured_pip < 8.0:
            return "⚠️ CRITICAL ALARM: PATIENT CIRCUIT DISCONNECTED", "#3A2E0D", "#FFD740"
        return "SYSTEM STATUS: NORMAL", "#0F2419", "#00E676"

    def ui_refresh_loop(self):
        """ Visual frame updater loop running on the primary master GUI engine context """
        if not self.state["system"]["is_running"]:
            return
            
        self.draw_graphs()
        
        p_hist = self.state["buffers"]["pressure_history"]
        measured_pip = max(p_hist[-40:])
        measured_peep = max(0.0, min(p_hist[-40:]))
        
        self.lbl_pip.config(text=f"{measured_pip:.1f}")
        self.lbl_peep.config(text=f"{measured_peep:.1f}")
        
        # Execute automated safety monitoring evaluation
        txt, bg_color, fg_color = self.check_safety_rules(measured_pip)
        self.alarm_banner.config(text=txt, bg=bg_color, fg=fg_color)
        
        self.root.after(50, self.ui_refresh_loop)

if __name__ == "__main__":
    root = tk.Tk()
    app = VentilatorTestbench(root)
    root.mainloop()