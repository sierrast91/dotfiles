from sim_lung import Lung
from sim_blower import Blower
from sim_valve import Valve


class VentCircuit:
    def __init__(self,tube_res = 2.0, tube_compliance = 0.01):
        self.lung = Lung()
        self.blower = Blower()
        self.valve = Valve()

        self.tube_res = tube_res
        self.tube_compliance = tube_compliance
        self.tube_volume = 0.0
        self.tube_prs = 0.0

        self.time = 0.0

    def update(self,dt, duty_blower = 0.2, duty_valve = 0):
        self.time += dt
        # calc pressures
        prs_blower = self.blower.update(duty_blower, dt)
        prs_valve = self.valve.update(duty_valve,dt)
        prs_lung,flow_lung,volume_lung = self.lung.update(self.tube_prs,dt)

        # calc flows
        flow_blower = (prs_blower - self.tube_prs) / self.tube_res
        flow_valve = (self.tube_prs - prs_valve) / self.tube_res

        flow_net = flow_blower - flow_valve - flow_lung
        self.tube_volume += flow_net * dt
        self.tube_volume = max(0.0, self.tube_volume)

        self.tube_prs = self.tube_volume / self.tube_compliance

        return self.time, prs_blower, prs_valve, prs_lung, flow_lung, volume_lung


    def simulate(self, duration = 18.0, dt = 0.01):
        steps = int(duration/dt)
        history = []
        for _ in range(steps):
            history.append(self.update(dt))

        self.plot_history(history)

    def plot_history(self, history):
        import matplotlib.pyplot as plt
        time = [h[0] for h in history]
        prs_blower = [h[1] for h in history]
        prs_valve = [h[2] for h in history]
        prs_lung = [h[3] for h in history]
        flow_lung = [h[4] for h in history]
        volume_lung = [h[5] for h in history]

        plt.figure(figsize=(12,8))
        plt.subplot(3,1,1)
        plt.plot(time, prs_blower, label='Blower Pressure')
        plt.plot(time, prs_valve, label='Valve Pressure')
        plt.plot(time, prs_lung, label='Lung Pressure')
        plt.legend()
        plt.title('Pressures')

        plt.subplot(3,1,2)
        plt.plot(time, flow_lung, label='Lung Flow')
        plt.legend()
        plt.title('Flows')

        plt.subplot(3,1,3)
        plt.plot(time, volume_lung, label='Lung Volume')
        plt.legend()
        plt.title('Volumes')

        plt.tight_layout()
        plt.show()
