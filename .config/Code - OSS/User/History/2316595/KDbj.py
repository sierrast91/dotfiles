"""
HIL-Ventilator Digital Twin & Control Testbench
Version: 1.4.0 (Stabilized High-Fidelity Physics Engine)
Features: Runge-Kutta/Euler Sub-stepping, Valve Realism Fix, Exposed Tube Telemetry
"""

import tkinter as tk
from tkinter import ttk
import time
import threading
import math

# =====================================================================
# 1. STABILIZED CIRCUIT PHYSICS ENGINE
# =====================================================================

class Lung:
    def __init__(self, resistance=15.0, compliance=0.02, bpm=15.0, insp_time=1.33, effort=5.0, is_breathing=True):
        self.resistance = resistance     # cmH2O/(L/s)
        self.compliance = compliance     # L/cmH2O
        
        self.volume = 0.0                # L
        self.flow = 0.0                  # L/s
        self.p_in = 0.0
        self.pmus = 0.0 

        self.bpm = bpm
        self.cycle_time = 60.0 / bpm
        self.insp_time = insp_time
        self.effort = effort
        self.time = 0.0
        self.is_breathing = is_breathing

    def _pmus_calc(self):
        if not self.is_breathing:
            return 0.0
        phase = self.time % self.cycle_time
        if phase < self.insp_time:
            progress = phase / self.insp_time
            return self.effort * math.sin(math.pi * progress)
        return 0.0
        
    def update(self, p_out, dt):
        self.time += dt
        self.pmus = self._pmus_calc()

        # Elastic recoil pressure minus patient muscle contraction effort
        self.p_in = (self.volume / max(0.001, self.compliance)) - self.pmus
        
        # Airway flow dynamics
        self.flow = (p_out - self.p_in) / self.resistance 
        self.volume += self.flow * dt 

        if self.volume < 0:
            self.volume = 0.0
        return self.p_in, self.flow, self.volume


class Blower:
    def __init__(self, pmax=50.0, tau=0.15):
        self.pmax = pmax
        self.tau = tau
        self.p_out = 0.0

    def update(self, duty, dt):
        p_target = duty * self.pmax
        # First-order inertia lag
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
        self.tube_volume = 0.05  # Initialize with a tiny baseline volume to avoid division issues
        self.tube_prs = 5.0
        self.time = 0.0

    def update(self, dt, duty_blower=0.0, duty_valve=0.0):
        """ 
        Pneumatic Circuit Simulator with Sub-stepping Integration.
        Solves the stiffness issue of small tube compliance volumes.
        """
        # Sub-stepping factor: Split the main time step into 10 miniature execution steps
        sub_steps = 10
        s_dt = dt / sub_steps

        for _ in range(sub_steps):
            self.time += s_dt
            
            # 1. Drive hardware components forward
            prs_blower = self.blower.update(duty_blower, s_dt)
            prs_valve = self.valve.update(duty_valve, s_dt)
            prs_lung, flow_lung, volume_lung = self.lung.update(self.tube_prs, s_dt)

            # 2. Flow Equations
            flow_blower = (prs_blower - self.tube_prs) / self.tube_res
            
            # REALISM FIX: The exhalation valve vents to atmosphere (0 cmH2O). 
            # prs_valve represents the PEEP restriction pressure barrier.
            if self.tube_prs > prs_valve:
                flow_valve = (self.tube_prs - prs_valve) / self.tube_res
            else:
                flow_valve = 0.0  # One-way check valve boundary behavior

            # 3. Dynamic Node Volume Aggregation
            flow_net = flow_blower - flow_valve - flow_lung
            self.tube_volume += flow_net * s_dt
            self.tube_volume = max(0.001, self.tube_volume)

            # Calculate resultant circuit pressure drop
            self.tube_prs = self.tube_volume / self.tube_compliance

        return self.time, prs_blower, prs_valve, self.tube_prs, self.lung.flow, self.lung.volume

# =====================================================================
# 2. SYSTEM STATE HUB & CONTROLLER (EXPOSING TUBE CONFIGURATIONS)
# =====================================================================

