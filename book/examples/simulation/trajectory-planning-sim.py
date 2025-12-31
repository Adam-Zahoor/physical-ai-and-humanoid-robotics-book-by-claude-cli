#!/usr/bin/env python3
"""
Chapter 6: Trajectory Planning Simulation Exercises
This simulation demonstrates trajectory planning and execution for humanoid robots.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import math
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize
import time


class HumanoidRobot:
    """
    A simplified model of a humanoid robot for simulation purposes.
    """

    def __init__(self, dt=0.01):
        """
        Initialize the humanoid robot model.

        Args:
            dt: Simulation time step (seconds)
        """
        self.dt = dt
        self.state = np.zeros(12)  # [x, y, z, roll, pitch, yaw, vx, vy, vz, v_roll, v_pitch, v_yaw]
        self.joint_positions = np.zeros(18)  # 18 DOF simplified humanoid
        self.joint_velocities = np.zeros(18)
        self.joint_accelerations = np.zeros(18)
        self.target_positions = np.zeros(18)
        self.target_velocities = np.zeros(18)
        self.target_accelerations = np.zeros(18)
        self.support_foot = 'left'  # Which foot is in contact with ground
        self.left_foot_pos = np.array([0.0, 0.1, 0.0])  # Left foot position relative to body
        self.right_foot_pos = np.array([0.0, -0.1, 0.0])  # Right foot position relative to body
        self.com_pos = np.array([0.0, 0.0, 0.8])  # Center of mass position (relative to world)
        self.com_vel = np.array([0.0, 0.0, 0.0])
        self.com_acc = np.array([0.0, 0.0, 0.0])

    def update_dynamics(self, control_torques, external_forces=None):
        """
        Update robot dynamics based on control inputs.

        Args:
            control_torques: Joint torques to apply
            external_forces: External forces acting on the robot
        """
        # Simplified dynamics update
        # In a real robot, this would involve complex multi-body dynamics
        self.joint_accelerations = control_torques / 10.0  # Simplified: torque to acceleration
        self.joint_velocities += self.joint_accelerations * self.dt
        self.joint_positions += self.joint_velocities * self.dt

        # Update COM dynamics (simplified inverted pendulum model)
        # Calculate ZMP (Zero Moment Point) for balance control
        h = 0.8  # Height of COM
        g = 9.81  # Gravity
        zmp_x = self.com_pos[0] - (h / g) * self.com_acc[0]
        zmp_y = self.com_pos[1] - (h / g) * self.com_acc[1]

        # Balance control: move COM to maintain ZMP within support polygon
        support_center = self.left_foot_pos if self.support_foot == 'left' else self.right_foot_pos
        zmp_error = np.array([zmp_x, zmp_y]) - support_center[:2]

        # Apply balance correction
        balance_gain = 2.0
        com_correction = -balance_gain * zmp_error * self.dt
        self.com_pos[:2] += com_correction
        self.com_vel[:2] = com_correction / self.dt
        self.com_acc[:2] = (self.com_vel[:2] - self.com_acc[:2]) / self.dt

        # Update full state (simplified)
        self.state[0:3] = self.com_pos  # Position
        self.state[6:9] = self.com_vel  # Velocity


class PathPlanner:
    """
    Implements various path planning algorithms.
    """

    def __init__(self):
        self.obstacles = []
        self.start_pos = None
        self.goal_pos = None

    def add_obstacle(self, center, radius):
        """
        Add a circular obstacle to the environment.

        Args:
            center: (x, y) position of obstacle center
            radius: Radius of the obstacle
        """
        self.obstacles.append({'center': np.array(center), 'radius': radius})

    def is_collision_free(self, pos):
        """
        Check if a position is collision-free.

        Args:
            pos: (x, y) position to check

        Returns:
            True if collision-free, False otherwise
        """
        for obs in self.obstacles:
            dist = np.linalg.norm(pos - obs['center'])
            if dist < obs['radius']:
                return False
        return True

    def a_star_path(self, start, goal, resolution=0.1):
        """
        A* path planning on a grid.

        Args:
            start: Start position (x, y)
            goal: Goal position (x, y)
            resolution: Grid resolution

        Returns:
            List of waypoints forming the path, or None if no path found
        """
        # Define grid bounds
        grid_min = np.array([-5, -5])
        grid_max = np.array([5, 5])
        grid_shape = np.ceil((grid_max - grid_min) / resolution).astype(int)

        # Convert positions to grid coordinates
        def world_to_grid(pos):
            grid_coords = ((pos - grid_min) / resolution).astype(int)
            return np.clip(grid_coords, [0, 0], grid_shape - 1)

        def grid_to_world(grid_pos):
            return grid_min + grid_pos * resolution

        start_grid = world_to_grid(start)
        goal_grid = world_to_grid(goal)

        # Simple implementation (not full A* for brevity)
        # In practice, would use proper A* with heap and visited set
        path = [start]
        current = start.copy()

        while np.linalg.norm(current - goal) > resolution:
            # Move toward goal
            direction = (goal - current) / np.linalg.norm(goal - current)
            next_pos = current + direction * resolution

            if self.is_collision_free(next_pos):
                current = next_pos
                path.append(current.copy())
            else:
                # Simple obstacle avoidance: try perpendicular direction
                perp_dir = np.array([-direction[1], direction[0]])
                next_pos1 = current + perp_dir * resolution
                next_pos2 = current - perp_dir * resolution

                if self.is_collision_free(next_pos1):
                    current = next_pos1
                    path.append(current.copy())
                elif self.is_collision_free(next_pos2):
                    current = next_pos2
                    path.append(current.copy())
                else:
                    # If both directions blocked, try backward
                    current = current - direction * resolution
                    path.append(current.copy())

            # Prevent infinite loops
            if len(path) > 1000:
                break

        return path if np.linalg.norm(current - goal) <= resolution else None

    def rrt_path(self, start, goal, max_iter=1000, step_size=0.2):
        """
        RRT (Rapidly-exploring Random Tree) path planning.

        Args:
            start: Start position (x, y)
            goal: Goal position (x, y)
            max_iter: Maximum number of iterations
            step_size: Step size for tree extension

        Returns:
            List of waypoints forming the path, or None if no path found
        """
        tree = [start]
        parent = {tuple(start): None}

        for _ in range(max_iter):
            # Random sample (bias toward goal occasionally)
            if np.random.rand() < 0.1:  # 10% chance to sample goal
                rand_point = goal
            else:
                rand_point = np.random.uniform([-4, -4], [4, 4])

            # Find nearest point in tree
            nearest_idx = 0
            min_dist = float('inf')
            for i, point in enumerate(tree):
                dist = np.linalg.norm(point - rand_point)
                if dist < min_dist:
                    min_dist = dist
                    nearest_idx = i

            nearest_point = tree[nearest_idx]

            # Extend tree toward random point
            direction = rand_point - nearest_point
            direction_norm = np.linalg.norm(direction)
            if direction_norm > step_size:
                direction = direction / direction_norm * step_size

            new_point = nearest_point + direction

            # Check collision
            if self.is_collision_free(new_point):
                tree.append(new_point)
                parent[tuple(new_point)] = tuple(nearest_point)

                # Check if close to goal
                if np.linalg.norm(new_point - goal) < step_size:
                    # Reconstruct path
                    path = [goal]
                    current = tuple(new_point)
                    while current is not None:
                        path.append(np.array(current))
                        current = parent[current]
                    return path[::-1]

        return None  # No path found


class TrajectoryGenerator:
    """
    Generates smooth trajectories from waypoints.
    """

    def __init__(self, dt=0.01):
        """
        Initialize trajectory generator.

        Args:
            dt: Time step for trajectory generation
        """
        self.dt = dt

    def cubic_trajectory(self, start_pos, end_pos, duration, start_vel=0, end_vel=0):
        """
        Generate cubic polynomial trajectory.

        Args:
            start_pos: Starting position
            end_pos: Ending position
            duration: Duration of trajectory
            start_vel: Starting velocity (default 0)
            end_vel: Ending velocity (default 0)

        Returns:
            Time array and position array
        """
        t = np.arange(0, duration, self.dt)
        if len(t) == 0:
            t = np.array([0])

        # Cubic polynomial coefficients
        # q(t) = a0 + a1*t + a2*t^2 + a3*t^3
        a0 = start_pos
        a1 = start_vel
        a2 = (3/duration**2) * (end_pos - start_pos) - (2/duration)*start_vel - (1/duration)*end_vel
        a3 = (2/duration**3) * (start_pos - end_pos) + (1/duration**2) * (start_vel + end_vel)

        # Calculate trajectory
        t_scaled = t / duration if duration > 0 else t
        q = a0 + a1*t + a2*(t**2) + a3*(t**3)

        # Calculate velocity and acceleration
        qd = a1 + 2*a2*t + 3*a3*(t**2)
        qdd = 2*a2 + 6*a3*t

        return t, q, qd, qdd

    def quintic_trajectory(self, start_pos, end_pos, duration, start_vel=0, end_vel=0, start_acc=0, end_acc=0):
        """
        Generate quintic polynomial trajectory.

        Args:
            start_pos: Starting position
            end_pos: Ending position
            duration: Duration of trajectory
            start_vel: Starting velocity
            end_vel: Ending velocity
            start_acc: Starting acceleration
            end_acc: Ending acceleration

        Returns:
            Time array and position, velocity, acceleration arrays
        """
        t = np.arange(0, duration, self.dt)
        if len(t) == 0:
            t = np.array([0])

        # Quintic polynomial coefficients
        # q(t) = a0 + a1*t + a2*t^2 + a3*t^3 + a4*t^4 + a5*t^5
        a0 = start_pos
        a1 = start_vel
        a2 = start_acc / 2
        a3 = (20*end_pos - 20*start_pos - (8*end_vel + 12*start_vel)*duration - (3*start_acc - end_acc)*duration**2) / (2*duration**3)
        a4 = (30*start_pos - 30*end_pos + (14*end_vel + 16*start_vel)*duration + (3*start_acc - 2*end_acc)*duration**2) / (2*duration**4)
        a5 = (12*end_pos - 12*start_pos - (6*end_vel + 6*start_vel)*duration - (start_acc - end_acc)*duration**2) / (2*duration**5)

        # Calculate trajectory
        t_scaled = t / duration if duration > 0 else t
        q = a0 + a1*t + a2*(t**2) + a3*(t**3) + a4*(t**4) + a5*(t**5)

        # Calculate velocity and acceleration
        qd = a1 + 2*a2*t + 3*a3*(t**2) + 4*a4*(t**3) + 5*a5*(t**4)
        qdd = 2*a2 + 6*a3*t + 12*a4*(t**2) + 20*a5*(t**3)

        return t, q, qd, qdd

    def spline_trajectory(self, waypoints, duration_per_segment=None):
        """
        Generate trajectory using cubic splines through waypoints.

        Args:
            waypoints: List of waypoint positions
            duration_per_segment: Time duration for each segment

        Returns:
            Time array and position array
        """
        waypoints = np.array(waypoints)
        n_segments = len(waypoints) - 1

        if duration_per_segment is None:
            duration_per_segment = 1.0  # Default 1 second per segment

        total_duration = n_segments * duration_per_segment

        # Create spline
        t_waypoints = np.linspace(0, total_duration, len(waypoints))
        spline = CubicSpline(t_waypoints, waypoints, bc_type='clamped')

        # Generate trajectory
        t = np.arange(0, total_duration, self.dt)
        if len(t) == 0:
            t = np.array([0])
        elif t[-1] < total_duration:
            t = np.append(t, total_duration)

        q = spline(t)

        # Calculate velocity and acceleration
        qd = spline.derivative(1)(t)
        qdd = spline.derivative(2)(t)

        return t, q, qd, qdd


class PIDController:
    """
    PID (Proportional-Integral-Derivative) controller.
    """

    def __init__(self, kp=1.0, ki=0.0, kd=0.0, dt=0.01):
        """
        Initialize PID controller.

        Args:
            kp: Proportional gain
            ki: Integral gain
            kd: Derivative gain
            dt: Time step
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.dt = dt
        self.prev_error = 0
        self.integral = 0

    def update(self, setpoint, measured_value):
        """
        Update PID controller.

        Args:
            setpoint: Desired value
            measured_value: Current measured value

        Returns:
            Control output
        """
        error = setpoint - measured_value

        # Proportional term
        p_term = self.kp * error

        # Integral term
        self.integral += error * self.dt
        i_term = self.ki * self.integral

        # Derivative term
        derivative = (error - self.prev_error) / self.dt if self.dt > 0 else 0
        d_term = self.kd * derivative

        # Update previous error
        self.prev_error = error

        # Calculate output
        output = p_term + i_term + d_term

        return output

    def reset(self):
        """Reset the controller."""
        self.prev_error = 0
        self.integral = 0


