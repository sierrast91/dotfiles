import tkinter as tk
from tkinter import ttk
import random
import threading
import time

class VentilatorTestbench:
    def __init__(self, root):
        self.root = root
        self.root.title("ICU Ventilator Digital Twin & Control Testbench")
        self.root.geometry("1180x820")
        
        # =====================================================================
        # RULE 1: THE CENTRALIZED MEMORY HUB (State Dictionary)
        # =====================================================================
        self.state = {
            "control": {
                "pip_target": 20.0,       # cmH2O
                "peep_target": 5.0,       # cmH2O
                "rr_bpm": 15,             # Respiratory Rate
                "ie_ratio": 0.5           # Inspiration percentage of cycle
            },
            "physics": {
                "measured_pressure": 0.0, # Real-time circuit pressure
                "measured_flow": 0.0,     # Liters per second
                "measured_volume": 0.0,   # Liters in lung
                "lung_resistance": 15.0,  # R: cmH2O / L / s
                "lung_compliance": 0.02   # C: L / cmH2O
            },
            "buffers": {
                "pressure_history": [0.0] * 150,
                "flow_history": [0.0] * 150
            },
            "system": {
                "is_running": True,
                "time_step": 0.04,        # Fixed delta time (40ms dt)
                "current_time": 0.0
            }
        }
        
        # --- UI DESIGN PALETTE ---
        self.BG_MAIN = "#12181F"         
        self.BG_CARD = "#1A212A"         
        self.BG_GRAPH = "#0D1117"        
        self.TEXT_PRIMARY = "#E6ECF2"    
        self.TEXT_MUTED = "#8E9AA8"      
        self.COLOR_PRESSURE = "#00E5FF"  
        self.COLOR_FLOW = "#00E676"      
        self.BORDER_COLOR = "#2C3745"    
        
        self.root.configure(bg=self.BG_MAIN)
        
        # Thread-safe Tkinter interface monitoring variables
        self.set_pip = tk.DoubleVar(value=self.state["control"]["pip_target"])
        self.set_peep = tk.DoubleVar(value=self.state["control"]["peep_target"])
        self.set_rr = tk.IntVar(value=self.state["control"]["rr_bpm"])
        
        self.setup_styles()
        self.create_layout()
        
        # =====================================================================
        # RULE 2: HIGH-PRECISION TIMING ISOLATION (Background Thread)
        # =====================================================================
        self.physics_thread = threading.Thread(target=self.physics_loop, daemon=True)
        self.physics_thread.start()
        
        # Launch dedicated frame refreshing loop on main thread
        self.ui_refresh_loop()
        
        # Handle graceful hardware thread shutdown on closure
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background=self.BG_MAIN, foreground=self.TEXT_PRIMARY)
        style.configure('TFrame', background=self.BG_MAIN)
        style.configure('Medical.TLabelframe', background=self.BG_CARD, foreground=self.TEXT_MUTED, borderwidth=1, relief="solid", bordercolor=self.BORDER_COLOR)
        style.configure('Medical.TLabelframe.Label', background=self.BG_CARD, foreground=self.TEXT_PRIMARY, font=('Segoe UI', 10, 'bold'))
        style.configure('TLabel', background=self.BG_CARD, foreground=self.TEXT_PRIMARY, font=('Segoe UI', 10))
        style.configure('Muted.TLabel', background=self.BG_CARD, foreground=self.TEXT_MUTED, font=('Segoe UI', 9))
        style.configure('PressureDisplay.TLabel', font=('Segoe UI', 28, 'bold'), foreground=self.COLOR_PRESSURE, background=self.BG_CARD)
        style.configure('FlowDisplay.TLabel', font=('Segoe UI', 28, 'bold'), foreground=self.COLOR_FLOW, background=self.BG_CARD)
        style.configure('Horizontal.TScale', background=self.BG_CARD, troughcolor=self.BG_MAIN, sliderthickness=14, borderwidth=0)

    def create_layout(self):
        """ Visual Component Setup (Upgraded for Phase 5 Patient Profiles) """
        self.root.columnconfigure(0, weight=3, minsize=750)
        self.root.columnconfigure(1, weight=1, minsize=380)
        self.root.rowconfigure(0, weight=1)
        
        # --- LEFT PANEL: GRAPH CAVASES ---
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
        
        # --- RIGHT PANEL: TELEMETRY & CONTROLS ---
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        # Live Telemetry Boxes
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
        
        # Ventilator Settings
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR PARAMETERS  ", style="Medical.TLabelframe", padding=12)
        settings_frame.pack(fill="x", pady=4)
        
        self.add_setting_slider(settings_frame, "Target PIP Limit (cmH2O)", self.set_pip, 10, 40, 0, "pip_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Target PEEP Floor (cmH2O)", self.set_peep, 0, 20, 1, "peep_target", is_physics=False)
        self.add_setting_slider(settings_frame, "Respiratory Rate (BPM)", self.set_rr, 10, 35, 2, "rr_bpm", is_physics=False)

        # --- PHASE 5: PATIENT ANATOMY MODIFIERS ---
        patient_frame = ttk.LabelFrame(right_panel, text="  PATIENT ANATOMICAL TWIN (DISEASE SIM)  ", style="Medical.TLabelframe", padding=12)
        patient_frame.pack(fill="both", expand=True, pady=8)
        
        # Set up standard double variables tied to the core physics dictionary values
        self.set_res = tk.DoubleVar(value=self.state["physics"]["lung_resistance"])
        self.set_comp = tk.DoubleVar(value=self.state["physics"]["lung_compliance"])
        
        self.add_setting_slider(patient_frame, "Airway Resistance (R: Friction)", self.set_res, 5, 80, 0, "lung_resistance", is_physics=True)
        self.add_setting_slider(patient_frame, "Lung Compliance (C: Elasticity)", self.set_comp, 0.005, 0.05, 1, "lung_compliance", is_physics=True)

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key, is_physics=False):
        """ Dynamic routing controller linking user interactions instantly to the data core """
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=8)
        parent.columnconfigure(0, weight=1)
        
        header_frame = tk.Frame(container, bg=self.BG_CARD)
        header_frame.pack(fill="x", side="top", pady=(0, 2))
        
        ttk.Label(header_frame, text=label).pack(side="left")
        val_lbl = ttk.Label(header_frame, text=f"{variable.get()}", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        def update_val_label(*args):
            try:
                val = variable.get()
                # Dynamically route memory address placement based on scope flag
                target_dict = "physics" if is_physics else "control"
                self.state[target_dict][state_key] = val
                
                if val >= 1.0:
                    val_lbl.config(text=f"{val:.1f}" if isinstance(val, float) and not val.is_integer() else f"{int(val)}")
                else:
                    val_lbl.config(text=f"{val:.3f}") # High precision representation for small compliance decimal values
            except tk.TclError:
                pass
                
        variable.trace_add("write", update_val_label)
        slider = ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale")
        slider.pack(fill="x", side="bottom")

    def physics_loop(self):
        """
        PHASE 4.2: TUNED CLOSED-LOOP CONTROLLER
        Calibrated to eliminate high-frequency plateau jittering.
        """
        # --- TUNED Embedded Controller Variables ---
        kp = 0.2           # Reduced from 1.8 to prevent violent over-corrections
        ki = 0.9           # Increased from 0.6 to smoothly and quickly pull pressure to target
        kd = 0.0           # Set to 0.0 to eliminate high-frequency derivative jitter/chatter
        
        integral_error = 0.0
        last_error = 0.0
        
        while self.state["system"]["is_running"]:
            start_tick = time.perf_counter()
            
            # 1. Pull system metrics from Single Source of Truth
            dt = self.state["system"]["time_step"]
            R = self.state["physics"]["lung_resistance"]
            C = self.state["physics"]["lung_compliance"]
            vol = self.state["physics"]["measured_volume"]
            pres = self.state["physics"]["measured_pressure"] 
            
            rr = self.state["control"]["rr_bpm"]
            ie = self.state["control"]["ie_ratio"]
            pip = self.state["control"]["pip_target"]
            peep = self.state["control"]["peep_target"]
            
            # 2. Timing Engine Cycle Evaluation
            breath_duration = 60.0 / max(1, rr)
            inspiration_duration = breath_duration * ie
            cycle_time = self.state["system"]["current_time"] % breath_duration
            is_inspiring = cycle_time < inspiration_duration
            
            # 3. Define Command Targets
            if is_inspiring:
                target_pressure = pip
            else:
                target_pressure = peep

            # 4. DISCRETE PID ENGINE (Tuned with Anti-Windup)
            error = target_pressure - pres
            
            if is_inspiring:
                integral_error += error * dt
                # Strict saturation clamp to avoid pressure overshoots
                integral_error = max(-5.0, min(integral_error, 10.0))
            else:
                integral_error = 0.0 
                
            derivative_error = (error - last_error) / dt
            last_error = error
            
            # Compute control effort with our smoothed parameters
            control_effort = (kp * error) + (ki * integral_error) + (kd * derivative_error)
            blower_pressure_command = max(0.0, min(control_effort, 60.0))
            
            # 5. Biological Twin Calculations
            elastic_recoil_pressure = vol / C
            
            # 6. Fluid Dynamics Interconnection
            if is_inspiring:
                flow_liters_per_second = (blower_pressure_command - elastic_recoil_pressure) / R
            else:
                flow_liters_per_second = (peep - elastic_recoil_pressure) / R
            
            vol += flow_liters_per_second * dt
            vol = max(0.0, vol) 
            
            # Remove raw sensor noise from baseline calculation to evaluate loop purity
            pres = (flow_liters_per_second * R) + elastic_recoil_pressure
            
            # 7. Thread-Safe Transaction Write-Back
            self.state["physics"]["measured_volume"] = vol
            self.state["physics"]["measured_flow"] = flow_liters_per_second
            self.state["physics"]["measured_pressure"] = pres
            
            # Push clean data to graph plotting pipelines
            self.state["buffers"]["pressure_history"].pop(0)
            self.state["buffers"]["pressure_history"].append(pres)
            
            self.state["buffers"]["flow_history"].pop(0)
            self.state["buffers"]["flow_history"].append(flow_liters_per_second * 60.0)
            
            self.state["system"]["current_time"] += dt
            
            execution_overhead = time.perf_counter() - start_tick
            time.sleep(max(0.001, dt - execution_overhead))

    def ui_refresh_loop(self):
        """ Handles rendering execution only """
        if not self.state["system"]["is_running"]:
            return
            
        self.draw_graphs()
        p_hist = self.state["buffers"]["pressure_history"]
        self.lbl_pip.config(text=f"{max(p_hist[-40:]):.1f}")
        self.lbl_peep.config(text=f"{max(0.0, min(p_hist)):.1f}")
        
        self.root.after(50, self.ui_refresh_loop)

    def draw_graphs(self):
        for canvas, history, color, y_max in [
            (self.p_canvas, self.state["buffers"]["pressure_history"], self.COLOR_PRESSURE, 45), 
            (self.f_canvas, self.state["buffers"]["flow_history"], self.COLOR_FLOW, 60)
        ]:
            canvas.delete("all")
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w < 10 or h < 10: continue
            
            zero_y = h / 2 if min(history) < -1 else h - 25
            for grid_y in range(int(h/6), h, int(h/6)):
                canvas.create_line(0, grid_y, w, grid_y, fill="#161D26", width=1)
                
            if min(history) < -1:
                canvas.create_line(0, zero_y, w, zero_y, fill="#232E3C", dash=(2, 4))
                
            points = []
            dx = w / (len(history) - 1)
            for i, val in enumerate(history):
                x = i * dx
                if min(history) < -1: 
                    y = zero_y - (val / y_max) * (h / 2.3)
                else:                 
                    y = h - 25 - (val / y_max) * (h - 50)
                points.extend([x, y])
                
            canvas.create_line(points, fill=color, width=2, smooth=True)

    def on_close(self):
        self.state["system"]["is_running"] = False
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = VentilatorTestbench(root)
    root.mainloop()