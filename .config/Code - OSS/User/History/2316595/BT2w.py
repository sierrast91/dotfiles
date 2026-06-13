"""
HIL-Ventilator Digital Twin & Control Testbench
Version: 1.3.0 (Detailed Circuit Architecture)
Architecture: Object-Oriented Shared State Hub with Comprehensive Fluid Dynamics Circuit
"""

import tkinter as tk
from tkinter import ttk
import time
import threading
import math  # Fixes the NameError from the snippet

# =====================================================================
# 1. NEW COMPREHENSIVE CIRCUIT PHYSICS CLASSES (FROM YOUR SNIPPET)
# =====================================================================

class Lung:
    def __init__(self, resistance=15.0, compliance=0.02, bpm=15.0, insp_time=1.33, effort=5.0, is_breathing=True):
        self.resistance = resistance     # cmH2O/(L/s)
        self.compliance = compliance     # L/cmH2O (scaled from mL/cmH2O for consistent units)
        
        self.volume = 0.0                # L
        self.flow = 0.0                  # L/s
        self.pressure = 0.0              # cmH2O
        self.pmus = 0.0 

        self.bpm = bpm
        self.cycle_time = 60.0 / bpm
        self.insp_time = insp_time
        self.effort = effort
        self.time = 0.0
        self.is_breathing = is_breathing
        self.p_in = 0.0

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
        pmus = self._pmus_calc()

        # Elastic recoil pressure minus active respiratory muscle contraction pressure
        self.p_in = (self.volume / max(0.001, self.compliance)) - pmus
        
        # Flow depends on pressure differential across airway resistance
        self.flow = (p_out - self.p_in) / self.resistance # L/s
        self.volume += self.flow * dt                     # L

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
        # Simulate blower spin-up delay inertia using first-order lag
        self.p_out += (p_target - self.p_out) * (dt / self.tau)
        return self.p_out


class Valve:
    def __init__(self, pmax=45.0, tau=0.08):
        self.pmax = pmax
        self.tau = tau
        self.p_out = 0.0

    def update(self, duty, dt):
        p_target = duty * self.pmax
        # Simulate exhalation valve linear solenoid speed response
        self.p_out += (p_target - self.p_out) * (dt / self.tau)
        return self.p_out


class VentCircuit:
    def __init__(self, tube_res=2.0, tube_compliance=0.005):
        self.lung = Lung()
        self.blower = Blower()
        self.valve = Valve()

        self.tube_res = tube_res
        self.tube_compliance = tube_compliance
        self.tube_volume = 0.0
        self.tube_prs = 0.0
        self.time = 0.0

    def update(self, dt, duty_blower=0.2, duty_valve=0.0):
        self.time += dt
        
        # 1. Update component active outputs
        prs_blower = self.blower.update(duty_blower, dt)
        prs_valve = self.valve.update(duty_valve, dt)
        prs_lung, flow_lung, volume_lung = self.lung.update(self.tube_prs, dt)

        # 2. Derive net internal pipeline dynamic flows
        flow_blower = (prs_blower - self.tube_prs) / self.tube_res
        flow_valve = (self.tube_prs - prs_valve) / self.tube_res

        flow_net = flow_blower - flow_valve - flow_lung
        self.tube_volume += flow_net * dt
        self.tube_volume = max(0.0, self.tube_volume)

        # 3. Derive total patient circuit branch wye-piece pressure drop
        self.tube_prs = self.tube_volume / self.tube_compliance

        return self.time, prs_blower, prs_valve, self.tube_prs, flow_lung, volume_lung

# =====================================================================
# 2. STATE HUB & CONTROLLER STRUCTURES
# =====================================================================

class VentilatorState:
    """ Central Memory structures coordinating data across UI and Real-Time thread classes """
    def __init__(self):
        self.system = {
            "is_running": True,
            "time_step": 0.02,          # 20ms physics execution window loop pacing
            "current_time": 0.0
        }
        self.control = {
            "vent_mode": "PCV",
            "pip_target": 25.0,
            "peep_target": 5.0,
            "rr_bpm": 15,
            "ie_ratio": 0.33,           # 1:2 inspiration-expiration ratio
        }
        self.physics = {
            "circuit_pressure": 0.0,
            "measured_flow": 0.0,
            "measured_volume": 0.0,
            "lung_resistance": 15.0,
            "lung_compliance": 0.02,    # L/cmH2O
            "patient_effort": 5.0       # pmus max amplitude
        }
        self.buffers = {
            "pressure_history": [0.0] * 150,
            "flow_history": [0.0] * 150
        }


