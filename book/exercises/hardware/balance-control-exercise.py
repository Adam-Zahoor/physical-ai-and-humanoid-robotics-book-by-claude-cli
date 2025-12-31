#!/usr/bin/env python3
"""
Chapter 4: Balance Control Exercise
This exercise demonstrates balance control concepts for humanoid robots.
"""

import numpy as np
import matplotlib.pyplot as plt
import math
from scipy.integrate import odeint
import time


class InvertedPendulum:
    """
    A simulation of an inverted pendulum representing a simplified humanoid balance model.
    """

    def __init__(self, length=1.0, mass=1.0, gravity=9.81):
        """
        Initialize the inverted pendulum model.

        Args:
            length: Length of the pendulum (distance from pivot to CoM)
            mass: Mass of the pendulum
            gravity: Gravitational acceleration
        """
        self.length = length
        self.mass = mass
        self.gravity = gravity

        # State: [angle, angular_velocity]
        self.state = np.array([0.1, 0.0])  # Start with small angle
        self.time = 0.0

    def dynamics(self, state, t, control_input):
        """
        Inverted pendulum dynamics: d²θ/dt² = (g/L)*sin(θ) + control_input/(m*L²)

        Args:
            state: [angle, angular_velocity]
            t: Time
            control_input: Control torque applied at pivot
        """
        theta, theta_dot = state

        # Acceleration: d²θ/dt² = (g/L)*sin(θ) + control_input/(m*L²)
        theta_ddot = (self.gravity / self.length) * math.sin(theta) + control_input / (self.mass * self.length**2)

        return [theta_dot, theta_ddot]

    def step(self, control_input, dt=0.01):
        """
        Simulate one time step with the given control input.

        Args:
            control_input: Torque applied at the pivot
            dt: Time step

        Returns:
            New state [angle, angular_velocity]
        """
        t = np.linspace(self.time, self.time + dt, 2)

        # Solve the differential equation for this time step
        solution = odeint(self.dynamics, self.state, t, args=(control_input,))

        # Update state and time
        self.state = solution[-1]
        self.time += dt

        return self.state.copy()

    def reset(self, initial_angle=0.1):
        """Reset the pendulum to initial state."""
        self.state = np.array([initial_angle, 0.0])
        self.time = 0.0

    def get_cartesian_position(self):
        """Get the Cartesian position of the pendulum tip."""
        theta = self.state[0]
        x = self.length * math.sin(theta)
        y = self.length * math.cos(theta)
        return x, y


class BalanceController:
    """
    A balance controller implementing different control strategies.
    """

    def __init__(self, pendulum):
        """
        Initialize the balance controller.

        Args:
            pendulum: InvertedPendulum instance to control
        """
        self.pendulum = pendulum
        self.kp = 10.0  # Proportional gain
        self.kd = 2.0   # Derivative gain
        self.ki = 0.5   # Integral gain (for more advanced control)
        self.integral_error = 0.0
        self.previous_error = 0.0

    def pd_control(self, desired_angle=0.0):
        """
        PD (Proportional-Derivative) control for balance.

        Args:
            desired_angle: Desired angle (usually 0 for upright position)

        Returns:
            Control torque to apply
        """
        current_angle, angular_velocity = self.pendulum.state

        # Calculate error
        error = desired_angle - current_angle

        # PD control: torque = kp * error + kd * derivative_of_error
        # Since error is angle, derivative of error is negative angular velocity
        control_torque = self.kp * error - self.kd * angular_velocity

        return control_torque

    def pid_control(self, desired_angle=0.0, dt=0.01):
        """
        PID (Proportional-Integral-Derivative) control for balance.

        Args:
            desired_angle: Desired angle (usually 0 for upright position)
            dt: Time step for integral and derivative calculation

        Returns:
            Control torque to apply
        """
        current_angle, angular_velocity = self.pendulum.state

        # Calculate error
        error = desired_angle - current_angle

        # Update integral of error
        self.integral_error += error * dt

        # Calculate derivative of error
        derivative_error = (error - self.previous_error) / dt if dt > 0 else 0
        self.previous_error = error

        # PID control: torque = kp*error + ki*integral + kd*derivative
        control_torque = (self.kp * error +
                         self.ki * self.integral_error +
                         self.kd * derivative_error)

        return control_torque

    def zero_moment_point_control(self, desired_zmp=0.0, com_height=1.0):
        """
        ZMP (Zero Moment Point) based control for balance.

        Args:
            desired_zmp: Desired Zero Moment Point position
            com_height: Height of center of mass

        Returns:
            Control torque to apply
        """
        current_angle, angular_velocity = self.pendulum.state

        # Calculate current CoM position (simplified)
        com_x = com_height * math.tan(current_angle)
        com_x_vel = com_height * angular_velocity / (math.cos(current_angle)**2)
        com_x_acc = (com_x_vel - self.previous_error) / 0.01 if hasattr(self, 'previous_error') else 0

        # Update previous for next iteration
        self.previous_error = com_x_vel

        # Calculate current ZMP: zmp = com_x - (height/gravity) * com_x_acc
        current_zmp = com_x - (com_height / self.pendulum.gravity) * com_x_acc

        # Error in ZMP space
        zmp_error = desired_zmp - current_zmp

        # Apply control to reduce ZMP error
        control_torque = self.kp * zmp_error

        return control_torque


