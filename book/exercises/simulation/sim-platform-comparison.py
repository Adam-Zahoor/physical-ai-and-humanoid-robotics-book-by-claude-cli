#!/usr/bin/env python3
"""
Chapter 3: Simulation Platform Comparison Exercise
This script demonstrates the key differences between simulation platforms
and how they affect robot behavior and control.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
import math


class RobotDynamics:
    """Simple robot dynamics model for simulation comparison."""

    def __init__(self, platform_name="Generic", mass=1.0, damping=0.1, noise_level=0.0):
        """
        Initialize robot dynamics model.

        Args:
            platform_name: Name of the simulation platform
            mass: Robot mass (kg)
            damping: Damping coefficient
            noise_level: Sensor noise level
        """
        self.platform_name = platform_name
        self.mass = mass
        self.damping = damping
        self.noise_level = noise_level
        self.state = np.array([0.0, 0.0])  # [position, velocity]
        self.time = 0.0

    def dynamics(self, t, state, control_input):
        """
        Robot dynamics: dx/dt = f(x, u)

        Args:
            t: Time
            state: [position, velocity]
            control_input: Control force

        Returns:
            Derivatives [dposition/dt, dvelocity/dt]
        """
        pos, vel = state
        # Simple mass-spring-damper system: m*ddot(x) + c*dot(x) + k*x = F
        # For this example: k = 0 (no spring), so: m*ddot(x) + c*dot(x) = F
        acceleration = (control_input - self.damping * vel) / self.mass
        return [vel, acceleration]

    def simulate_step(self, control_input, dt=0.01):
        """
        Simulate one time step with the current control input.

        Args:
            control_input: Control force to apply
            dt: Time step

        Returns:
            Current state with noise
        """
        # Integrate dynamics
        sol = solve_ivp(
            fun=lambda t, state: self.dynamics(t, state, control_input),
            t_span=[self.time, self.time + dt],
            y0=self.state,
            method='RK45'
        )

        # Update state
        self.state = sol.y[:, -1]
        self.time += dt

        # Add platform-specific noise
        noisy_state = self.state.copy()
        if self.noise_level > 0:
            # Add noise that might be characteristic of different platforms
            if self.platform_name == "Gazebo":
                # Gazebo might have more realistic sensor noise
                noise = np.random.normal(0, self.noise_level * 0.8, size=noisy_state.shape)
            elif self.platform_name == "Unity":
                # Unity might have different noise characteristics
                noise = np.random.normal(0, self.noise_level * 1.2, size=noisy_state.shape)
            elif self.platform_name == "Isaac":
                # Isaac might have high-precision but different noise patterns
                noise = np.random.normal(0, self.noise_level * 0.6, size=noisy_state.shape)
            else:
                # Generic platform
                noise = np.random.normal(0, self.noise_level, size=noisy_state.shape)

            noisy_state += noise

        return noisy_state

    def reset(self):
        """Reset robot to initial state."""
        self.state = np.array([0.0, 0.0])
        self.time = 0.0


def simulate_platform(platform_name, mass, damping, noise_level, duration=5.0):
    """
    Simulate a robot on a specific platform.

    Args:
        platform_name: Name of the platform
        mass: Robot mass
        damping: Damping coefficient
        noise_level: Sensor noise level
        duration: Simulation duration

    Returns:
        Time, position, and velocity arrays
    """
    robot = RobotDynamics(platform_name, mass, damping, noise_level)

    # Control parameters for a simple PD controller
    kp = 2.0  # Proportional gain
    kd = 1.0  # Derivative gain (damping)
    target_pos = 1.0  # Target position

    dt = 0.01
    time_points = []
    pos_points = []
    vel_points = []

    for t in np.arange(0, duration, dt):
        # Simple PD control
        current_pos, current_vel = robot.state
        error_pos = target_pos - current_pos
        error_vel = 0 - current_vel  # Target velocity is 0

        control_force = kp * error_pos + kd * error_vel

        # Apply control and simulate
        noisy_state = robot.simulate_step(control_force, dt)

        time_points.append(t)
        pos_points.append(noisy_state[0])
        vel_points.append(noisy_state[1])

    return np.array(time_points), np.array(pos_points), np.array(vel_points)


def compare_simulation_platforms():
    """
    Compare different simulation platforms with different characteristics.
    """
    print("Simulation Platform Comparison")
    print("==============================")
    print("This exercise demonstrates how different simulation platforms")
    print("can affect robot behavior due to different physical parameters")
    print("and noise characteristics.\n")

    # Define different platforms with different characteristics
    platforms = {
        "Gazebo": {
            "mass": 1.0,      # More realistic mass
            "damping": 0.1,   # Realistic damping
            "noise": 0.02     # Moderate noise
        },
        "Unity": {
            "mass": 0.9,      # Slightly lighter (different physics engine)
            "damping": 0.08,  # Different damping characteristics
            "noise": 0.05     # Higher noise (different rendering/sensor model)
        },
        "Isaac": {
            "mass": 1.0,      # Accurate mass
            "damping": 0.12,  # Higher damping (more precise simulation)
            "noise": 0.01     # Lower noise (high-precision simulation)
        }
    }

    duration = 5.0  # 5 seconds

    # Simulate each platform
    results = {}
    for platform_name, params in platforms.items():
        print(f"Simulating {platform_name} platform...")
        time, pos, vel = simulate_platform(
            platform_name,
            params["mass"],
            params["damping"],
            params["noise"],
            duration
        )
        results[platform_name] = (time, pos, vel)
        print(f"  - Mass: {params['mass']} kg")
        print(f"  - Damping: {params['damping']}")
        print(f"  - Noise level: {params['noise']}")
        print(f"  - Final position: {pos[-1]:.3f} m")
        print(f"  - Final velocity: {vel[-1]:.3f} m/s")
        print()

    # Plot comparison
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    # Plot position
    for platform_name, (time, pos, vel) in results.items():
        ax1.plot(time, pos, label=f'{platform_name} Position', linewidth=2)

    ax1.axhline(y=1.0, color='k', linestyle='--', alpha=0.5, label='Target Position')
    ax1.set_ylabel('Position (m)')
    ax1.set_title('Robot Position Over Time - Platform Comparison')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Plot velocity
    for platform_name, (time, pos, vel) in results.items():
        ax2.plot(time, vel, label=f'{platform_name} Velocity', linewidth=2)

    ax2.axhline(y=0, color='k', linestyle='--', alpha=0.5, label='Target Velocity')
    ax2.set_ylabel('Velocity (m/s)')
    ax2.set_xlabel('Time (s)')
    ax2.set_title('Robot Velocity Over Time - Platform Comparison')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    print("Analysis:")
    print("==========")
    print("1. Position Response:")
    print("   - All platforms show similar overall behavior due to the same control law")
    print("   - Differences arise from different physical parameters and noise")
    print("   - Gazebo: More realistic response with moderate noise")
    print("   - Unity: Faster response but higher noise (different physics characteristics)")
    print("   - Isaac: Precise response with lower noise (high-fidelity simulation)")

    print("\n2. Velocity Response:")
    print("   - Velocity profiles show how different damping affects motion")
    print("   - Higher damping results in smoother but slower motion")
    print("   - Noise affects velocity estimation differently across platforms")

    print("\n3. Sim-to-Real Considerations:")
    print("   - Real robots will have different parameters than all simulations")
    print("   - Noise characteristics in simulation should match real sensors")
    print("   - Control gains may need adjustment when transferring to real robots")
    print("   - Platform-specific characteristics should be validated experimentally")


def sim_to_real_transfer_lesson():
    """
    Demonstrate key concepts for sim-to-real transfer.
    """
    print("\nSim-to-Real Transfer Lesson")
    print("===========================")
    print("This section illustrates key concepts for transferring")
    print("simulation results to real robots.\n")

    # Example: Effect of parameter uncertainty
    print("1. Parameter Uncertainty:")
    print("   Real robot parameters may differ from simulation")

    # Simulate with different masses
    base_mass = 1.0
    real_mass = 1.2  # Real robot is 20% heavier

    print(f"   - Simulation mass: {base_mass} kg")
    print(f"   - Real robot mass: {real_mass} kg")
    print(f"   - Mass difference: {(real_mass - base_mass) / base_mass * 100:.1f}%")

    # Calculate control effort difference
    # If we use the same control gain, the acceleration will be different
    control_force = 2.0
    sim_accel = control_force / base_mass
    real_accel = control_force / real_mass

    print(f"   - With same control force ({control_force} N):")
    print(f"   - Sim acceleration: {sim_accel:.2f} m/s²")
    print(f"   - Real acceleration: {real_accel:.2f} m/s²")
    print(f"   - Acceleration difference: {(sim_accel - real_accel) / sim_accel * 100:.1f}%")

    print("\n2. Solutions for Parameter Uncertainty:")
    print("   - System identification to determine real parameters")
    print("   - Robust control design to handle parameter variations")
    print("   - Adaptive control to adjust parameters online")
    print("   - Domain randomization in simulation")

    print("\n3. Sensor Noise Considerations:")
    print("   - Real sensors have different noise characteristics")
    print("   - Simulation should model real sensor noise")
    print("   - Filters may be needed to reduce noise effects")
    print("   - Validation should include noise sensitivity analysis")


def main():
    """Run the simulation platform comparison exercise."""
    compare_simulation_platforms()
    sim_to_real_transfer_lesson()

    print("\n" + "="*60)
    print("Key Takeaways:")
    print("1. Different simulation platforms have different characteristics")
    print("2. Parameters, noise, and physics models vary between platforms")
    print("3. Sim-to-real transfer requires careful validation and tuning")
    print("4. Domain randomization and robust control can improve transfer")
    print("5. Real robot validation is essential for reliable performance")
    print("="*60)


if __name__ == "__main__":
    main()