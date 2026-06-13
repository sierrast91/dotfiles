import tkinter as tk
from tkinter import ttk
import math

class VentDisplay:
    def __init__(self, root, vent_instance=None):
        self.root = root
        self.root.title("Software-Defined Ventilator Testbench v2.0")
        self.root.geometry("1000x700")
        self.root.configure(bg="#1e1e24")
        
        # Bind the upcoming physical ventilator instance
        self.vent = vent_instance
        self.tick_count = 0
        self.update_interval_ms = 20  # 50Hz interface cycle
        
        # Configure dark industrial styling
        self.setup_styles()
        
        # Create Master Tab Infrastructure
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Initialize Individual Notebook Tabs
        self.tab_dash = ttk.Frame(self.notebook)
        self.tab_alarms = ttk.Frame(self.notebook)
        self.tab_vent_cfg = ttk.Frame(self.notebook)
        self.tab_sim_cfg = ttk.Frame(self.notebook)
        
        self.notebook.add(self.tab_dash, text="  Realtime Plot & Monitor  ")
        self.notebook.add(self.tab_alarms, text="  Alarms & Notifications  ")
        self.notebook.add(self.tab_vent_cfg, text="  Ventilator Settings  ")
        self.notebook.add(self.tab_sim_cfg, text="  Simulation Physics Settings  ")
        
        # Build layout elements for each tab
        self.build_dashboard_tab()
        self.build_alarms_tab()
        self.build_vent_settings_tab()
        self.build_sim_settings_tab()
        
        # Kickoff the loop engine
        self.run_ui_loop()

    def setup_styles(self):
        """Sets up a clean look and feel for the application windows."""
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
        # Vital sign monitoring strip at top of dashboard
        mon_bar = ttk.Frame(self.tab_dash)
        mon_bar.pack(fill="x", padx=10, pady=10)
        for i in range(3): mon_bar.columnconfigure(i, weight=1)
        
        self.lbl_prs = tk.Label(mon_bar, text="Paw: 0.0 cmH2O", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#00ffcc")
        self.lbl_prs.grid(row=0, column=0, padx=5, sticky="ew")
        
        self.lbl_flow = tk.Label(mon_bar, text="Flow: 0.0 L/min", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#ffcc00")
        self.lbl_flow.grid(row=0, column=1, padx=5, sticky="ew")
        
        self.lbl_vol = tk.Label(mon_bar, text="V_lung: 0.00 L", font=("Consolas", 22, "bold"), bg="#2a2a35", fg="#3399ff")
        self.lbl_vol.grid(row=0, column=2, padx=5, sticky="ew")

        # Streaming vector trace box
        graph_frame = ttk.LabelFrame(self.tab_dash, text=" LIVE WAVEFORMS ")
        graph_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(graph_frame, bg="#0f0f12", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.wave_history = [0.0] * 150

    # ==========================================
    # TAB 2: ALARMS & NOTIFICATIONS
    # ==========================================
    def build_alarms_tab(self):
        header = ttk.Label(self.tab_alarms, text="Active Alarms & Machine System Logs", font=("Arial", 14, "bold"))
        header.pack(anchor="w", padx=15, pady=15)
        
        self.txt_alarms = tk.Text(self.tab_alarms, bg="#0f0f12", fg="#ff3366", font=("Consolas", 11), wrap="word")
        self.txt_alarms.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        self.log_alarm("SYSTEM", "Display window mounted. Awaiting connection to ventilator object.")

    def log_alarm(self, level, message):
        """Helper tool to append runtime alert lines into the logging tab text box."""
        self.txt_alarms.config(state="normal")
        self.txt_alarms.insert("end", f"[{level}] ->