def run_exercise_1():
    """
    Exercise 1: Point-to-point trajectory generation and execution.
    """
    print("Exercise 1: Point-to-Point Trajectory Generation")
    print("=" * 50)
    print("In this exercise, we'll generate and execute a simple point-to-point trajectory.")
    print()

    # Initialize robot and trajectory generator
    robot = HumanoidRobot(dt=0.01)
    traj_gen = TrajectoryGenerator(dt=0.01)

    # Define start and end positions for a joint
    start_pos = 0.0
    end_pos = 1.57  # 90 degrees in radians
    duration = 2.0  # 2 seconds

    print(f"Generating trajectory from {start_pos} to {end_pos} radians over {duration} seconds...")

    # Generate cubic trajectory
    t, pos, vel, acc = traj_gen.cubic_trajectory(start_pos, end_pos, duration)

    print(f"Generated trajectory with {len(pos)} points")
    print(f"Final position: {pos[-1]:.3f} rad (should be close to {end_pos})")
    print(f"Final velocity: {vel[-1]:.3f} rad/s (should be close to 0)")
    print()

    # Simulate trajectory execution
    simulated_positions = []
    simulated_velocities = []
    commanded_positions = []
    commanded_velocities = []

    # Initialize PID controller for tracking
    pid_controller = PIDController(kp=2.0, ki=0.1, kd=0.05, dt=0.01)

    print("Simulating trajectory execution with PID control...")
    for i in range(len(t)):
        # Get desired position and velocity at this time step
        if i < len(pos):
            desired_pos = pos[i]
            desired_vel = vel[i]
        else:
            desired_pos = pos[-1]
            desired_vel = 0

        # Get current position (simulated feedback)
        current_pos = robot.joint_positions[0] if i == 0 else simulated_positions[-1]

        # Apply PID control to track trajectory
        control_signal = pid_controller.update(desired_pos, current_pos)

        # Update simulated robot position (simplified)
        if i == 0:
            new_pos = start_pos + control_signal * 0.01  # Simple integration
        else:
            new_vel = simulated_velocities[-1] + control_signal * 0.01
            new_pos = simulated_positions[-1] + new_vel * 0.01

        simulated_positions.append(new_pos)
        simulated_velocities.append(control_signal)
        commanded_positions.append(desired_pos)
        commanded_velocities.append(desired_vel)

    print(f"Trajectory execution completed with {len(simulated_positions)} steps")
    print(f"Final commanded position: {commanded_positions[-1]:.3f} rad")
    print(f"Final achieved position: {simulated_positions[-1]:.3f} rad")
    print(f"Position error: {abs(commanded_positions[-1] - simulated_positions[-1]):.3f} rad")

    # Plot results
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10))

    # Position plot
    ax1.plot(t[:len(commanded_positions)], commanded_positions, 'b-', label='Commanded Position', linewidth=2)
    ax1.plot(t[:len(simulated_positions)], simulated_positions, 'r--', label='Achieved Position', linewidth=2)
    ax1.set_ylabel('Position (rad)')
    ax1.set_title('Point-to-Point Trajectory Tracking')
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Velocity plot
    ax2.plot(t[:len(commanded_velocities)], commanded_velocities, 'b-', label='Commanded Velocity', linewidth=2)
    ax2.plot(t[:len(simulated_velocities)], simulated_velocities, 'r--', label='Achieved Velocity', linewidth=2)
    ax2.set_ylabel('Velocity (rad/s)')
    ax2.set_title('Velocity Profile')
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    # Error plot
    if len(simulated_positions) == len(commanded_positions):
        position_errors = [abs(cmd - actual) for cmd, actual in zip(commanded_positions, simulated_positions)]
        ax3.plot(t[:len(position_errors)], position_errors, 'g-', label='Position Error', linewidth=2)
        ax3.set_xlabel('Time (s)')
        ax3.set_ylabel('Error (rad)')
        ax3.set_title('Tracking Error')
        ax3.legend()
        ax3.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    print("\nAnalysis:")
    print("- The PID controller tracks the desired trajectory with reasonable accuracy")
    print("- Position error decreases over time as the controller adapts")
    print("- Velocity profile shows smooth motion with proper acceleration/deceleration")
    print("- Tracking error could be reduced with better PID tuning")