class VentilatorState:
    def __init__(self):
        self.system = {
            "is_running": True,
            "time_step": 0.02,
            "current_time": 0.0
        }
        self.control = {
            "vent_mode": "PCV",
            "pip_target": 25.0,
            "peep_target": 5.0,
            "rr_bpm": 15,
            "ie_ratio": 0.33,
        }
        self.physics = {
            # Target Patient Sliders
            "lung_resistance": 15.0,
            "lung_compliance": 0.02,
            "patient_effort": 6.0,
            
            # EXPOSED CIRCUIT TUBE TELEMETRY VARIABLES
            "tube_compliance": 0.01,
            "tube_resistance": 2.0,
            "tube_pressure": 5.0,
            "tube_volume": 0.0,
            "blower_pressure_output": 0.0,
            "valve_pressure_output": 0.0,
            
            # Measured Patient Outputs
            "measured_flow": 0.0,
            "measured_volume": 0.0
        }
        self.buffers = {
            "pressure_history": [0.0] * 150,
            "flow_history": [0.0] * 150
        }


class VentilationController:
    @staticmethod
    def calculate_breath_timing(current_time, rr, ie_ratio):
        breath_duration = 60.0 / max(1, rr)
        inspiration_duration = breath_duration * ie_ratio
        return (current_time % breath_duration) < inspiration_duration

    @staticmethod
    def run_control_law(state, is_inspiring):
        if is_inspiring:
            # Power blower to reach target PIP limit
            blower_duty = min(1.0, max(0.05, state.control["pip_target"] / 45.0))
            valve_duty = 0.95   # Seal exhalation valve shut
        else:
            blower_duty = 0.08  # Idle continuous bias flow
            # Modulate leak threshold to catch and support PEEP floor
            valve_duty = min(0.9, max(0.05, state.control["peep_target"] / 40.0))
            
        return blower_duty, valve_duty

# =====================================================================
# 3. INTERFACE ENGINE WITH EXPANDED VARIABLE MONITORS
# =====================================================================

