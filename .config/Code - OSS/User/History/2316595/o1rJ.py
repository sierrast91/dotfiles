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
        graph_frame.pack(fill="both", expand=True, padx=10