def run_exercise_2():
    """
    Exercise 2: Path planning with obstacle avoidance and trajectory execution.
    """
    print("\nExercise 2: Path Planning with Obstacle Avoidance")
    print("=" * 50)
    print("In this exercise, we'll plan a path around obstacles and execute it.")
    print()

    # Initialize components
    robot = HumanoidRobot(dt=0.05)  # Larger time step for faster simulation
    path_planner = PathPlanner()
    traj_gen = TrajectoryGenerator(dt=0.05)

    # Add obstacles to environment
    path_planner.add_obstacle([1.0, 0.0], 0.5)  # Obstacle at (1,0) with radius 0.5
    path_planner.add_obstacle([2.0, 1.0], 0.4)  # Obstacle at (2,1) with radius 0.4
    path_planner.add_obstacle([0.5, -1.0], 0.6) # Obstacle at (0.5,-1) with radius 0.6

    # Define start and goal positions
    start_pos = np.array([-2.0, -2.0])
    goal_pos = np.array([3.0, 2.0])

    print(f"Planning path from {start_pos} to {goal_pos} with obstacles...")
    print("Obstacles at: (1.0, 0.0), (2.0, 1.0), (0.5, -1.0)")

    # Plan path using RRT
    waypoints = path_planner.rrt_path(start_pos, goal_pos, max_iter=2000)

    if waypoints is None:
        print("Failed to find a path! Try adjusting obstacles or parameters.")
        return

    print(f"Found path with {len(waypoints)} waypoints")
    print(f"Path distance: {sum(np.linalg.norm(np.array(waypoints[i])-np.array(waypoints[i-1])) for i in range(1, len(waypoints))):.2f} units")

    # Generate smooth trajectory from waypoints
    print("Generating smooth trajectory from waypoints...")
    t, pos_traj, vel_traj, acc_traj = traj_gen.spline_trajectory(waypoints, duration_per_segment=0.5)

    if pos_traj is None:
        print("Failed to generate trajectory from waypoints.")
        return

    print(f"Generated trajectory with {len(pos_traj)} points over {t[-1]:.2f} seconds")

    # Simulate path following
    robot_positions = [start_pos.copy()]
    robot_com_positions = [robot.com_pos[:2].copy()]

    print("Simulating path following behavior...")

    # PID controllers for X and Y position tracking
    pid_x = PIDController(kp=3.0, ki=0.2, kd=0.1, dt=0.05)
    pid_y = PIDController(kp=3.0, ki=0.2, kd=0.1, dt=0.05)

    for i in range(len(t)):
        # Get desired position at this time step
        if i < len(pos_traj):
            desired_pos = pos_traj[i][:2]  # Only take x,y components
        else:
            desired_pos = pos_traj[-1][:2]

        # Get current robot position
        current_pos = robot_positions[-1] if len(robot_positions) > 0 else start_pos

        # Calculate control inputs for each axis
        control_x = pid_x.update(desired_pos[0], current_pos[0])
        control_y = pid_y.update(desired_pos[1], current_pos[1])

        # Update robot position (simplified - in a real system, this would involve full dynamics)
        new_pos = current_pos + np.array([control_x, control_y]) * 0.05  # Scale by time step

        # Update robot's COM for balance simulation
        robot.com_pos[0] = new_pos[0]
        robot.com_pos[1] = new_pos[1]

        robot_positions.append(new_pos.copy())
        robot_com_positions.append(robot.com_pos[:2].copy())

        # Print progress periodically
        if i % 100 == 0:
            progress = (i / len(t)) * 100
            print(f"  Simulation progress: {progress:.1f}% - Current position: {new_pos[0]:.2f}, {new_pos[1]:.2f}")

    robot_positions = np.array(robot_positions[:-1])  # Remove the extra appended position
    robot_com_positions = np.array(robot_com_positions)

    print(f"Path following simulation completed with {len(robot_positions)} steps")
    final_dist = np.linalg.norm(robot_positions[-1] - goal_pos)
    print(f"Final distance to goal: {final_dist:.3f} units")

    # Plot results
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    # Plot 1: Path planning results
    ax1.set_xlim(-4, 4)
    ax1.set_ylim(-4, 4)
    ax1.set_aspect('equal')
    ax1.set_title('Path Planning Results')
    ax1.set_xlabel('X (units)')
    ax1.set_ylabel('Y (units)')

    # Plot obstacles
    for i, obs in enumerate(path_planner.obstacles):
        circle = plt.Circle(obs['center'], obs['radius'], color='red', alpha=0.3, label=f'Obstacle {i+1}')
        ax1.add_patch(circle)

    # Plot planned path
    if waypoints is not None:
        wp_array = np.array(waypoints)
        ax1.plot(wp_array[:, 0], wp_array[:, 1], 'b--', linewidth=2, label='Planned Path')
        ax1.scatter(wp_array[0, 0], wp_array[0, 1], color='green', s=100, label='Start', zorder=5)
        ax1.scatter(wp_array[-1, 0], wp_array[-1, 1], color='red', s=100, label='Goal', zorder=5)

    # Plot robot path
    if len(robot_positions) > 0:
        ax1.plot(robot_positions[:, 0], robot_positions[:, 1], 'g-', linewidth=2, label='Robot Path', alpha=0.7)
        ax1.scatter(robot_positions[0, 0], robot_positions[0, 1], color='yellow', s=50, label='Robot Start', zorder=4)
        ax1.scatter(robot_positions[-1, 0], robot_positions[-1, 1], color='orange', s=50, label='Robot End', zorder=4)

    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # Plot 2: Trajectory details
    ax2.set_xlim(-4, 4)
    ax2.set_ylim(-4, 4)
    ax2.set_aspect('equal')
    ax2.set_title('Trajectory Execution Detail')
    ax2.set_xlabel('X (units)')
    ax2.set_ylabel('Y (units)')

    # Plot the same as before but zoomed in on the execution
    for i, obs in enumerate(path_planner.obstacles):
        circle = plt.Circle(obs['center'], obs['radius'], color='red', alpha=0.3)
        ax2.add_patch(circle)

    # Plot planned vs executed paths
    if len(robot_positions) > 0 and waypoints is not None:
        # Show the planned path
        wp_array = np.array(waypoints)
        ax2.plot(wp_array[:, 0], wp_array[:, 1], 'b--', linewidth=2, label='Planned Path', alpha=0.7)

        # Show the actual robot path
        ax2.plot(robot_positions[:, 0], robot_positions[:, 1], 'g-', linewidth=2, label='Executed Path', alpha=0.8)

        # Show the COM path
        ax2.plot(robot_com_positions[:, 0], robot_com_positions[:, 1], 'c:', linewidth=1, label='CoM Path', alpha=0.6)

    ax2.scatter(start_pos[0], start_pos[1], color='green', s=100, label='Start', zorder=5)
    ax2.scatter(goal_pos[0], goal_pos[1], color='red', s=100, label='Goal', zorder=5)
    ax2.scatter(robot_positions[0, 0], robot_positions[0, 1], color='yellow', s=50, label='Robot Start', zorder=4)
    ax2.scatter(robot_positions[-1, 0], robot_positions[-1, 1], color='orange', s=50, label='Robot End', zorder=4)

    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    print("\nAnalysis:")
    print(f"- Successfully planned a path around {len(path_planner.obstacles)} obstacles")
    print(f"- Robot followed the path and reached near the goal (error: {final_dist:.3f} units)")
    print("- The robot's center of mass stayed relatively stable during motion")
    print("- Obstacle avoidance was achieved through the path planning algorithm")
    print("- PID controllers helped maintain path following accuracy")


