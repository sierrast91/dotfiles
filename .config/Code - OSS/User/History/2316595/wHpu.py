import tkinter as tk
from tkinter import ttk
import math

class VentilatorTestbench:
    def __init__(self, root):
        self.root = root
        self.root.title("HIL-Ventilator Digital Twin & Control Testbench v1.0")
        self.root.geometry("1100x750")
        self.root.configure(bg="#121214")
        
        # Internal configuration tracking variables (Fallback/Init values)
        self.tick_count = 0
        self.update_interval_ms = 20  # 50Hz interface cycle
        self.wave_history = [0.0] * 150
        
        # Configure dark industrial styling
        self.setup_styles()
        
        # Create Master Tab Layout
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=12)
        
        # Initialize Individual Workspace Panels
        self.tab_dash = ttk.Frame(self.notebook)
        self.tab_alarms = ttk.Frame(self.notebook)
        self.tab_vent_cfg = ttk.Frame(self.notebook)
        self.tab_sim_cfg = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_dash, text="  Telemetry & Waveform Monitor  ")
        self.notebook.add(self.tab_alarms, text="  Safety Net & Alarm Logs  ")
        self.notebook.add(self.tab_vent_cfg, text="  Embedded Controller Config  ")
        self.notebook.add(self.tab_sim_cfg, text="  Digital Twin Physics Config  ")
        
        # =====================================================================
        # LAYOUT BUILDERS SECTION (Easy to re-arrange or refactor)
        # =====================================================================
        self.build_dashboard_tab()
        self.build_alarms_tab()
        self.build_vent_settings_tab()
        self.build_sim_settings_tab()
        
        # Start the background polling and calculation clock
        self.run_ui_loop()

    def setup_styles(self):
        """Sets up a comprehensive dark-mode style dictionary across standard ttk widgets."""
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        self.style.configure(".", background="#121214", foreground="#ffffff")
        self.style.configure("TNotebook", background="#121214", bordercolor="#1e1e24")
        self.style.configure("TNotebook.Tab", background="#1e1e24", foreground="#a0a0b0", padding=[15, 6], font=("Arial", 10, "bold"))
        self.style.map("TNotebook.Tab", background=[("selected", "#00ffcc")], foreground=[("selected", "#121214")])
        
        self.style.configure("TLabelframe", background="#1a1a22", bordercolor="#2b2b36")
        self.style.configure("TLabelframe.Label", background="#1a1a22", foreground="#00ffcc", font=("Arial", 11, "bold"))
        self.style.configure("TLabel", background="#1a1a22", foreground="#ffffff", font=("Arial", 10))
        self.style.configure("TButton", background="#2b2b36", foreground="#ffffff", bordercolor="#3a3a4a")
        self.style.map("TButton", background=[("active", "#00ffcc")], foreground=[("active", "#121214")])

    # =====================================================================
    # TAB 1 SECTION: TELEMETRY & MONITOR (ICU Clinical View)
    # =====================================================================
    def build_dashboard_tab(self):
        # 1. Top Clinical Monitoring strip (High-visibility numbers)
        mon_bar = ttk.Frame(self.tab_dash)
        mon_bar.pack(fill="x", padx=10, pady=10)
        for i in range(4): mon_bar.columnconfigure(i, weight=1)
        
        self.lbl_prs = tk.Label(mon_bar, text="Paw: 0.0\ncmH2O", font=("Consolas", 18, "bold"), bg="#1a1a22", fg="#00ffcc", bd=2, relief="groove", pady=5)
        self.lbl_prs.grid(row=0, column=0, padx=5, sticky="ew")
        
        self.lbl_flow = tk.Label(mon_bar, text="Flow: 0.0\nL/min", font=("Consolas", 18, "bold"), bg="#1a1a22", fg="#ffcc00", bd=2, relief="groove", pady=5)
        self.lbl_flow.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.lbl_vol = tk.Label(mon_bar, text="Volume: 0.00\nLiters", font=("Consolas", 18, "bold"), bg="#1a1a22", fg="#3399ff", bd=2, relief="groove", pady=5)
        self.lbl_vol.grid(row=0, column=2, padx=5, sticky="ew")

        self.lbl_pip = tk.Label(mon_bar, text="PIP: 0.0\ncmH2O", font=("Consolas", 18, "bold"), bg="#1a1a22", fg="#ff3366", bd=2, relief="groove", pady=5)
        self.lbl_pip.grid(row=0, column=3, padx=5, sticky="ew")

        # 2. Live Oscilloscope Graph Frame
        graph_frame = ttk.LabelFrame(self.tab_dash, text=" LIVE SYSTEM OSCILLOSCOPE ")
        graph_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(graph_frame, bg="#0b0b0d", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=5, pady=5)

    # =====================================================================
    # TAB 2 SECTION: SAFETY NET & ALARM LOGS (Medical Safety)
    # =====================================================================
    def build_alarms_tab(self):
        # Header banner with silencer button
        banner = ttk.Frame(self.tab_alarms)
        banner.pack(fill="x", padx=15, pady=10)
        
        ttk.Label(banner, text="Active Safety Interlocking System Logs", font=("Arial", 12, "bold")).pack(side="left")
        ttk.Button(banner, text="Silence Audible Alarms", command=lambda: print("Alarms Silenced")).pack(side="right")
        
        # Scrolled Text Box terminal layout
        self.txt_alarms = tk.Text(self.tab_alarms, bg="#0b0b0d", fg="#ff3366", font=("Consolas", 11), wrap="word", state="disabled")
        self.txt_alarms.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        # Write default initialization line
        self.log_event("SYSTEM", "HIL Testbench online. Safety micro-kernels monitoring registers.")

    def log_event(self, level, message):
        """Appends formatted alerts to the alarm pane text box."""
        self.txt_alarms.config(state="normal")
        self.txt_alarms.insert("end", f"[{level}] -> {message}\n")
        self.txt_alarms.config(state="disabled")
        self.txt_alarms.see("end")

    # =====================================================================
    # TAB 3 SECTION: EMBEDDED CONTROLLER CONFIG (Ventilator Settings)
    # =====================================================================
    def build_vent_settings_tab(self):
        # 1. Mode Sub-Frame Panel
        mode_frame = ttk.LabelFrame(self.tab_vent_cfg, text=" Operational Firmware Mode Selection ")
        mode_frame.pack(fill="x", padx=15, pady=10)
        
        ttk.Label(mode_frame, text="Active Mode Registry:").pack(side="left", padx=15, pady=15)
        self.cmb_mode = ttk.Combobox(mode_frame, values=["Pressure Control (PC-CMV)", "Volume Control (VC-CMV)", "Spontaneous CPAP"])
        self.cmb_mode.set("Pressure Control (PC-CMV)")
        self.cmb_mode.pack(side="left", padx=15, pady=15)

        # 2. Main Parameters Control Panel (Grid system)
        param_frame = ttk.LabelFrame(self.tab_vent_cfg, text=" Clinical Targets & Timing Controls ")
        param_frame.pack(fill="both", expand=True, padx=15, pady=5)
        
        # Row 1: IPAP Control
        ttk.Label(param_frame, text="Target Inspiratory Pressure (IPAP) [cmH2O]:").grid(row=0, column=0, padx=15, pady=15, sticky="w")
        self.sld_ipap = ttk.Scale(param_frame, from_=10, to=40, orient="horizontal", length=300)
        self.sld_ipap.set(20.0)
        self.sld_ipap.grid(row=0, column=1, padx=15, pady=15)
        
        # Row 2: EPAP Control
        ttk.Label(param_frame, text="Target Expiratory Pressure (EPAP/PEEP) [cmH2O]:").grid(row=1, column=0, padx=15, pady=15, sticky="w")
        self.sld_epap = ttk.Scale(param_frame, from_=2, to=20, orient="horizontal", length=300)
        self.sld_epap.set(5.0)
        self.sld_epap.grid(row=1, column=1, padx=15, pady=15)

        # Row 3: Breath Rate
        ttk.Label(param_frame, text="Respiratory Pace (BPM / Frequency):").grid(row=2, column=0, padx=15, pady=15, sticky="w")
        self.sld_bpm = ttk.Scale(param_frame, from_=5, to=40, orient="horizontal", length=300)
        self.sld_bpm.set(15.0)
        self.sld_bpm.grid(row=2, column=1, padx=15, pady=15)

        # Row 4: PID Proportional Gain tuning helper
        ttk.Label(param_frame, text="Proportional Control Gain (PID - Kp):").grid(row=3, column=0, padx=15, pady=15, sticky="w")
        self.sld_kp = ttk.Scale(param_frame, from_=0.1, to=5.0, orient="horizontal", length=300)
        self.sld_kp.set(1.5)
        self.sld_kp.grid(row=3, column=1, padx=15, pady=15)

    # =====================================================================
    # TAB 4 SECTION: DIGITAL TWIN PHYSICS CONFIG (Plant Simulator Settings)
    # =====================================================================
    def build_sim_settings_tab(self):
        wrapper = ttk.LabelFrame(self.tab_sim_cfg, text=" Patient Tissue & Circuit Hardware Coefficients ")
        wrapper.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Row 0: Lung Compliance (C)
        ttk.Label(wrapper, text="Patient Lung Elastic Compliance (C) [L/cmH2O]:\n(Altering this changes patient lung stiffness)").grid(row=0, column=0, padx=15, pady=20, sticky="w")
        self.sld_comp = ttk.Scale(wrapper, from_=0.01, to=0.1, orient="horizontal", length=300)
        self.sld_comp.set(0.05)
        self.sld_comp.grid(row=0, column=1, padx=15, pady=20)
        
        # Row 1: Airway Flow Resistance (R)
        ttk.Label(wrapper, text="Endotracheal Tube Friction Resistance (R) [cmH2O/L/s]:\n(Altering this simulates airway blockages)").grid(row=1, column=0, padx=15, pady=20, sticky="w")
        self.sld_res = ttk.Scale(wrapper, from_=0.5, to=25.0, orient="horizontal", length=300)
        self.sld_res.set(2.0)
        self.sld_res.grid(row=1, column=1, padx=15, pady=20)

        # Row 2: Blower Hardware Motor Inertia Constant
        ttk.Label(wrapper, text="Virtual Blower Fan Inertia Momentum Constant:\n(Controls delay during acceleration curves)").grid(row=2, column=0, padx=15, pady=20, sticky="w")
        self.sld_inertia = ttk.Scale(wrapper, from_=0.01, to=0.5, orient="horizontal", length=300)
        self.sld_inertia.set(0.05)
        self.sld_inertia.grid(row=2, column=1, padx=15, pady=20)

    # =====================================================================
    # CLOCK SIGNAL & DATA SYNC LOOP (Where the code connects to your physics engine)
    # =====================================================================
    def run_ui_loop(self):
        """Unified background scheduling handler. Runs math models and refreshes widgets."""
        self.tick_count += 1
        
        # --- LINKING FORWARD HOOKS ---
        # When you write your 'vent.py' orchestration object, delete this 'else:'
        # block and un-comment this controller check layer.
        if hasattr(self, 'vent') and self.vent is not None:
            # PUSH: Write UI configurations downstream into code registers
            # self.vent.settings.target_ipap = float(self.sld_ipap.get())
            # self.vent.plant.tube_res = float(self.sld_res.get())
            
            # STEP: Execute calculation differential frames
            # self.vent.step()
            
            # PULL: Read current sensor calculations and flash onto screen labels
            # p_airway = self.vent.plant.tube_prs
            wave_point = 0.0 
        else:
            # FALLBACK/SANDBOX VIEW DESIGNER LOGIC (Runs standalone)
            # Mathematical sine wave simulation to verify components layout
            mock_pressure = 5.0 + 15.0 * max(0.0, math.sin(self.tick_count * 0.08))
            mock_flow = 35.0 * math.cos(self.tick_count * 0.08) if mock_pressure > 5.1 else -12.0
            mock_volume = 0.2 + (mock_pressure / 120.0)
            
            self.lbl_prs.config(text=f"Paw: {mock_pressure:.1f}\ncmH2O")
            self.lbl_flow.config(text=f"Flow: {mock_flow:.1f}\nL/min")
            self.lbl_vol.config(text=f"Volume: {mock_volume:.2f}\nLiters")
            self.lbl_pip.config(text=f"PIP: {20.0:.1f}\ncmH2O")
            
            wave_point = mock_pressure
            
            # Periodically add mock alerts to ensure text layout terminal box auto-scrolls
            if self.tick_count % 250 == 0:
                self.log_event("WARNING", f"Cyclical network loop checkpoint validation ping #{self.tick_count}")

        # Update plotting arrays and force redrawing vectors
        self.render_canvas_trace(wave_point)
        
        # Keep loop running continuously
        self.root.after(self.update_interval_ms, self.run_ui_loop)

    # =====================================================================
    # CANVAS OSCILLOSCOPE DRAW RENDERING SCHEME
    # =====================================================================
    def render_canvas_trace(self, value):
        """Shifts tracking buffers and maps physical values cleanly to pixel layouts."""
        self.canvas.delete("trace")
        
        self.wave_history.append(value)
        if len(self.wave_history) > 220:
            self.wave_history.pop(0)
            
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        if width < 10 or height < 10: return  # Guard against component sizing lag
        
        dx = width / len(self.wave_history)
        coordinates = []
        
        for index, reading in enumerate(self.wave_history):
            x = index * dx
            # Maps 0 to 45 cmH2O pressure safely into inverse pixel height coordinate grids
            y = height - (reading / 45.0) * height
            coordinates.extend([x, y])
            
        if len(coordinates) >= 4:
            self.canvas.create_line(coordinates, fill="#00ffcc", width=2, tags="trace")


if __name__ == "__main__":
    root = tk.Tk()
    app = VentilatorTestbench(root)
    root.mainloop()