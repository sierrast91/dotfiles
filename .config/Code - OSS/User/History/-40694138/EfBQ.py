class PID:
    def __init__(self, kp, ki, kd, output_limits=(None, None), sample_time=None):
        """
        A general-purpose PID controller with anti-windup and derivative filtering.
        
        :param kp: Proportional gain
        :param ki: Integral gain
        :param kd: Derivative gain
        :param output_limits: Tuple of (min_output, max_output) to prevent windup
        :param sample_time: Fixed dt expected, or None to use dynamic dt in update()
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        
        self.min_out, self.max_out = output_limits
        self.sample_time = sample_time
        
        # Controller states
        self._integral = 0.0
        self._last_error = 0.0
        self._last_output = 0.0
        
        # Derivative filtering coefficient (α) to smooth out sudden jumps
        # 1.0 means no filter, lower means heavier filtering
        self.alpha = 0.8
        self._filtered_derivative = 0.0

    def reset(self):
        """Resets the internal controller states."""
        self._integral = 0.0
        self._last_error = 0.0
        self._filtered_derivative = 0.0
        self._last_output = 0.0

    def update(self, setpoint, feedback_value, dt=None):
        """
        Computes the PID control output.
        
        :param setpoint: The target value (e.g., target pressure or flow)
        :param feedback_value: The current measured value from the system
        :param dt: Time step since the last update (ignored if sample_time was set)
        :return: Controlled output signal
        """
        # Determine which timestep to use
        timestep = self.sample_time if self.sample_time is not None else dt
        
        if timestep is None or timestep <= 0:
            return self._last_output

        # 1. Calculate the error
        error = setpoint - feedback_value

        # 2. Proportional Term
        p_term = self.kp * error

        # 3. Integral Term (with conditional integration anti-windup)
        # We tentatively calculate the next integral step
        proposed_integral = self._integral + (error * timestep)
        i_term = self.ki * proposed_integral

        # 4. Derivative Term (with a low-pass filter to dampen noise)
        raw_derivative = (error - self._last_error) / timestep
        self._filtered_derivative = (self.alpha * raw_derivative) + ((1.0 - self.alpha) * self._filtered_derivative)
        d_term = self.kd * self._filtered_derivative

        # 5. Combine terms into raw output
        output = p_term + i_term + d_term

        # 6. Apply hard limits and clamp integral if saturated (Anti-Windup)
        if self.max_out is not None and output > self.max_out:
            output = self.max_out
            # Clamping: If error is positive, don't accumulate more integral error
            if error > 0:
                proposed_integral = self._integral 
        elif self.min_out is not None and output < self.min_out:
            output = self.min_out
            # Clamping: If error is negative, don't accumulate more negative integral error
            if error < 0:
                proposed_integral = self._integral

        # Commit validated states for the next tick
        self._integral = proposed_integral
        self._last_error = error
        self._last_output = output

        return output