def compare_planning_algorithms():
    """
    Compare different path planning algorithms.
    """
    print("\nComparison of Path Planning Algorithms")
    print("=" * 45)
    print("\nA* Algorithm:")
    print("  Pros: Optimal solution, complete, suitable for grid maps")
    print("  Cons: High computational cost, memory usage, not suitable for continuous spaces")
    print("  Best for: Known static environments with grid-based representation")

    print("\nRRT (Rapidly-exploring Random Tree):")
    print("  Pros: Probabilistically complete, good for high-dimensional spaces")
    print("  Cons: Random nature, no optimality guarantee, can produce jerky paths")
    print("  Best for: High-dimensional spaces with complex constraints")

    print("\nRRT* (Optimal RRT):")
    print("  Pros: Asymptotically optimal, maintains RRT benefits")
    print("  Cons: More computationally expensive than basic RRT")
    print("  Best for: Need optimal solution in high-dimensional spaces")

    print("\nPotential Fields:")
    print("  Pros: Fast computation, local minima avoidance with modifications")
    print("  Cons: Can get trapped in local minima, oscillation in narrow corridors")
    print("  Best for: Real-time applications with simple obstacle avoidance")

    print("\nSpline-based Methods:")
    print("  Pros: Smooth paths, continuous curvature, easily parameterized")
    print("  Cons: Requires path topology, not good for complex obstacle layouts")
    print("  Best for: Following predetermined paths with smooth motion")


