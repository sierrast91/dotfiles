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
        # 1. THE STRUCTURED STATE DICTIONARY (Central Memory Hub)
        # =====================================================================
        self.state = {
            "control": {
                "pip_target": 20.0,
                "peep_target": 5.0,
                "rr_bpm": 15,
                "ie_ratio": 0.5
            },
            "physics": {
                "measured_pressure": 0.0,
                "measured_flow": 0.0,
                "measured_volume": 0.0,
                "lung_resistance": 15.0,
                "lung_compliance": 0.02
            },
            "buffers": {
                "pressure_history": [0.0] * 150,
                "flow_history": [0.0] * 150
            },
            "system": {
                "is_running": True,
                "time_step": 0.04,  # Exactly 40ms
                "current_time": 0.0
            }
        }
        
        # --- THEME PALETTE ---
        self.BG_MAIN = "#12181F"
        self.BG_CARD = "#1A212A"
        self.BG_GRAPH = "#0D1117"
        self.TEXT_PRIMARY = "#E6ECF2"
        self.TEXT_MUTED = "#8E9AA8"
        self.COLOR_PRESSURE = "#00E5FF"
        self.COLOR_FLOW = "#00E676"
        self.BORDER_COLOR = "#2C3745"
        
        self.root.configure(bg=self.BG_MAIN)
        
        # Bind UI Sliders to Thread-Safe Variables
        self.set_pip = tk.DoubleVar(value=self.state["control"]["pip_target"])
        self.set_peep = tk.DoubleVar(value=self.state["control"]["peep_target"])
        self.set_rr = tk.IntVar(value=self.state["control"]["rr_bpm"])
        
        self.setup_styles()
        self.create_layout()
        
        # =====================================================================
        # 2. STABILIZING CLOCK PRECISION (Starting the Background Physics Thread)
        # =====================================================================
        # Instead of self.root.after(), we launch a dedicated engine thread
        self.physics_thread = threading.Thread(target=self.physics_loop, daemon=True)
        self.physics_thread.start()
        
        # Start a fast UI-only frame refresher loop
        self.ui_refresh_loop()
        
        # Protocol to cleanly close down background threads when exiting the window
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
        self.root.columnconfigure(0, weight=3, minsize=750)
        self.root.columnconfigure(1, weight=1, minsize=380)
        self.root.rowconfigure(0, weight=1)
        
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
        
        right_panel = ttk.Frame(self.root, padding=15)
        right_panel.grid(row=0, column=1, sticky="nsew")
        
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
        
        settings_frame = ttk.LabelFrame(right_panel, text="  VENTILATOR PARAMETERS  ", style="Medical.TLabelframe", padding=15)
        settings_frame.pack(fill="both", expand=True, pady=8)
        
        self.add_setting_slider(settings_frame, "Target PIP Limit (cmH2O)", self.set_pip, 10, 40, 0, "pip_target")
        self.add_setting_slider(settings_frame, "Target PEEP Floor (cmH2O)", self.set_peep, 0, 20, 1, "peep_target")
        self.add_setting_slider(settings_frame, "Respiratory Rate (BPM)", self.set_rr, 10, 35, 2, "rr_bpm")

    def add_setting_slider(self, parent, label, variable, from_, to, row, state_key):
        container = tk.Frame(parent, bg=self.BG_CARD)
        container.grid(row=row, column=0, sticky="ew", pady=12)
        parent.columnconfigure(0, weight=1)
        
        header_frame = tk.Frame(container, bg=self.BG_CARD)
        header_frame.pack(fill="x", side="top", pady=(0, 4))
        
        ttk.Label(header_frame, text=label).pack(side="left")
        val_lbl = ttk.Label(header_frame, text=f"{variable.get()}", font=('Segoe UI', 10, 'bold'))
        val_lbl.pack(side="right")
        
        def update_val_label(*args):
            try:
                val = variable.get()
                # Thread-safe write back to our central memory dictionary
                self.state["control"][state_key] = val
                
                if isinstance(val, int) or val.is_integer():
                    val_lbl.config(text=f"{int(val)}")
                else:
                    val_lbl.config(text=f"{val:.1f}")
            except tk.TclError:
                pass
                
        variable.trace_add("write", update_val_label)
        slider = ttk.Scale(container, from_=from_, to=to, variable=variable, orient="horizontal", style="Horizontal.TScale")
        slider.pack(fill="x", side="bottom")

    # =====================================================================
    # THE PRECISE MATHEMATICAL CLOCK LOOP (Runs on Background Thread)
    # =====================================================================
    def physics_loop(self):
        kp = 1.5
        ki = 0.5
        integral_error = 0.0
        
        while self.state["system"]["is_running"]:
            start_time = time.perf_counter()
            
            # Extract current configuration from the shared state hub
            dt = self.state["system"]["time_step"]
            rr = self.state["control"]["rr_bpm"]
            ie = self.state["control"]["ie_ratio"]
            pip = self.state["control"]["pip_target"]
            peep = self.state["control"]["peep_target"]
            
            R = self.state["physics"]["lung_resistance"]
            C = self.state["physics"]["lung_compliance"]
            
            # Pull dynamic metrics
            vol = self.state["physics"]["measured_volume"]
            pres = self.state["physics"]["measured_pressure"]
            
            # --- MATH TIMING CALCULATIONS ---
            breath_duration = 60.0 / max(1, rr)
            inspiration_duration = breath_duration * ie
            cycle_time = self.state["system"]["current_time"] % breath_duration
            is_inspiring = cycle_time < inspiration_duration
            
            if is_inspiring:
                target_pressure = peep + (pip - peep) * (cycle_time / inspiration_duration)
            else:
                target_pressure = peep

            error = target_pressure - pres
            integral_error += error * dt
            control_effort = (kp * error) + (ki * integral_error)
            control_effort = max(0, min(control_effort, 65))
            
            elastic_recoil = vol / C
            
            if is_inspiring:
                flow = (control_effort - elastic_recoil) / R
            else:
                flow = (elastic_recoil - peep) / R * -1.3
                integral_error = 0.0
                
            vol += (flow * dt)
            vol = max(0.0, vol)
            pres = elastic_recoil + (flow * R) + random.uniform(-0.08, 0.08)
            
            # Write calculations safely straight back to Central Memory Hub
            self.state["physics"]["measured_volume"] = vol
            self.state["physics"]["measured_flow"] = flow
            self.state["physics"]["measured_pressure"] = pres
            
            self.state["buffers"]["pressure_history"].pop(0)
            self.state["buffers"]["pressure_history"].append(pres)
            
            self.state["buffers"]["flow_history"].pop(0)
            self.state["buffers"]["flow_history"].append(flow * 60.0)
            
            self.state["system"]["current_time"] += dt
            
            # High precision timing sleep counter calculation
            elapsed = time.perf_counter() - start_time
            sleep_time = max(0.001, dt - elapsed)
            time.sleep(sleep_time)

    # =====================================================================
    # THE GRAPHICS REFRESHER (Runs exclusively on UI Main Thread)
    # =====================================================================
    def ui_refresh_loop(self):
        if not self.state["system"]["is_running"]:
            return
            
        self.draw_graphs()
        
        # Read data from State Dictionary to safely change numbers on UI
        p_hist = self.state["buffers"]["pressure_history"]
        self.lbl_pip.config(text=f"{max(p_hist[-40:]):.1f}")
        self.lbl_peep.config(text=f"{max(0.0, min(p_hist)):.1f}")
        
        # UI updates do not need 40ms micro-precision, 50ms is perfect for fluid animation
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