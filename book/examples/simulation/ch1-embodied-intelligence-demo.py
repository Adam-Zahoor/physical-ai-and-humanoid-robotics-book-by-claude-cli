#!/usr/bin/env python3
"""
Chapter 1: Embodied Intelligence Demo
This simple simulation demonstrates the concept of embodied intelligence by showing
how a virtual robot must navigate physical constraints in a simulated environment.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
import time

class SimpleRobot:
    """A simple 2D robot to demonstrate embodied intelligence concepts."""

    def __init__(self, x=0, y=0, heading=0):
        """
        Initialize robot at position (x, y) with heading (in radians)
        """
        self.x = x
        self.y = y
        self.heading = heading  # Robot's orientation in radians
        self.speed = 0.1  # Movement speed
        self.sensor_range = 1.0  # Sensor range for detecting obstacles
        self.radius = 0.1  # Robot size

    def move(self, distance):
        """Move the robot forward by distance in its current heading direction."""
        self.x += distance * np.cos(self.heading)
        self.y += distance * np.sin(self.heading)

    def rotate(self, angle):
        """Rotate the robot by angle (in radians)."""
        self.heading += angle

    def sense(self, environment):
        """Simple sensor to detect obstacles in front of the robot."""
        # Calculate point in front of robot
        sensor_x = self.x + self.sensor_range * np.cos(self.heading)
        sensor_y = self.y + self.sensor_range * np.sin(self.heading)

        # Check for obstacles within sensor range
        for obs_x, obs_y, obs_radius in environment.obstacles:
            dist = np.sqrt((sensor_x - obs_x)**2 + (sensor_y - obs_y)**2)
            if dist < obs_radius:
                return True  # Obstacle detected
        return False  # No obstacle detected

class Environment:
    """Simple 2D environment with obstacles."""

    def __init__(self):
        self.obstacles = [
            # (x, y, radius) for circular obstacles
            (2.0, 1.0, 0.3),  # Obstacle at (2, 1) with radius 0.3
            (3.0, 2.0, 0.4),  # Obstacle at (3, 2) with radius 0.4
            (1.5, 3.0, 0.25), # Obstacle at (1.5, 3) with radius 0.25
        ]

        # Define boundaries (x, y, width, height)
        self.boundaries = [
            (-0.5, -0.5, 5.0, 0.5),   # Bottom
            (-0.5, 4.5, 5.0, 0.5),    # Top
            (-0.5, -0.5, 0.5, 5.0),   # Left
            (4.5, -0.5, 0.5, 5.0),    # Right
        ]

        # Define goal location
        self.goal = (4.0, 4.0)

    def is_in_collision(self, robot):
        """Check if robot is in collision with any obstacles."""
        for obs_x, obs_y, obs_radius in self.obstacles:
            dist = np.sqrt((robot.x - obs_x)**2 + (robot.y - obs_y)**2)
            if dist < (obs_radius + robot.radius):
                return True
        return False

class SimpleController:
    """A simple controller demonstrating embodied intelligence."""

    def __init__(self):
        self.state = "FORWARD"  # Current behavior state
        self.avoid_steps = 0    # Counter for avoidance behavior

    def update(self, robot, environment):
        """Update robot behavior based on sensor input and current state."""
        obstacle_ahead = robot.sense(environment)

        if self.state == "FORWARD":
            if obstacle_ahead:
                # Switch to avoidance behavior
                self.state = "AVOID"
                self.avoid_steps = 0
                # Turn to avoid obstacle
                robot.rotate(np.pi / 4)  # Turn 45 degrees
            else:
                # Continue moving forward
                robot.move(robot.speed)

        elif self.state == "AVOID":
            # Move forward while avoiding
            robot.move(robot.speed)
            self.avoid_steps += 1

            # After a few steps, try to return to goal direction
            if self.avoid_steps > 10:
                self.state = "RETURN"

        elif self.state == "RETURN":
            # Calculate direction to goal
            dx = environment.goal[0] - robot.x
            dy = environment.goal[1] - robot.y
            goal_heading = np.arctan2(dy, dx)

            # Adjust robot heading toward goal
            heading_diff = goal_heading - robot.heading
            # Normalize angle difference to [-pi, pi]
            while heading_diff > np.pi:
                heading_diff -= 2 * np.pi
            while heading_diff < -np.pi:
                heading_diff += 2 * np.pi

            # Make small adjustment toward goal
            robot.rotate(0.1 * np.sign(heading_diff))
            robot.move(robot.speed)

            # Check if we can go back to forward mode
            if not obstacle_ahead and abs(heading_diff) < 0.2:
                self.state = "FORWARD"

def run_simulation():
    """Run the embodied intelligence demonstration."""
    print("Starting Embodied Intelligence Demo")
    print("This simulation shows how a simple robot must navigate")
    print("physical constraints and react to its environment in real-time.")
    print()

    # Create environment and robot
    env = Environment()
    robot = SimpleRobot(x=0.5, y=0.5, heading=np.pi/4)  # Start near bottom-left, heading northeast
    controller = SimpleController()

    # Set up visualization
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.set_xlim(-0.5, 5)
    ax.set_ylim(-0.5, 5)
    ax.set_aspect('equal')
    ax.set_title('Embodied Intelligence Demo: Robot Navigation with Physical Constraints')
    ax.grid(True, alpha=0.3)

    # Plot initial environment
    # Draw obstacles
    for obs_x, obs_y, obs_radius in env.obstacles:
        circle = Circle((obs_x, obs_y), obs_radius, color='red', alpha=0.5)
        ax.add_patch(circle)

    # Draw boundaries
    for x, y, width, height in env.boundaries:
        rect = Rectangle((x, y), width, height, color='black', alpha=0.5)
        ax.add_patch(rect)

    # Draw goal
    goal_circle = Circle(env.goal, 0.15, color='green', alpha=0.7, label='Goal')
    ax.add_patch(goal_circle)

    # Initialize robot visualization
    robot_circle = Circle((robot.x, robot.y), robot.radius, color='blue', alpha=0.7, label='Robot')
    ax.add_patch(robot_circle)

    # Draw robot heading indicator
    heading_line = ax.plot([robot.x, robot.x + 0.3*np.cos(robot.heading)],
                          [robot.y, robot.y + 0.3*np.sin(robot.heading)],
                          'b-', linewidth=2, label='Heading')[0]

    # Store path for visualization
    path_x, path_y = [robot.x], [robot.y]
    path_line, = ax.plot(path_x, path_y, 'b--', alpha=0.5, label='Robot Path')

    ax.legend()

    # Simulation parameters
    max_steps = 500
    goal_reached = False

    print("Simulation running... (close the plot window to finish)")

    # Run simulation
    for step in range(max_steps):
        # Update robot based on controller
        controller.update(robot, env)

        # Check for collisions
        if env.is_in_collision(robot):
            print(f"Collision detected at step {step}! Position: ({robot.x:.2f}, {robot.y:.2f})")
            break

        # Check if goal is reached
        dist_to_goal = np.sqrt((robot.x - env.goal[0])**2 + (robot.y - env.goal[1])**2)
        if dist_to_goal < 0.3:  # Close enough to goal
            print(f"Goal reached at step {step}!")
            goal_reached = True
            break

        # Update visualization
        robot_circle.center = (robot.x, robot.y)
        heading_line.set_data([robot.x, robot.x + 0.3*np.cos(robot.heading)],
                             [robot.y, robot.y + 0.3*np.sin(robot.heading)])

        # Add current position to path
        path_x.append(robot.x)
        path_y.append(robot.y)
        path_line.set_data(path_x, path_y)

        # Pause for animation
        if step % 5 == 0:  # Update every 5 steps for performance
            plt.pause(0.01)

    if not goal_reached:
        print(f"Simulation ended after {max_steps} steps without reaching goal.")

    print(f"Final position: ({robot.x:.2f}, {robot.y:.2f})")
    print(f"Distance to goal: {dist_to_goal:.2f}")

    # Keep plot open
    plt.show()

    print()
    print("Key Observations:")
    print("- The robot must react in real-time to environmental constraints")
    print("- Sensorimotor integration allows the robot to adapt its behavior")
    print("- Physical constraints (obstacles) require the robot to modify its path")
    print("- The robot's 'intelligence' emerges from its interaction with the physical world")

if __name__ == "__main__":
    run_simulation()