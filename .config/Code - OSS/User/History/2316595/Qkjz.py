"""
HIL-Ventilator Digital Twin & Control Testbench
Version: 1.2.0 (Multi-Class Single-File Base)
Architecture: Object-Oriented Component Segregation with Shared State Hub
"""

import tkinter as tk
from tkinter import ttk
import time
import threading

class VentilatorState:
    """ Single Source of Truth data hub coordinating memory structures across classes """
    def __init__(self):
        self.system = {
            "is_running": True,
            "time_step": 0.04,          # 40ms simulation step
            "current_time": 0.0
        }
        self.control = {
            "vent_mode": "PCV",         # Ready for "VCV", "PSV", etc.
            "pip_target": 25.0,
            "peep_target": 5.0,
            "rr_bpm": 15,
            "ie_ratio": 0.33,           # 1:2 ratio
        }
        self.physics = {
            "measured_pressure": 0.0,
            "measured_flow": 0.0,
            "measured_volume": 0.0,
            "lung_resistance": 15.0,
            "lung_compliance": 0.02,
        }
        self.buffers = {
            "pressure_history": [0.0] * 150,
            "flow_history": [0.0] * 150
        }
        self.pid_tuning = {
            "kp": 0.8,
            "ki": 1.2,
            "kd": 0.0,
            "integral_error": 0.0,
            "last_error": 0.0
        }


class LungTwin:
    """ Isolated Mathematical Simulator mimicking human respiratory mechanics """
    @staticmethod
    def compute_physics(state, blower_cmd, is_inspiring, dt):
        R = state.physics["lung_resistance"]
        C = state.physics["lung_compliance"]
        vol = state.physics["measured_volume"]
        peep = state.control["peep_target"]
        
        elastic_recoil = vol / C
        
        if is_inspiring:
            flow_l_sec = (blower_cmd - elastic_recoil) / R
        else:
            flow_l_sec = (peep - elastic_recoil) / R
            
        vol += flow_l_sec * dt
        vol = max(0.0, vol) 
        
        airway_pressure = (flow_l_sec * R) + elastic_recoil
        return airway_pressure, flow_l_sec, vol


class VentilationController:
    """ High-fidelity firmware execution blocks managing PID computations and loop pacing """
    @staticmethod
    def calculate_breath_timing(current_time, rr, ie_ratio):
        breath_duration = 60.0 / max(1, rr)
        inspiration_duration = breath_duration * ie_ratio
        cycle_time = current_time % breath_duration
        return cycle_time < inspiration_duration, cycle_time, inspiration_duration

    @staticmethod
    def get_target_profile(state, is_inspiring):
        """ Target profile factory. Easily expand code here for alternative delivery modes. """
        if state.control["vent_mode"] == "PCV":
            return state.control["pip_target"] if is_inspiring else state.control["peep_target"]
        return state.control["peep_target"]

    @staticmethod
    def run_pid(state, target_p, current_p, is_inspiring, dt):
        p_tune = state.pid_tuning
        error = target_p - current_p
        
        if is_inspiring:
            p_tune["integral_error"] += error * dt
            p_tune["integral_error"] = max(-5.0, min(p_tune["integral_error"], 10.0))
        else:
            p_tune["integral_error"] = 0.0
            
        derivative_error = (error - p_tune["last_error"]) / dt
        p_tune["last_error"] = error
        
        effort = (p_tune["kp"] * error) + (p_tune["ki"] * p_tune["integral_error"]) + (p_tune["kd"] * derivative_error)
        return max(0.0, min(effort, 60.0))