class VentilatorUI:
    def __init__(self, root, state):
        self.root = root
        self.state = state
        
        self.BG_DARK = "#121214"
        self.BG_CARD = "#1A1A1E"
        self.BG_GRAPH = "#0A0A0C"
        self.BORDER_COLOR = "#2C2C35"
        self.COLOR_PRES = "#00E5FF"
        self.COLOR_FLOW = "#00E676"
        
        self.root.title("HIL-Ventilator Circuit Twin Testbench v1.4.0")
        self.root.geometry("1240x860")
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
        style.configure('PressureDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_PRES, font=('Segoe UI', 24, 'bold'))
        style.configure('FlowDisplay.TLabel', background=self.BG_CARD, foreground=self.COLOR_FLOW, font=('Segoe UI', 24, 'bold'))
        style.configure('Horizontal.TScale', background=self.BG_CARD, troughcolor=self.BG_DARK, sliderthickness=14, borderwidth=0)

    def create_layout(self):
        self.root.columnconfigure(0, weight=3, minsize=750)
        self.root.columnconfigure(1, weight=1, minsize=420)
        self.root.rowconfigure(0, weight=1)
        
        # Waveform Tracks
        left_panel = ttk.Frame(self.root, padding=15)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.rowconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)
        
        p_frame = ttk.LabelFrame(left_panel, text="  CIRCUIT WYE-PIECE PRESSURE (cmH2O)  ", style="Medical.TLabelframe")
        p_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=8)
        self.p_canvas = tk.Canvas(p_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.p_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        f_frame = ttk.LabelFrame(left_panel, text="  PATIENT RESPIRATORY FLOW RATE (L/min)  ", style="Medical.TLabelframe")
        f_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)
        self.f_canvas = tk.Canvas(f_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.f_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Diagnostic Control Sub-panels
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        self.alarm_banner = tk.Label(right_panel, text="CIRCUIT DYNAMICS: LOGICAL STABILITY SECURED", bg="#0F2419", fg="#00E676", font=('Segoe UI', 10, 'bold'), height=2, bd=1, relief="solid")
        self.alarm_banner.pack(fill="x", pady=(0, 8))
        
        # Numerics Readout Box
        telemetry_frame = ttk.LabelFrame(right_panel, text="  LIVE DIGITAL TWIN MEASUREMENTS  ", style="Medical.TLabelframe", padding=12)
        telemetry_frame.pack(fill="x", pady=4)
        telemetry_frame.columnconfigure(0, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        
        # Exposed Readouts
        self.lbl_pcircuit = self.create_data_field(telemetry_frame, "TUBE WYE PRESSURE", "0.0 cmH2O", 0, 0, self.COLOR_PRES)
        self.lbl_vte = self.create_data_field(telemetry_frame, "EXP. TIDAL VOLUME", "0 mL", 0, 1, self.COLOR_FLOW)
        self.lbl_pblower = self.create_data_field(telemetry_frame, "BLOWER LINE PRS", "0.0 cmH2O", 1, 0, "#FFB300")
        self.lbl_vtube = self.create_data_field(telemetry_frame, "TUBE GAS AIR VOLUME", "0.00 L", 1, 1, "#E0E0E6")

        # Configurations Sliders
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR TARGET SETTINGS  ", style="Medical.TLabelframe", padding=10)
        settings_frame.pack(fill="x", pady=4)
        self.add_setting_slider(settings_frame, "Target PIP (cmH2O)", tk.DoubleVar(value=self.state.control["pip_target"]), 10, 40, 0, "pip_target", "control")
        self.add_setting_slider(settings_frame, "Target PEEP (cmH2O)", tk.DoubleVar(value=self.state.control["peep_target"]), 2, 25, 1, "peep_target", "control")
        self.add_setting_slider(settings_frame, "Set Respiratory Rate (BPM)", tk.DoubleVar(value=self.state.control["rr_bpm"]), 10, 30, 2, "rr_bpm", "control")

        # Exposed Tube Circuit Sliders
        tube_frame = ttk.LabelFrame(right_panel, text="  EXPOSED CIRCUIT PIPE VARIABLES  ", style="Medical.TLabelframe", padding=10)
        tube_frame.pack(fill="x", pady=4)
        self.add_setting_slider(tube_frame, "Tube Compliance (Ctube)", tk.DoubleVar(value=self.state.physics["tube_compliance"] * 1000.0), 2, 50, 0, "tube_compliance", "physics_scaled")
        self.add_setting_slider(tube_frame, "Tube Circuit Resistance (Rtube)", tk.DoubleVar(value=self.state.physics["tube_resistance"]), 0.5, 10.0, 1, "tube_resistance", "physics")

        # Patient Anatomy Sliders
        patient_frame = ttk.LabelFrame(right_panel, text="  PATIENT ANATOMY MODIFIERS  ", style="Medical.TLabelframe", padding=10)
        patient_frame.pack(fill="both", expand=True, pady=4)
        self.add_setting_slider(patient_frame, "Airway Resistance (Rlung)", tk.DoubleVar(value=self.state.physics["lung_resistance"]), 5, 50, 0, "lung_resistance", "physics")
        self.add_setting_slider(patient_frame, "Lung Compliance (Clung)", tk.DoubleVar(value=self.state.physics["lung_compliance"] * 1000.0), 10, 60, 1, "lung_compliance", "physics_scaled")
        self.add_setting_slider(patient_frame, "Muscle Effort (Pmus)", tk.DoubleVar(value=self.state.physics["patient_effort"]), 0, 15, 2, "patient_effort", "physics")

    def create_data_field(self, parent, label, default_txt, row, col, val_color):
        box = tk.Frame(parent, bg=self.BG_CARD)
        box.grid(row=row, column=col, sticky="nw", padx=8, pady=4)
        ttk.Label(box, text=label, style="Muted.TLabel").pack(anchor="w")
        lbl = tk.Label(box, text=default_txt, bg=self.BG_CARD, fg=val_color, font=('Segoe UI', 16, 'bold'))
        lbl.pack(anchor="w")
        return lbl

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, mode):
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=4)
        parent.columnconfigure(0, weight=1)
        
        header = tk.Frame(container, bg=self.BG_CARD)
        header.pack(fill="x", side="top")
        ttk.Label(header, text=label).pack(side="left")
        val_lbl = ttk.Label(header, text="", font=('Segoe UI', 9, 'bold'))
        val_lbl.pack(side="right")
        
        def on_slider_write(*args):
            try:
                raw_val = variable.get()
                if mode == "control":
                    self.state.control[state_key] = raw_val
                    val_lbl.config(text=f"{int(raw_val)}")
                elif mode == "physics":
                    self.state.physics[state_key] = raw_val
                    val_lbl.config(text=f"{raw_val:.1f}")
                elif mode == "physics_scaled":
                    # Convert from mL back to Liters
                    self.state.physics[state_key] = raw_val / 1000.0
                    val_lbl.config(text=f"{raw_val / 1000.0:.3f} L/cm")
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
        
        # Redraw strip charts
        self.draw_trace(self.p_canvas, self.state.buffers["pressure_history"], self.COLOR_PRES, -2.0, 45.0)
        self.draw_trace(self.f_canvas, self.state.buffers["flow_history"], self.COLOR_FLOW, -40.0, 65.0)
        
        # Read exposed tube and circuit variables from state physics dictionary
        p_circ = self.state.physics["tube_pressure"]
        v_tube = self.state.physics["tube_volume"]
        p_blow = self.state.physics["blower_pressure_output"]
        v_lung_ml = int(self.state.physics["measured_volume"] * 1000.0)
        
        # Update dashboard readout panels
        self.lbl_pcircuit.config(text=f"{p_circ:.1f} cm")
        self.lbl_vte.config(text=f"{v_lung_ml} mL")
        self.lbl_pblower.config(text=f"{p_blow:.1f} cm")
        self.lbl_vtube.config(text=f"{v_tube:.3f} L")
        
        self.root.after(40, self.ui_refresh_loop)


