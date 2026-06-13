import tkinter as tk
from tkinter import ttk
import math
import random

class VentilatorTestbench:
    def __init__(self, root):
        self.root = root
        self.root.title("ICU Ventilator Digital Twin & Control Testbench")
        self.root.geometry("1180x820")
        
        # --- PROFESSIONAL MEDICAL THEME PALETTE ---
        self.BG_MAIN = "#12181F"         # Deep clinical slate backdrop
        self.BG_CARD = "#1A212A"         # Module frame background
        self.BG_GRAPH = "#0D1117"        # High-contrast medical screen black
        self.TEXT_PRIMARY = "#E6ECF2"    # Soft anti-glare primary text
        self.TEXT_MUTED = "#8E9AA8"      # Secondary readouts / units
        self.COLOR_PRESSURE = "#00E5FF"  # Clinical Cyan
        self.COLOR_FLOW = "#00E676"      # Surgical Emerald
        self.BORDER_COLOR = "#2C3745"    # Subtle structural framing
        
        self.root.configure(bg=self.BG_MAIN)
        
        # --- SIMULATION STATE VARIABLES ---
        self.time_step = 0.04  # 40ms per tick (~25 FPS) [cite: 18]
        self.current_time = 0.0
        
        # Ventilator Settings
        self.set_pip = tk.DoubleVar(value=20.0)     # Peak Inspiratory Pressure (cmH2O)
        self.set_peep = tk.DoubleVar(value=5.0)     # Positive End-Expiratory Pressure (cmH2O)
        self.set_rr = tk.IntVar(value=15)           # Respiratory Rate (breaths/min)
        self.set_ie = tk.DoubleVar(value=0.5)       # I:E Ratio (1:2)
        
        # Patient Lung Physics Parameters
        self.lung_resistance = 15.0  # R (cmH2O / L / s) [cite: 6]
        self.lung_compliance = 0.02  # C (L / cmH2O) [cite: 6]
        
        # Controller (PID) Gains [cite: 9]
        self.kp = 1.5
        self.ki = 0.5
        self.integral_error = 0.0
        
        # Live Dynamic Values
        self.measured_pressure = 0.0
        self.measured_flow = 0.0
        self.measured_volume = 0.0
        
        # Data Buffers for Graphing [cite: 11]
        self.history_length = 150
        self.pressure_history = [0.0] * self.history_length
        self.flow_history = [0.0] * self.history_length
        
        # Initialize UI & Simulation Loop
        self.setup_styles()
        self.create_layout()
        self.update_simulation() [cite: 20]

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Globally overwrite widget styles to strip away native OS / arcade looks
        style.configure('.', background=self.BG_MAIN, foreground=self.TEXT_PRIMARY)
        style.configure('TFrame', background=self.BG_MAIN)
        
        # Clinical Control Panel Frame
        style.configure('Medical.TLabelframe', 
                        background=self.BG_CARD, 
                        foreground=self.TEXT_MUTED, 
                        borderwidth=1, 
                        relief="solid",
                        bordercolor=self.BORDER_COLOR)
        style.configure('Medical.TLabelframe.Label', 
                        background=self.BG_CARD, 
                        foreground=self.TEXT_PRIMARY, 
                        font=('Segoe UI', 10, 'bold'))
        
        style.configure('TLabel', background=self.BG_CARD, foreground=self.TEXT_PRIMARY, font=('Segoe UI', 10))
        style.configure('Muted.TLabel', background=self.BG_CARD, foreground=self.TEXT_MUTED, font=('Segoe UI', 9))
        
        # Precise Digital Vital Font Layouts
        style.configure('PressureDisplay.TLabel', font=('Segoe UI', 28, 'bold'), foreground=self.COLOR_PRESSURE, background=self.BG_CARD)
        style.configure('FlowDisplay.TLabel', font=('Segoe UI', 28, 'bold'), foreground=self.COLOR_FLOW, background=self.BG_CARD)
        
        # Flat Modern Customization for TScale (Sliders)
        style.configure('Horizontal.TScale', 
                        background=self.BG_CARD, 
                        troughcolor=self.BG_MAIN, 
                        sliderthickness=14, 
                        borderwidth=0)

    def create_layout(self):
        # Configure layout weights for responsive stretching
        self.root.columnconfigure(0, weight=3, minsize=750) # Monitors Frame
        self.root.columnconfigure(1, weight=1, minsize=380) # Controls Sidebar
        self.root.rowconfigure(0, weight=1)
        
        # ==========================================
        # LEFT PANEL: CLINICAL WAVEFORM MONITORS [cite: 11]
        # ==========================================
        left_panel = ttk.Frame(self.root, padding=15)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.rowconfigure(0, weight=1)
        left_panel.rowconfigure(1, weight=1)
        left_panel.columnconfigure(0, weight=1)
        
        # Pressure Monitor Layout [cite: 11]
        p_frame = ttk.LabelFrame(left_panel, text="  AIRWAY PRESSURE (cmH2O)  ", style="Medical.TLabelframe")
        p_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=8)
        self.p_canvas = tk.Canvas(p_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.p_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Flow Monitor Layout [cite: 12]
        f_frame = ttk.LabelFrame(left_panel, text="  AIRWAY FLOW RATE (L/min)  ", style="Medical.TLabelframe")
        f_frame.grid(row=1, column=0, sticky="nsew", padx=5, pady=8)
        self.f_canvas = tk.Canvas(f_frame, bg=self.BG_GRAPH, highlightthickness=1, highlightbackground=self.BORDER_COLOR)
        self.f_canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        # ==========================================
        # RIGHT PANEL: CONTROL & NUMERIC TELEMETRY
        # ==========================================
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
        # Real-time Numerical Telemetry Box
        telemetry_frame = ttk.LabelFrame(right_panel, text="  LIVE NUMERICS  ", style="Medical.TLabelframe", padding=15)
        telemetry_frame.pack(fill="x", pady=8)
        telemetry_frame.columnconfigure(0, weight=1)
        telemetry_frame.columnconfigure(1, weight=1)
        
        # PIP Numerical Output Box
        pip_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        pip_box.grid(row=0, column=0, sticky="nw", padx=5, pady=5)
        ttk.Label(pip_box, text="PIP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_pip = ttk.Label(pip_box, text="0.0", style="PressureDisplay.TLabel")
        self.lbl_pip.pack(anchor="w")
        ttk.Label(pip_box, text="cmH2O", style="Muted.TLabel").pack(anchor="w")
        
        # PEEP Numerical Output Box
        peep_box = tk.Frame(telemetry_frame, bg=self.BG_CARD)
        peep_box.grid(row=0, column=1, sticky="nw", padx=5, pady=5)
        ttk.Label(peep_box, text="PEEP", style="Muted.TLabel").pack(anchor="w")
        self.lbl_peep = ttk.Label(peep_box, text="0.0", style="FlowDisplay.TLabel")
        self.lbl_peep.pack(anchor="w")
        ttk.Label(peep_box, text="cmH2O", style="Muted.TLabel").pack(anchor="w")
        
        # Control Settings Box
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATION VENTILATOR PARAMETERS  ", style="Medical.TLabelframe", padding=15)
        settings_frame.pack(fill="both", expand=True, pady=8)
        
        # Parameter Tuning Sliders
        self.add_setting_slider(settings_frame, "Target PIP Limit (cmH2O)", self.set_pip, 10, 40, 0)
        self.add_setting_slider(settings_frame, "Target PEEP Floor (cmH2O)", self.set_peep, 0, 20, 1)
        self.add_setting_slider(settings_frame, "Respiratory Rate (BPM)", self.set_rr, 10, 35, 2)

    def add_setting_slider(self, parent, label, variable, from_, to, row):
        # Create a clean, aligned modular container for each setting slider
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=12)
        parent.columnconfigure(0, weight=1)
        
        header_frame = tk.Frame(container, bg=self.BG_CARD)
        header_frame.pack(fill="x", side="top", pady=(0, 4))
        
        ttk.Label(header_frame, text=label).pack(side="left")
        
        # Dynamically display value reading next to the slider label
        val_lbl = ttk.Label(header_frame, text=f"{variable.get()}", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        # Trace updates to immediately reflect slider values numerically
        def update_val_label(*args):
            if isinstance(variable.get(), int) or variable.get().is_integer():
                val_lbl.config(text=f"{int(variable.get())}")
            else:
                val_lbl.config(text=f"{variable.get():.1f}")
                
        variable.trace_add("write", update_val_label)
        
        slider = ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale")
        slider.pack(fill="x", side="bottom")

    def update_simulation(self): [cite: 20]
        """ Core Respiratory Engine Execution Tick """
        # Timing Engine
        breath_duration = 60.0 / self.set_rr.get()
        inspiration_duration = breath_duration * self.set_ie.get()
        
        cycle_time = self.current_time % breath_duration
        is_inspiring = cycle_time < inspiration_duration
        
        # Driving Pressure Target Profiles
        if is_inspiring:
            target_pressure = self.set_peep.get() + (self.set_pip.get() - self.set_peep.get()) * (cycle_time / inspiration_duration)
        else:
            target_pressure = self.set_peep.get()

        # Closed-Loop Feedback Simulation Engine (Discrete PID) [cite: 9, 15]
        error = target_pressure - self.measured_pressure
        self.integral_error += error * self.time_step
        control_effort = (self.kp * error) + (self.ki * self.integral_error)
        control_effort = max(0, min(control_effort, 65))
        
        # Physiological Digital Twin Equations (Lung Compliance and Circuit Resistance Model) [cite: 6, 18]
        elastic_recoil = self.measured_volume / self.lung_compliance
        
        if is_inspiring:
            driving_pressure = control_effort
            self.measured_flow = (driving_pressure - elastic_recoil) / self.lung_resistance
        else:
            self.measured_flow = (elastic_recoil - self.set_peep.get()) / self.lung_resistance * -1.3
            self.integral_error = 0.0
            
        # Numerical Integrations 
        self.measured_volume += (self.measured_flow * self.time_step)
        self.measured_volume = max(0.0, self.measured_volume)
        
        self.measured_pressure = elastic_recoil + (self.measured_flow * self.lung_resistance)
        self.measured_pressure += random.uniform(-0.08, 0.08) # Muted sensor noise floor
        
        # Buffer History Management
        self.pressure_history.pop(0)
        self.pressure_history.append(self.measured_pressure)
        
        self.flow_history.pop(0)
        self.flow_history.append(self.measured_flow * 60.0)
        
        # Visual Render Steps [cite: 21]
        self.draw_graphs()
        
        # Display dynamic physiological maxima/minima
        self.lbl_pip.config(text=f"{max(self.pressure_history[-40:]):.1f}")
        self.lbl_peep.config(text=f"{max(0.0, min(self.pressure_history)):.1f}")
        
        self.current_time += self.time_step
        self.root.after(int(self.time_step * 1000), self.update_simulation) [cite: 20]

    def draw_graphs(self): [cite: 21]
        """ Draws smooth vector medical waveforms onto standard Tkinter canvases """ [cite: 21]
        for canvas, history, color, y_max in [
            (self.p_canvas, self.pressure_history, self.COLOR_PRESSURE, 45), 
            (self.f_canvas, self.flow_history, self.COLOR_FLOW, 60)
        ]:
            canvas.delete("all")
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w < 10 or h < 10: continue
            
            # Clinical Grid Overlay
            zero_y = h / 2 if min(history) < -1 else h - 25
            
            # Subtle Horizontal Grid lines
            for grid_y in range(int(h/6), h, int(h/6)):
                canvas.create_line(0, grid_y, w, grid_y, fill="#161D26", width=1)
                
            if min(history) < -1:
                canvas.create_line(0, zero_y, w, zero_y, fill="#232E3C", dash=(2, 4))
                
            points = []
            dx = w / (self.history_length - 1)
            
            for i, val in enumerate(history):
                x = i * dx
                if min(history) < -1: 
                    y = zero_y - (val / y_max) * (h / 2.3)
                else:                 
                    y = h - 25 - (val / y_max) * (h - 50)
                points.extend([x, y])
                
            canvas.create_line(points, fill=color, width=2, smooth=True) [cite: 21]

if __name__ == "__main__": [cite: 22]
    root = tk.Tk() [cite: 22]
    app = VentilatorTestbench(root) [cite: 22]
    root.mainloop() [cite: 22]