def simulate_balance_control():
    """
    Simulate different balance control strategies for a humanoid robot.
    """
    print("Balance Control Exercise for Humanoid Robots")
    print("=" * 50)
    print("This exercise demonstrates different control strategies for balance:")
    print("- PD Control: Proportional-Derivative control")
    print("- PID Control: Proportional-Integral-Derivative control")
    print("- ZMP Control: Zero Moment Point based control")
    print()

    # Create pendulum model (representing a simplified humanoid)
    pendulum = InvertedPendulum(length=0.8, mass=50)  # 0.8m height, 50kg mass

    # Create controllers
    pd_controller = BalanceController(pendulum)
    pid_controller = BalanceController(pendulum)
    zmp_controller = BalanceController(pendulum)

    # Simulation parameters
    dt = 0.01  # 100Hz control
    duration = 10.0  # 10 seconds
    steps = int(duration / dt)

    # Data storage for plotting
    times = []
    pd_angles = []
    pid_angles = []
    zmp_angles = []
    pd_control_inputs = []
    pid_control_inputs = []
    zmp_control_inputs = []

    print("Simulating PD Control...")
    pendulum.reset(initial_angle=0.1)  # Start with 0.1 rad lean
    for i in range(steps):
        time_step = i * dt
        control_input = pd_controller.pd_control()
        state = pendulum.step(control_input, dt)

        times.append(time_step)
        pd_angles.append(state[0])
        pd_control_inputs.append(control_input)

        if i % 100 == 0:  # Print progress every second
            print(f"  Time: {time_step:.1f}s, Angle: {state[0]:.3f}rad, Torque: {control_input:.2f}Nm")

    print("\nSimulating PID Control...")
    pendulum.reset(initial_angle=0.1)  # Reset for fair comparison
    for i in range(steps):
        time_step = i * dt
        control_input = pid_controller.pid_control(dt=dt)
        state = pendulum.step(control_input, dt)

        pid_angles.append(state[0])
        pid_control_inputs.append(control_input)

    print("\nSimulating ZMP Control...")
    pendulum.reset(initial_angle=0.1)  # Reset for fair comparison
    for i in range(steps):
        time_step = i * dt
        control_input = zmp_controller.zero_moment_point_control(com_height=0.8)
        state = pendulum.step(control_input, dt)

        zmp_angles.append(state[0])
        zmp_control_inputs.append(control_input)

    # Plot results
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    # Plot angles
    ax1.plot(times, pd_angles, label='PD Control', linewidth=2)
    ax1.plot(times, pid_angles, label='PID Control', linewidth=2)
    ax1.plot(times, zmp_angles, label='ZMP Control', linewidth=2)
    ax1.set_ylabel('Angle (radians)')
    ax1.set_title('Balance Control Comparison - Pendulum Angle')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Plot control inputs
    ax2.plot(times, pd_control_inputs, label='PD Control Input', linewidth=2)
    ax2.plot(times, pid_control_inputs, label='PID Control Input', linewidth=2)
    ax2.plot(times, zmp_control_inputs, label='ZMP Control Input', linewidth=2)
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Control Torque (Nm)')
    ax2.set_title('Control Inputs Applied')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    # Calculate performance metrics
    def calculate_settling_time(angles, threshold=0.01):
        """Calculate settling time (time to stay within threshold of equilibrium)."""
        for i in range(len(angles)-1, -1, -1):
            if abs(angles[i]) > threshold:
                return times[i] if i < len(times) else duration
        return 0.0

    pd_settling_time = calculate_settling_time(pd_angles)
    pid_settling_time = calculate_settling_time(pid_angles)
    zmp_settling_time = calculate_settling_time(zmp_angles)

    print("\nPerformance Comparison:")
    print(f"  PD Control - Settling time: {pd_settling_time:.2f}s")
    print(f"  PID Control - Settling time: {pid_settling_time:.2f}s")
    print(f"  ZMP Control - Settling time: {zmp_settling_time:.2f}s")

    print("\nAnalysis:")
    print("  - PD Control: Simple, stable, but may have steady-state error")
    print("  - PID Control: Eliminates steady-state error but may be oscillatory")
    print("  - ZMP Control: Biologically inspired, good for humanoid robots")
    print("  - All methods can achieve balance, but with different characteristics")


def exercise_analysis():
    """
    Provide analysis of the balance control exercise.
    """
    print("\nBalance Control Analysis")
    print("=" * 30)
    print("\nKey Concepts Demonstrated:")
    print("1. Feedback Control: Using sensor measurements to adjust control")
    print("2. Stability: Keeping the system in equilibrium despite disturbances")
    print("3. Control Gains: Tuning parameters to achieve desired response")
    print("4. ZMP Theory: Foundation for humanoid robot balance")
    print("\nReal-World Application:")
    print("- Humanoid robots use similar principles with more DOFs")
    print("- Multiple control loops run at different frequencies")
    print("- Sensor fusion combines multiple measurements")
    print("- Safety systems prevent falls and protect humans")
    print("\nChallenges in Real Systems:")
    print("- Model inaccuracies affect control performance")
    print("- Time delays in sensing and actuation")
    print("- External disturbances (pushes, uneven terrain)")
    print("- Computational constraints on real hardware")


def main():
    """Run the balance control exercise."""
    simulate_balance_control()
    exercise_analysis()

    print("\n" + "="*60)
    print("Key Takeaways:")
    print("1. Balance control requires continuous feedback and adjustment")
    print("2. Different control strategies have different advantages")
    print("3. ZMP-based control is fundamental to humanoid robotics")
    print("4. Simulation helps test control strategies safely")
    print("5. Real robots require multiple control layers working together")
    print("="*60)


if __name__ == "__main__":
    main()