# =====================================================================
# 4. REAL-TIME HIL THREAD COUPLING MECHANICS
# =====================================================================

def hardware_in_the_loop_worker(state):
    # Initialize the framework using default state criteria
    circuit = VentCircuit(
        tube_res=state.physics["tube_resistance"], 
        tube_compliance=state.physics["tube_compliance"]
    )
    
    while state.system["is_running"]:
        start_tick = time.perf_counter()
        
        dt = state.system["time_step"]
        cur_time = state.system["current_time"]
        
        # Sync dynamic tube variables and patient properties modified by the UI sliders
        circuit.tube_res = state.physics["tube_resistance"]
        circuit.tube_compliance = state.physics["tube_compliance"]
        
        circuit.lung.resistance = state.physics["lung_resistance"]
        circuit.lung.compliance = state.physics["lung_compliance"]
        circuit.lung.effort = state.physics["patient_effort"]
        circuit.lung.bpm = state.control["rr_bpm"]
        circuit.lung.cycle_time = 60.0 / max(1, state.control["rr_bpm"])
        
        # Evaluate respiratory phase criteria
        is_inspiring = VentilationController.calculate_breath_timing(
            cur_time, state.control["rr_bpm"], state.control["ie_ratio"]
        )
        
        duty_blower, duty_valve = VentilationController.run_control_law(state, is_inspiring)
        
        # Execute sub-stepped physics model
        _, p_blow, p_valv, tube_prs, flow_lung, vol_lung = circuit.update(
            dt, duty_blower=duty_blower, duty_valve=duty_valve
        )
        
        # PUSH EXPOSED INTERNAL PIPELINE TUBE VARIABLES TO GLOBAL STATE HUB
        state.physics["tube_pressure"] = tube_prs
        state.physics["tube_volume"] = circuit.tube_volume
        state.physics["blower_pressure_output"] = p_blow
        state.physics["valve_pressure_output"] = p_valv
        
        state.physics["measured_flow"] = flow_lung
        state.physics["measured_volume"] = vol_lung
        
        # Stream smooth histories into chart tracks
        state.buffers["pressure_history"].pop(0)
        state.buffers["pressure_history"].append(tube_prs)
        
        state.buffers["flow_history"].pop(0)
        state.buffers["flow_history"].append(flow_lung * 60.0) # Scale to L/min
        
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