def analyze_trajectory_generation():
    """
    Analyze different trajectory generation methods.
    """
    print("\nAnalysis of Trajectory Generation Methods")
    print("=" * 45)

    print("\nPolynomial Trajectories:")
    print("  - Cubic: Smooth velocity, discontinuous acceleration")
    print("  - Quintic: Smooth velocity and acceleration, continuous jerk")
    print("  - Advantages: Precise control of boundary conditions")
    print("  - Disadvantages: Fixed duration, not adaptable to disturbances")

    print("\nSpline-based Trajectories:")
    print("  - Cubic splines: Smooth curves through waypoints")
    print("  - Bézier curves: Control points provide intuitive shaping")
    print("  - Advantages: Smooth paths through multiple points")
    print("  - Disadvantages: May not meet velocity/acceleration constraints")

    print("\nOptimization-based Trajectories:")
    print("  - Minimum jerk: Smoothest possible motion")
    print("  - Time-optimal: Fastest execution under constraints")
    print("  - Advantages: Explicitly handles constraints")
    print("  - Disadvantages: Computationally expensive")

    print("\nCriteria for Selection:")
    print("  - Execution time constraints: Real-time vs. pre-planned")
    print("  - Smoothness requirements: Patient human interaction vs. fast pick/place")
    print("  - Constraint complexity: Simple bounds vs. complex dynamics")
    print("  - Computational resources: Embedded system vs. high-performance computing")


def main():
    """Run the trajectory planning and control simulation exercises."""
    print("Humanoid Robot Trajectory Planning and Control Simulation")
    print("=" * 60)
    print("This simulation demonstrates path planning, trajectory generation,")
    print("and control techniques for humanoid robots.")
    print()

    # Run Exercise 1: Point-to-point trajectory
    run_exercise_1()

    # Run Exercise 2: Path planning with obstacles
    run_exercise_2()

    # Provide analysis of algorithms
    compare_planning_algorithms()
    analyze_trajectory_generation()

    print("\n" + "="*60)
    print("Key Takeaways:")
    print("1. Trajectory planning connects path planning with smooth motion execution")
    print("2. Polynomial trajectories provide smooth, predictable motion")
    print("3. PID control enables accurate tracking of desired trajectories")
    print("4. Path planning algorithms have different strengths for various scenarios")
    print("5. Obstacle avoidance requires balancing optimality with safety")
    print("6. Real-time control must balance performance with computational limits")
    print("="*60)


if __name__ == "__main__":
    main()