class VentilationController:
    """ Embedded software emulation calculating duty cycles for Blower and Valve """
    @staticmethod
    def calculate_breath_timing(current_time, rr, ie_ratio):
        breath_duration = 60.0 / max(1, rr)
        inspiration_duration = breath_duration * ie_ratio
        cycle_time = current_time % breath_duration
        return cycle_time < inspiration_duration

    @staticmethod
    def run_control_law(state, is_inspiring):
        """
        Calculates output duty signals based on active breath phase.
        PCV Mode Logic:
          - Inspiring: Blower active to hit target PIP, Exhalation Valve clamped shut.
          - Expiring: Blower idles, Exhalation Valve opens to hold PEEP target floor.
        """
        if is_inspiring:
            # Scale target PIP to blower duty factor
            blower_duty = min(1.0, max(0.05, state.control["pip_target"] / 45.0))
            valve_duty = 0.95   # Clamped high (closed)
        else:
            blower_duty = 0.05  # Lower idle speed
            valve_duty = min(0.9, max(0.1, state.control["peep_target"] / 40.0)) # Controlled leak for PEEP
            
        return blower_duty, valve_duty

# =====================================================================
# 3. INTERACTION & GRAPHICAL MONITORING ENGINE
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
        
        self.root.title("HIL-Ventilator Circuit Twin Testbench v1.3.0")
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
        
        # Left Panel Waveform Track Monitors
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
        
        # Right Side Diagnostic Panels
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        self.alarm_banner = tk.Label(right_panel, text="SYSTEM STATUS: LINKED", bg="#0F2419", fg="#00E676", font=('Segoe UI', 11, 'bold'), height=2, bd=1, relief="solid")
        self.alarm_banner.pack(fill="x", pady=(0, 8))
        
        telemetry_frame = ttk.LabelFrame(right_panel, text="  LIVE VENTILATOR REAL-TIME NUMERICS  ", style="Medical.TLabelframe", padding=15)
        telemetry_frame.pack(fill="x", pady=8)
        telemetry_frame.columnconfigure(0, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        
        pip_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        pip_box.grid(row=0, column=0, sticky="nw", padx=5, pady=5)
        ttk.Label(pip_box, text="PEAK PRESSURE", style="Muted.TLabel").pack(anchor="w")
        self.lbl_pip = ttk.Label(pip_box, text="0.0", style="PressureDisplay.TLabel")
        self.lbl_pip.pack(anchor="w")
        
        peep_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        peep_box.grid(row=0, column=1, sticky="nw", padx=5, pady=5)
        ttk.Label(peep_box, text="VTE (EXP. VOLUME)", style="Muted.TLabel").pack(anchor="w")
        self.lbl_vte = ttk.Label(peep_box, text="0", style="FlowDisplay.TLabel")
        self.lbl_vte.pack(anchor="w")
        
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR EMULATOR CONTROL BOARD  ", style="Medical.TLabelframe", padding=12)
        settings_frame.pack(fill="x", pady=4)
        
        self.add_setting_slider(settings_frame, "Target PIP (cmH2O)", tk.DoubleVar(value=self.state.control["pip_target"]), 10, 40, 0, "pip_target", dict_target="control")
        self.add_setting_slider(settings_frame, "Target PEEP (cmH2O)", tk.DoubleVar(value=self.state.control["peep_target"]), 2, 20, 1, "peep_target", dict_target="control")
        self.add_setting_slider(settings_frame, "Set Respiratory Rate (BPM)", tk.DoubleVar(value=self.state.control["rr_bpm"]), 10, 30, 2, "rr_bpm", dict_target="control")

        patient_frame = ttk.LabelFrame(right_panel, text="  PATIENT MECHANICAL COMPLIANCE CIRCUIT  ", style="Medical.TLabelframe", padding=12)
        patient_frame.pack(fill="both", expand=True, pady=8)
        
        self.add_setting_slider(patient_frame, "Airway Resistance (R)", tk.DoubleVar(value=self.state.physics["lung_resistance"]), 5, 50, 0, "lung_resistance", dict_target="physics")
        self.add_setting_slider(patient_frame, "Lung Compliance (C)", tk.DoubleVar(value=self.state.physics["lung_compliance"] * 1000.0), 10, 60, 1, "lung_compliance", dict_target="physics")
        self.add_setting_slider(patient_frame, "Patient Effort Amplitude (Pmus)", tk.DoubleVar(value=self.state.physics["patient_effort"]), 0, 15, 2, "patient_effort", dict_target="physics")

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, dict_target):
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=6)
        parent.columnconfigure(0, weight=1)
        
        header = tk.Frame(container, bg=self.BG_CARD)
        header.pack(fill="x", side="top")
        
        ttk.Label(header, text=label).pack(side="left")
        val_lbl = ttk.Label(header, text="", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        def on_slider_write(*args):
            try:
                raw_val = variable.get()
                target_dict = self.state.physics if dict_target == "physics" else self.state.control
                
                if state_key == "lung_compliance":
                    scaled = raw_val / 1000.0
                    target_dict[state_key] = scaled
                    val_lbl.config(text=f"{scaled:.3f} L/cm")
                else:
                    target_dict[state_key] = raw_val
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
        
        # Display waveforms
        self.draw_trace(self.p_canvas, self.state.buffers["pressure_history"], self.COLOR_PRES, -2.0, 42.0)
        self.draw_trace(self.f_canvas, self.state.buffers["flow_history"], self.COLOR_FLOW, -45.0, 65.0)
        
        # Extract telemetry parameters
        p_hist = self.state.buffers["pressure_history"]
        measured_pip = max(p_hist[-30:])
        
        # Convert volume from Liters to mL for standard patient display metrics
        measured_vte = int(self.state.physics["measured_volume"] * 1000.0)
        
        self.lbl_pip.config(text=f"{measured_pip:.1f}")
        self.lbl_vte.config(text=f"{measured_vte}")
        
        self.root.after(40, self.ui_refresh_loop)


# =====================================================================
# 4. REAL-TIME HARDWARE-IN-THE-LOOP (HIL) BACKGROUND THREAD
# =====================================================================

def hardware_in_the_loop_worker(state):
    """ The HIL Real-Time fluid dynamics loop engine running inside an independent worker thread """
    # Instantiate the updated dynamic circuit matrix model
    circuit = VentCircuit()
    
    while state.system["is_running"]:
        start_tick = time.perf_counter()
        
        dt = state.system["time_step"]
        cur_time = state.system["current_time"]
        
        # 1. Update circuit structural variables using UI sliders configuration settings
        circuit.lung.resistance = state.physics["lung_resistance"]
        circuit.lung.compliance = state.physics["lung_compliance"]
        circuit.lung.effort = state.physics["patient_effort"]
        circuit.lung.bpm = state.control["rr_bpm"]
        circuit.lung.cycle_time = 60.0 / max(1, state.control["rr_bpm"])
        
        # 2. Extract breath logic phase step
        is_inspiring = VentilationController.calculate_breath_timing(
            cur_time, state.control["rr_bpm"], state.control["ie_ratio"]
        )
        
        # 3. Retrieve calculation outputs from the ventilator controller law
        duty_blower, duty_valve = VentilationController.run_control_law(state, is_inspiring)
        
        # 4. Step your detailed fluid mechanics framework forwards
        _, p_blow, p_valv, tube_prs, flow_lung, vol_lung = circuit.update(
            dt, duty_blower=duty_blower, duty_valve=duty_valve
        )
        
        # 5. Pipeline measurements to variables inside the shared system telemetry map
        state.physics["circuit_pressure"] = tube_prs
        state.physics["measured_flow"] = flow_lung
        state.physics["measured_volume"] = vol_lung
        
        # 6. Smooth out tracking waveform window charts
        state.buffers["pressure_history"].pop(0)
        state.buffers["pressure_history"].append(tube_prs)
        
        state.buffers["flow_history"].pop(0)
        # Convert Liter/sec to Liter/minute for standard clinical layout display
        state.buffers["flow_history"].append(flow_lung * 60.0)
        
        state.system["current_time"] += dt
        
        # Precision timer pacing matching model execution constraints
        overhead = time.perf_counter() - start_tick
        time.sleep(max(0.001, dt - overhead))


if __name__ == "__main__":
    # Create single memory repository
    shared_state = VentilatorState()
    
    # Initialize interface engine instance
    main_window = tk.Tk()
    ui_application = VentilatorUI(main_window, shared_state)
    
    # Boot the dedicated background HIL computing thread loop 
    hil_simulation_thread = threading.Thread(target=hardware_in_the_loop_worker, args=(shared_state,), daemon=True)
    hil_simulation_thread.start()
    
    main_window.mainloop()