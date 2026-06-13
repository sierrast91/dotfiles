import tkinter as tk
from tkinter import ttk
import math

class VentDisplay:
    def __init__(self, root, vent_instance=None):
        self.root = root
        self.root.title("Advanced Software-Defined Ventilator Testbench v2.0")
        self.root.geometry("1000x700")
        self.root.configure(bg="#1e1e24")
        
        self.vent = vent_instance
        self.tick_count = 0
        self.update_interval_ms = 20  # 50Hz UI loop
        
        # Configure dark theme styling
        self.setup_styles()
        
        # Create Master Tab Layout
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Initialize Tabs
        self.tab_dash = ttk.Frame(self.notebook)
        self.tab_alarms = ttk.Frame(self.notebook)
        self.tab_vent_cfg = ttk.Frame(self.notebook)
        self.tab_sim_cfg = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_dash, text="  Realtime Plot & Monitor  ")
        self.notebook.add(self.tab_alarms, text="  Alarms & Notifications  ")
        self.notebook.add(self.tab_vent_cfg, text="  Ventilator Settings  ")
        self.notebook.add(self.tab_sim_cfg, text="  Simulation Physics Settings  ")
        
        # Build inside components for each tab
        self.build_dashboard_tab()
        self.build_alarms_tab()
        self.build_vent_settings_tab()
        self.build_sim_settings_tab()
        
        # Run real-time background tick
        self.run_ui_loop()

    def setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(".", background="#1e1e24", foreground="#ffffff")
        self.style.configure("TNotebook", background="#1e1e24", bordercolor="#2a2a35")
        self.style.configure("TNotebook.Tab", background="#2a2a35", foreground="#a0a0b0", padding=[15, 5])
        self.style.map("TNotebook.Tab", background=[("selected", "#00ffcc")], foreground=[("selected", "#1e1e24")])
        self.style.configure("TLabelframe", background="#2a2a35", bordercolor="#3a3a4a")
        self.style.configure("TLabelframe.Label", background="#2a2a35", foreground="#00ffcc", font=("Arial", 11, "bold"))
        self.style.configure("TLabel", background="#2a2a35", foreground="#ffffff", font=("Arial", 10))

    # ==========================================
    # TAB 1: REALTIME PLOT & MONITOR
    # ==========================================
    def build_dashboard_tab(self):
        # Vital sign monitoring bar at top of dashboard
        mon_bar = ttk.Frame(self.tab_dash)
        mon_bar.pack(fill="x", padx=10, pady=10)
        for i in range(3): mon_bar.columnconfigure(i, weight=1)
        
        self.lbl_prs = tk.Label(mon_bar, text="Paw: 0.0 cmH2O", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#00ffcc")
        self.lbl_prs.grid(row=0, column=0, padx=5, sticky="ew")
        
        self.lbl_flow = tk.Label(mon_bar, text="Flow: 0.0 L/min", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#ffcc00")
        self.lbl_flow.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.lbl_vol = tk.Label(mon_bar, text="V_lung: 0.00 L", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#3399ff")
        self.lbl_vol.grid(row=0, column=2, padx=5, sticky="ew")

        # Vector Waveform Canvas Plotting Area
        graph_frame = ttk.LabelFrame(self.tab_dash, text=" LIVE WAVEFORMS ")
        graph_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(graph_frame, bg="#0f0f12", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.wave_history = [0.0] * 150

    # ==========================================
    # TAB 2: ALARMS & NOTIFICATIONS
    # ==========================================
    def build_alarms_tab(self):
        header = ttk.Label(self.tab_alarms, text="Active Alarms & Machine Logs", font=("Arial", 14, "bold"))
        header.pack(anchor="w", padx=15, pady=15)
        
        # Textbox to act as our live scrolling diagnostic log terminal
        self.txt_alarms = tk.Text(self.tab_alarms, bg="#0f0f12", fg="#ff3366", font=("Consolas", 11), wrap="word")
        self.txt_alarms.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        self.log_alarm("SYSTEM", "Ventilator Core Initialized. Software running in diagnostic sandbox.")

    def log_alarm(self, level, message):
        """Public helper utility to post alerts directly onto the monitor console tab."""
        self.txt_alarms.config(state="normal")
        self.txt_alarms.insert("end", f"[{level}] -> {message}\n")
        self.txt_alarms.config(state="disabled")
        self.txt_alarms.see("end")

    # ==========================================
    # TAB 3: VENTILATOR EMBEDDED SOFTWARE SETTINGS
    # ==========================================
    def build_vent_settings_tab(self):
        wrapper = ttk.LabelFrame(self.tab_vent_cfg, text=" Target Operational Constants ")
        wrapper.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Mode selector
        ttk.Label(wrapper, text="Ventilation Control Mode:").grid(row=0, column=0, padx=15, pady=15, sticky="w")
        self.cmb_mode = ttk.Combobox(wrapper, values=["Pressure Control (PC-CMV)", "Volume Control (VC-CMV)", "CPAP/PEEP Spontaneous"])
        self.cmb_mode.set("Pressure Control (PC-CMV)")
        self.cmb_mode.grid(row=0, column=1, padx=15, pady=15, sticky="w")

        # IPAP slider
        ttk.Label(wrapper, text="Target Inhalation Pressure (IPAP) [cmH2O]:").grid(row=1, column=0, padx=15, pady=10, sticky="w")
        self.sld_ipap = ttk.Scale(wrapper, from_=10, to=40, orient="horizontal", width=250, command=self.sync_software)
        self.sld_ipap.set(20.0)
        self.sld_ipap.grid(row=1, column=1, padx=15, pady=10)
        
        # EPAP / PEEP slider
        ttk.Label(wrapper, text="Target Expiration Pressure (EPAP / PEEP) [cmH2O]:").grid(row=2, column=0, padx=15, pady=10, sticky="w")
        self.sld_epap = ttk.Scale(wrapper, from_=2, to=15, orient="horizontal", width=250, command=self.sync_software)
        self.sld_epap.set(5.0)
        self.sld_epap.grid(row=2, column=1, padx=15, pady=10)

        # Respiratory Rate
        ttk.Label(wrapper, text="Breaths Per Minute (BPM):").grid(row=3, column=0, padx=15, pady=10, sticky="w")
        self.sld_bpm = ttk.Scale(wrapper, from_=8, to=35, orient="horizontal", width=250, command=self.sync_software)
        self.sld_bpm.set(15.0)
        self.sld_bpm.grid(row=3, column=1, padx=15, pady=10)

    # ==========================================
    # TAB 4: SIMULATION PHYSICS SETTINGS
    # ==========================================
    def build_sim_settings_tab(self):
        wrapper = ttk.LabelFrame(self.tab_sim_cfg, text=" Mathematical Environment Engine Settings ")
        wrapper.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Lung Compliance
        ttk.Label(wrapper, text="Patient Lung Compliance (C) [L/cmH2O]:\n(Lower = stiffer lungs, e.g. ARDS)").grid(row=0, column=0, padx=15, pady=15, sticky="w")
        self.sld_comp = ttk.Scale(wrapper, from_=0.01, to=0.1, orient="horizontal", width=250, command=self.sync_physics)
        self.sld_comp.set(0.05)
        self.sld_comp.grid(row=0, column=1, padx=15, pady=15)
        
        # Airway Resistance
        ttk.Label(wrapper, text="Airway/Tube Resistance (R) [cmH2O/L/s]:\n(Higher = restricted tubes, e.g. Asthma)").grid(row=1, column=0, padx=15, pady=15, sticky="w")
        self.sld_res = ttk.Scale(wrapper, from_=1.0, to=20.0, orient="horizontal", width=250, command=self.sync_physics)
        self.sld_res.set(2.0)
        self.sld_res.grid(row=1, column=1, padx=15, pady=15)

        # Blower System Inertia Coefficient
        ttk.Label(wrapper, text="Blower Motor Fan Inertia Constant:\n(Higher = slower motor spin up times)").grid(row=2, column=0, padx=15, pady=15, sticky="w")
        self.sld_inertia = ttk.Scale(wrapper, from_=0.01, to=0.5, orient="horizontal", width=250)
        self.sld_inertia.set(0.05)
        self.sld_inertia.grid(row=2, column=1, padx=15, pady=15)

    # ==========================================
    # DATA COUPLING METHODS
    # ==========================================
    def sync_software(self, event=None):
        """Bridges UI sliders to properties inside the embedded control software layers."""
        if self.vent and hasattr(self.vent, 'settings'):
            self.vent.settings.target_ipap = float(self.sld_ipap.get())
            self.vent.settings.target_epap = float(self.sld_epap.get())
            self.vent.settings.bpm = int(self.sld_bpm.get())

    def sync_physics(self, event=None):
        """Bridges UI sliders to structural parameters inside the physical simulation engine components."""
        if self.vent and hasattr(self.vent, 'plant'):
            self.vent.plant.tube_res = float(self.sld_res.get())
            if hasattr(self.vent.plant.lung, 'compliance'):
                self.vent.plant.lung.compliance = float(self.sld_comp.get())

    # ==========================================
    # REALTIME EXECUTION TICK DISPATCHER
    # ==========================================
    def run_ui_loop(self):
        self.tick_count += 1
        
        if self.vent:
            # Command execution calculations on physics/control side
            self.vent.step()
            
            # Read state values mapped out from the core
            p_airway = self.vent.plant.tube_prs
            v_lung = self.vent.plant.lung.volume
            flow_val = getattr(self.vent.plant, 'last_measured_flow', 0.0) # hypothetical property
            
            self.lbl_prs.config(text=f"Paw: {p_airway:.1f} cmH2O")
            self.lbl_vol.config(text=f"V_lung: {v_lung:.2f} L")
            self.lbl_flow.config(text=f"Flow: {flow_val:.1f} L/min")
            
            wave_point = p_airway
        else:
            # Sandboxed fallback mock loop display if running isolated
            mock_p = 5.0 + 15.0 * max(0.0, math.sin(self.tick_count * 0.08))
            self.lbl_prs.config(text=f"Paw: {mock_p:.1f} cmH2O (Sandbox)")
            self.lbl_vol.config(text=f"V_lung: {0.2 + (mock_p/100.0):.2f} L (Sandbox)")
            self.lbl_flow.config(text=f"Flow: {25 * math.cos(self.tick_count * 0.08):.1f} L/min")
            wave_point = mock_p
            
            # Periodically throw a mock notification alert to test the log terminal frame
            if self.tick_count % 150 == 0:
                self.log_alarm("WARNING", f"Cyclical pipeline checkpoint confirmation tick #{self.tick_count}")
                
        # Append data point and force canvas trace redrawing
        self.draw_trace(wave_point)
        
        # Loop back instantly
        self.root.after(self.update_interval_ms, self.run_ui_loop)

    def draw_trace(self, next_value):
        self.canvas.delete("trace")
        self.wave_history.append(next_value)
        if len(self.wave_history) > 200:
            self.wave_history.pop(0)
            
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 10 or h < 10: return
        
        dx = w / len(self.wave_history)
        points = []
        for i, val in enumerate(self.wave_history):
            x = i * dx
            y = h - (val / 45.0) * h  # Maps 0-45 cmH2O scales gracefully to pixels
            points.extend([x, y])
            
        if len(points) >= 4:
            self.canvas.create_line(points, fill="#00ffcc", width=2, tags="trace")

if __name__ == "__main__":
    root = tk.Tk()
    app = VentDisplay(root, vent_instance=None)
    root.mainloop()