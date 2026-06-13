#sim_valve.py
class Valve:
    def __init__(self,pmax = 45.0,tau = 0.15):
        self.pmax =  pmax
        self.tau = tau

        self.p_out = 0.0
    def update(self,duty,dt):
        p_target = duty * self.pmax
        self.p_out += (p_target - self.p_out)*(dt/self.tau)
        
        return self.p_out
