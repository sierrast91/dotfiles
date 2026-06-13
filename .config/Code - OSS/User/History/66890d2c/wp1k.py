from sim_lung import lung
from sim_blower import blower
from sim_valve import valve



class vent_circuit:
    def __init__(self,tube_res = 2.0, tube_compliance = 0.01)
        self.lung = lung()
        self.blower = blower()
        self.valve = valve()

        self.res_tube = res_tube
        self.p_mouth = 0.0
        self.time = 0.0

    def update(self,dt, duty_blower = 0, duty_valve = 0):
        self.time += dt
        # calc pressures
        prs_blower = self.blower.update(duty_blower, dt)
        prs_valve = self.valve.update(duty_valve,dt)
        prs_lung = self.lung.update(self.tube_prs,dt)

        # calc flows
        f_blower = (prs_blower - self.tube_prs) / self.res_tube
        f_out = (self.tube_prs - prs_valve) / self.tube_res
        flow_in = (p_src - self.p_mouth) / self.r_tube
        flow_lung = self.p_aw
        self.blower.update()
        getattr()
        self.valve.update()


        self.blower.update()



