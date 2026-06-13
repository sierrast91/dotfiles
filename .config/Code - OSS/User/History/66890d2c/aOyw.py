from sim_lung import lung
from sim_blower import blower
from sim_valve import valve


class vent_circuit:
    def __init__(self,tube_res = 2.0, tube_compliance = 0.01)
        self.lung = lung()
        self.blower = blower()
        self.valve = valve()

        self.tube_res = tube_res
        self.tube_compliance = tuve_compliance
        self.tube_prs = 0.0

        self.time = 0.0

    def update(self,dt, duty_blower = 0, duty_valve = 0):
        self.time += dt
        # calc pressures
        prs_blower = self.blower.update(duty_blower, dt)
        prs_valve = self.valve.update(duty_valve,dt)
        prs_lung,flow_lung,_ = self.lung.update(self.tube_prs,dt)

        # calc flows
        flow_blower = (prs_blower - self.tube_prs) / self.res_tube
        flow_valve = (self.tube_prs - prs_valve) / self.tube_res

        flow_net = flow_blower - flow_valve - flow_lung
        self.tube_volume += flow_net * dt
        self.tube_volume = max(0.0, self.tube_volume)

        self.tube_prs = self.tube_volume / self.tube_compliance