class VentilatorUI:
    """ Render engine processing UI updates, canvas drafting, and window loops """
    def __init__(self, root, state):
        self.root = root
        self.state = state
        
        # Color Palettes
        self.BG_DARK = "#121214"
        self.BG_CARD = "#1A1A1E"
        self.BG_GRAPH = "#0A0A0C"
        self.BORDER_COLOR = "#2C2C35"
        self.COLOR_PRES = "#00E5FF"
        self.COLOR_FLOW = "#00E676"
        
        self.root.title("HIL-Ventilator Digital Twin & Control Testbench v1.2.0")
        self.root.geometry("1200x820")
        self.root.configure(bg=self.BG_DARK)
        
        self.setup_styles()
        self.create_layout()
        self.ui_refresh_loop()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background=self.BG_DARK, foreground="#E0E0E6")
        style.configure('Medical.TLabelframe', background=self.BG_DARK, bordercolor=self.BORDER_COLOR, relief="solid", borderwidth=1)
        style.configure('Medical.TLabelframe.Label', background=self.BG_DARK, foreground="#90A4AE", font=('Segoe UI', 10, 'bold'))
        style.configure('TLabel', background=self.BG_CARD, foreground="#E0E0E6")
        style.configure('Muted.TLabel', background=self.BG_CARD, foreground="#757575", font=('Segoe UI', 9, 'bold'))
        style.configure('PressureDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_PRES, font=('Segoe UI', 28, 'bold'))
        style.configure('FlowDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_FLOW, font=('Segoe UI', 28, 'bold'))
        style.configure('Horizontal.TScale', background=self.BG_CARD, troughcolor=self.BG_DARK, sliderthickness=14, borderwidth=0)

    def create_layout(self):
        self.root.columnconfigure(0, weight=3, minsize=750)
        self.root.columnconfigure(1, weight=1, minsize=380)
        self.root.rowconfigure(0, weight=1)
        
        # Graphs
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
        
        # Right Control Column
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        self.alarm_banner = tk.Label(right_panel, text="SYSTEM STATUS: NORMAL", bg="#0F2419", fg="#00E676", font=('Segoe UI', 11, 'bold'), height=2, bd=1, relief="solid", highlightbackground=self.BORDER_COLOR)
        self.alarm_banner.pack(fill="x", pady=(0, 8))
        
        telemetry_frame = ttk.LabelFrame(right_panel, text="  LIVE NUMERICS  ", style="Medical.TLabelframe", padding=15)
        telemetry_frame.pack(fill="x", pady=8)
        telemetry_frame.columnconfigure(0, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        
        pip_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        pip_box.grid(row=0, column=0, sticky="nw", padx=5, pady=5)
        ttk.Label(pip_box, text="PIP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_pip = ttk.Label(pip_box, text="0.0", style="PressureDisplay.TLabel")
        self.lbl_pip.pack(anchor="w")
        
        peep_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        peep_box.grid(row=0, column=1, sticky="nw", padx=5, pady=5)
        ttk.Label(peep_box, text="PEEP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_peep = ttk.Label(peep_box, text="0.0", style="FlowDisplay.TLabel")
        self.lbl_peep.pack(anchor="w")
        
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR PARAMETERS  ", style="Medical.TLabelframe", padding=12)
        settings_frame.pack(fill="x", pady=4)
        
        self.add_setting_slider(settings_frame, "Target PIP Limit (cmH2O)", tk.DoubleVar(value=self.state.control["pip_target"]), 10, 40, 0, "pip_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Target PEEP Floor (cmH2O)", tk.DoubleVar(value=self.state.control["peep_target"]), 0, 20, 1, "peep_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Respiratory Rate (BPM)", tk.DoubleVar(value=self.state.control["rr_bpm"]), 10, 35, 2, "rr_bpm", is_physics=False)

        patient_frame = ttk.LabelFrame(right_panel, text="  PATIENT ANATOMICAL TWIN  ", style="Medical.TLabelframe", padding=12)
        patient_frame.pack(fill="both", expand=True, pady=8)
        
        self.add_setting_slider(patient_frame, "Airway Resistance (R)", tk.DoubleVar(value=self.state.physics["lung_resistance"]), 5, 80, 0, "lung_resistance", is_physics=True)
        self.add_setting_slider(patient_frame, "Lung Compliance (C)", tk.DoubleVar(value=self.state.physics["lung_compliance"] * 1000.0), 5, 50, 1, "lung_compliance", is_physics=True)

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, is_physics=False):
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=8)
        parent.columnconfigure(0, weight=1)
        
        header_frame = tk.Frame(container, bg=self.BG_CARD)
        header_frame.pack(fill="x", side="top")
        
        ttk.Label(header_frame, text=label).pack(side="left")
        val_lbl = ttk.Label(header_frame, text="", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        def on_slider_write(*args):
            try:
                raw_val = variable.get()
                if state_key == "lung_compliance":
                    scaled = raw_val / 1000.0
                    self.state.physics[state_key] = scaled
                    val_lbl.config(text=f"{scaled:.3f}")
                else:
                    target = self.state.physics if is_physics else self.state.control
                    target[state_key] = raw_val
                    val_lbl.config(text=f"{int(raw_val)}" if raw_val.is_integer() else f"{raw_val:.1f}")
            except tk.TclError:
                pass
                
        variable.trace_add("write", on_slider_write)
        on_slider_write()
        ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale").pack(fill="x", side="bottom")

    def draw_trace(self, canvas, history, color, min_y, max_y):
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w < 10 or h < 10: return
        
        step_x = w / max(1, len(history) - 1)
        scale_y = h / max(0.1, max_y - min_y)
        
        pts = [(i * step_x, h - ((v - min_y) * scale_y)) for i, v in enumerate(history)]
        for i in range(len(pts) - 1):
            canvas.create_line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], fill=color, width=2)

    def ui_refresh_loop(self):
        if not self.state.system["is_running"]: return
        
        self.draw_trace(self.p_canvas, self.state.buffers["pressure_history"], self.COLOR_PRES, -5.0, 45.0)
        self.draw_trace(self.f_canvas, self.state.buffers["flow_history"], self.COLOR_FLOW, -70.0, 70.0)
        
        p_hist = self.state.buffers["pressure_history"]
        measured_pip = max(p_hist[-40:])
        measured_peep = max(0.0, min(p_hist[-40:]))
        
        self.lbl_pip.config(text=f"{measured_pip:.1f}")
        self.lbl_peep.config(text=f"{measured_peep:.1f}")
        
        if measured_pip > 38.0:
            self.alarm_banner.config(text="⚠️ CRITICAL ALARM: HIGH PRESSURE OCCLUSION", bg="#3A0D0D", fg="#FF5252")
        elif measured_pip < 8.0:
            self.alarm_banner.config(text="⚠️ CRITICAL ALARM: CIRCUITS DISCONNECTED", bg="#3A2E0D", fg="#FFD740")
        else:
            self.alarm_banner.config(text="SYSTEM STATUS: NORMAL", bg="#0F2419", fg="#00E676")
            
        self.root.after(50, self.ui_refresh_loop)


def hardware_in_the_loop_worker(state):
    """ The HIL Real-Time background execution thread loop """
    while state.system["is_running"]:
        start_tick = time.perf_counter()
        
        dt = state.system["time_step"]
        cur_time = state.system["current_time"]
        rr = state.control["rr_bpm"]
        ie = state.control["ie_ratio"]
        
        # 1. Check breath timing cycle stage
        is_inspiring, _, _ = VentilationController.calculate_breath_timing(cur_time, rr, ie)
        
        # 2. Extract operational goal profile rules configuration
        target_p = VentilationController.get_target_profile(state, is_inspiring)
        
        # 3. Process current measured feedback through PID loops
        fb_pres = state.physics["measured_pressure"]
        voltage_cmd = VentilationController.run_pid(state, target_p, fb_pres, is_inspiring, dt)
        
        # 4. Step the biological digital twin simulation forwards
        p, f, v = LungTwin.compute_physics(state, voltage_cmd, is_inspiring, dt)
        
        # 5. Flush parameters to tracking metrics arrays
        state.physics["measured_pressure"] = p
        state.physics["measured_flow"] = f
        state.physics["measured_volume"] = v
        
        state.buffers["pressure_history"].pop(0)
        state.buffers["pressure_history"].append(p)
        state.buffers["flow_history"].pop(0)
        state.buffers["flow_history"].append(f * 60.0)
        
        state.system["current_time"] += dt
        
        overhead = time.perf_counter() - start_tick
        time.sleep(max(0.001, dt - overhead))


if __name__ == "__main__":
    # Create the central shared data hub
    shared_state = VentilatorState()
    
    # Initialize UI and attach it to the shared state
    root = tk.Tk()
    ui_app = VentilatorUI(root, shared_state)
    
    # Fire up background HIL hardware loop simulation thread
    bg_thread = threading.Thread(target=hardware_in_the_loop_worker, args=(shared_state,), daemon=True)
    bg_thread.start()
    
    root.mainloop()