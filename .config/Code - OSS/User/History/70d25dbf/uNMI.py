#sim_lung.py
import math
class Lung:
    def __init__(self, resistance= 4.0, compliance= 0.05, bpm = 12.0, insp_time = 1.5, effort = 8.0,is_breathing = True):
        self.resistance = resistance #  cmH20/(L/s)
        self.compliance = compliance #  ml/cmH20
        
        self.volume = 0  # L
        self.flow = 0  # L/s
        self.pressure = 0 # cmH20
        self.pmus = 0 

        self.bpm = bpm
        self.cycle_time = 60.0/bpm
        self.insp_time = insp_time
        self.effort = effort
        self.time = 0
        self.is_breathing = is_breathing

        self.p_in = 0

    def _pmus_calc(self):
        if not self.is_breathing:
            return 0.0
        phase = self.time % self.cycle_time

        if phase < self.insp_time:
            progress = phase / self.insp_time
            return self.effort * math.sin(math.pi * progress)
        return 0.0
        
    def update(self,p_out,dt):
        self.time +=dt;
        
        pmus = self._pmus_calc()

        self.p_in = (self.volume/self.compliance) - pmus
        
        self.flow = (p_out - self.p_in) / self.resistance # L/s
        self.volume += self.flow * dt # L

        if self.volume < 0:
            self.volume = 0
        return self.p_in, self.flow, self.volume

