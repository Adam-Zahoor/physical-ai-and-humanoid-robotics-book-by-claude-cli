#!/usr/bin/env python3
"""
Chapter 5: Decision-Making Algorithms for Humanoid Robots
This example demonstrates various decision-making algorithms used in humanoid robots.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.spatial.distance import cdist
import random
import time
from collections import deque
import heapq
import math


class RobotEnvironment:
    """
    A simulated environment for the humanoid robot with obstacles, goals, and dynamic elements.
    """

    def __init__(self, width=20, height=20):
        """
        Initialize the environment.

        Args:
            width: Width of the environment in meters
            height: Height of the environment in meters
        """
        self.width = width
        self.height = height
        self.robot_pos = np.array([2.0, 2.0])  # Starting position
        self.goal_pos = np.array([18.0, 18.0])  # Goal position
        self.obstacles = [
            {'pos': np.array([8.0, 8.0]), 'radius': 2.0},
            {'pos': np.array([12.0, 6.0]), 'radius': 1.5},
            {'pos': np.array([6.0, 14.0]), 'radius': 2.5},
            {'pos': np.array([15.0, 12.0]), 'radius': 1.8}
        ]
        self.dynamic_obstacles = [
            {'pos': np.array([10.0, 10.0]), 'velocity': np.array([0.1, 0.05]), 'radius': 1.0}
        ]
        self.sensor_range = 5.0  # Sensor range in meters
        self.time = 0.0

    def update_dynamic_obstacles(self, dt=0.1):
        """Update positions of dynamic obstacles."""
        for obs in self.dynamic_obstacles:
            obs['pos'] += obs['velocity'] * dt

            # Bounce off walls
            if obs['pos'][0] <= obs['radius'] or obs['pos'][0] >= self.width - obs['radius']:
                obs['velocity'][0] *= -1
            if obs['pos'][1] <= obs['radius'] or obs['pos'][1] >= self.height - obs['radius']:
                obs['velocity'][1] *= -1

    def is_valid_position(self, pos):
        """Check if a position is valid (not colliding with obstacles)."""
        for obs in self.obstacles + self.dynamic_obstacles:
            dist = np.linalg.norm(pos - obs['pos'])
            if dist < obs['radius']:
                return False
        return True

    def get_sensor_data(self):
        """Get sensor data from the robot's current position."""
        # Simulate sensor readings for nearby obstacles
        sensed_obstacles = []
        for obs in self.obstacles + self.dynamic_obstacles:
            dist = np.linalg.norm(self.robot_pos - obs['pos'])
            if dist < self.sensor_range:
                sensed_obstacles.append({
                    'pos': obs['pos'],
                    'radius': obs['radius'],
                    'distance': dist,
                    'angle': math.atan2(obs['pos'][1] - self.robot_pos[1],
                                      obs['pos'][0] - self.robot_pos[0])
                })

        return {
            'obstacles': sensed_obstacles,
            'goal_direction': self.goal_pos - self.robot_pos,
            'goal_distance': np.linalg.norm(self.goal_pos - self.robot_pos),
            'robot_position': self.robot_pos.copy()
        }


class DecisionMaker:
    """
    A class that implements various decision-making algorithms for humanoid robots.
    """

    def __init__(self, environment):
        """
        Initialize the decision maker.

        Args:
            environment: RobotEnvironment instance
        """
        self.env = environment
        self.last_decision_time = 0
        self.decision_interval = 0.5  # Make decisions every 0.5 seconds
        self.action_history = deque(maxlen=10)
        self.utility_weights = {
            'reach_goal': 1.0,
            'avoid_collision': 2.0,
            'energy_efficiency': 0.5,
            'safety_margin': 1.5
        }

    def potential_field_method(self, sensor_data):
        """
        Potential field method for obstacle avoidance and goal seeking.
        """
        attractive_force = np.zeros(2)
        repulsive_force = np.zeros(2)

        # Attractive force toward goal
        goal_vec = sensor_data['goal_direction']
        goal_dist = sensor_data['goal_distance']

        if goal_dist > 0:
            # Normalize and scale
            attractive_force = 0.5 * goal_vec / goal_dist  # Scale down to prevent overshooting

        # Repulsive forces from obstacles
        for obs in sensor_data['obstacles']:
            obs_vec = self.env.robot_pos - obs['pos']  # From obstacle to robot
            obs_dist = max(obs['distance'], 0.1)  # Avoid division by zero

            if obs_dist < 3.0:  # Only consider nearby obstacles
                # Repulsive force magnitude increases as distance decreases
                repulsion_strength = 2.0 * (1.0/obs_dist - 1.0/3.0) * (1.0/obs_dist**2)
                repulsive_force += repulsion_strength * (obs_vec / obs_dist)

        # Combine forces
        total_force = attractive_force + repulsive_force

        # Normalize and scale to reasonable velocity
        force_norm = np.linalg.norm(total_force)
        if force_norm > 0:
            desired_velocity = (total_force / force_norm) * min(force_norm, 1.0)
        else:
            desired_velocity = np.array([0.0, 0.0])

        return desired_velocity

    def utility_theory_decision(self, sensor_data):
        """
        Decision making using utility theory to evaluate possible actions.
        """
        # Define possible actions (directions to move)
        possible_angles = np.linspace(0, 2*np.pi, 16, endpoint=False)
        best_action = None
        best_utility = float('-inf')

        for angle in possible_angles:
            # Calculate resulting position for this action
            action_vector = np.array([np.cos(angle), np.sin(angle)])
            proposed_pos = self.env.robot_pos + action_vector * 0.5  # Move 0.5m

            # Calculate utility for this action
            utility = self.calculate_action_utility(proposed_pos, sensor_data)

            if utility > best_utility:
                best_utility = utility
                best_action = action_vector * 0.5  # Scale to appropriate speed

        return best_action if best_action is not None else np.array([0.0, 0.0])

    def calculate_action_utility(self, proposed_pos, sensor_data):
        """
        Calculate utility of a proposed action based on multiple factors.
        """
        utility = 0.0

        # Factor 1: Progress toward goal (higher utility for closer to goal)
        new_goal_distance = np.linalg.norm(sensor_data['goal_direction'] - (proposed_pos - self.env.robot_pos))
        current_goal_distance = sensor_data['goal_distance']
        if new_goal_distance < current_goal_distance:
            utility += self.utility_weights['reach_goal'] * (current_goal_distance - new_goal_distance)

        # Factor 2: Collision avoidance (penalty for getting too close to obstacles)
        min_obs_dist = float('inf')
        for obs in sensor_data['obstacles']:
            dist = np.linalg.norm(proposed_pos - obs['pos'])
            min_obs_dist = min(min_obs_dist, dist)

            # Significant penalty for getting too close
            if dist < 1.0:
                utility -= self.utility_weights['avoid_collision'] * (1.0 - dist)

        # Factor 3: Energy efficiency (prefer straighter paths)
        # This is a simplified model - in reality, would consider actual energy consumption
        utility -= self.utility_weights['energy_efficiency'] * 0.1  # Small penalty for any movement

        # Factor 4: Safety margin (prefer positions with more clearance from obstacles)
        if min_obs_dist > 0:
            utility += self.utility_weights['safety_margin'] * min(1.0, min_obs_dist / 3.0)

        return utility

    def fuzzy_logic_decision(self, sensor_data):
        """
        Decision making using fuzzy logic principles.
        """
        # Define fuzzy membership functions for different conditions

        # Calculate distance to nearest obstacle
        min_obs_dist = float('inf')
        for obs in sensor_data['obstacles']:
            min_obs_dist = min(min_obs_dist, obs['distance'])

        # Calculate angle to goal
        goal_angle = math.atan2(sensor_data['goal_direction'][1],
                               sensor_data['goal_direction'][0])

        # Calculate robot's current facing direction (simplified as last movement direction)
        if len(self.action_history) > 0:
            last_action = self.action_history[-1]
            current_facing = math.atan2(last_action[1], last_action[0])
        else:
            current_facing = goal_angle

        # Calculate difference between desired and current direction
        angle_diff = abs(goal_angle - current_facing)
        angle_diff = min(angle_diff, 2*np.pi - angle_diff)  # Normalize to [0, π]

        # Fuzzy membership functions
        def obstacle_close(dist):
            """Membership function for 'close to obstacle'."""
            if dist <= 1.0:
                return 1.0
            elif dist >= 3.0:
                return 0.0
            else:
                return (3.0 - dist) / 2.0

        def goal_aligned(angle_diff):
            """Membership function for 'aligned with goal'."""
            if angle_diff <= np.pi/6:  # 30 degrees
                return 1.0
            elif angle_diff >= np.pi/2:  # 90 degrees
                return 0.0
            else:
                return (np.pi/2 - angle_diff) / (np.pi/2 - np.pi/6)

        # Calculate membership degrees
        close_to_obstacle = obstacle_close(min_obs_dist)
        aligned_with_goal = goal_aligned(angle_diff)

        # Fuzzy rules
        # Rule 1: If close to obstacle AND aligned with goal, turn away moderately
        rule1_activation = min(close_to_obstacle, aligned_with_goal)

        # Rule 2: If close to obstacle AND not aligned with goal, turn away sharply
        rule2_activation = min(close_to_obstacle, 1.0 - aligned_with_goal)

        # Rule 3: If not close to obstacle AND aligned with goal, move forward
        rule3_activation = min(1.0 - close_to_obstacle, aligned_with_goal)

        # Calculate resulting action
        action = np.array([0.0, 0.0])

        if rule1_activation > 0:
            # Turn away moderately
            avoidance_angle = goal_angle + np.pi/2  # Perpendicular to goal direction
            action += rule1_activation * 0.3 * np.array([np.cos(avoidance_angle), np.sin(avoidance_angle)])

        if rule2_activation > 0:
            # Turn away sharply
            avoidance_angle = goal_angle + np.pi  # Away from goal direction
            action += rule2_activation * 0.5 * np.array([np.cos(avoidance_angle), np.sin(avoidance_angle)])

        if rule3_activation > 0:
            # Move toward goal
            action += rule3_activation * 0.8 * np.array([np.cos(goal_angle), np.sin(goal_angle)])

        return action

    def monte_carlo_tree_search(self, sensor_data, num_simulations=50):
        """
        Decision making using Monte Carlo Tree Search for planning.
        Simplified version for demonstration purposes.
        """
        # For this example, we'll simulate a simplified MCTS approach
        # In a real implementation, this would involve building a search tree

        best_action = None
        best_value = float('-inf')

        # Consider several possible action sequences
        for _ in range(num_simulations):
            # Randomly sample an action
            angle = random.uniform(0, 2 * np.pi)
            action = 0.5 * np.array([np.cos(angle), np.sin(angle)])

            # Simulate the outcome of this action
            simulated_pos = self.env.robot_pos + action
            value = self.simulate_action_value(simulated_pos, sensor_data)

            if value > best_value:
                best_value = value
                best_action = action

        return best_action if best_action is not None else np.array([0.0, 0.0])

    def simulate_action_value(self, pos, sensor_data):
        """
        Simulate the value of taking an action to a position.
        """
        # Calculate value based on proximity to goal and obstacles
        goal_dist = np.linalg.norm(self.env.goal_pos - pos)
        min_obs_dist = float('inf')

        for obs in self.env.obstacles + self.env.dynamic_obstacles:
            dist = np.linalg.norm(pos - obs['pos'])
            min_obs_dist = min(min_obs_dist, dist)

        # Value is higher when closer to goal and farther from obstacles
        value = -goal_dist  # Higher value for closer to goal
        if min_obs_dist < 2.0:
            value -= 10 * (2.0 - min_obs_dist)  # Penalty for being close to obstacles

        return value

    def make_decision(self, sensor_data, method='utility'):
        """
        Make a decision using the specified method.

        Args:
            sensor_data: Dictionary containing sensor information
            method: Decision making method ('potential_field', 'utility', 'fuzzy', 'mcts')

        Returns:
            Action vector [dx, dy] representing desired movement
        """
        if method == 'potential_field':
            action = self.potential_field_method(sensor_data)
        elif method == 'utility':
            action = self.utility_theory_decision(sensor_data)
        elif method == 'fuzzy':
            action = self.fuzzy_logic_decision(sensor_data)
        elif method == 'mcts':
            action = self.monte_carlo_tree_search(sensor_data)
        else:
            raise ValueError(f"Unknown decision method: {method}")

        # Store action in history
        self.action_history.append(action)

        return action


class PathPlanner:
    """
    A simple path planner using A* algorithm.
    """

    def __init__(self, env_width=20, env_height=20, resolution=1.0):
        """
        Initialize the path planner.

        Args:
            env_width: Width of environment
            env_height: Height of environment
            resolution: Resolution of the grid (meters per cell)
        """
        self.resolution = resolution
        self.grid_width = int(env_width / resolution)
        self.grid_height = int(env_height / resolution)
        self.grid = np.zeros((self.grid_height, self.grid_width))

    def world_to_grid(self, pos):
        """Convert world coordinates to grid coordinates."""
        grid_x = int(pos[0] / self.resolution)
        grid_y = int(pos[1] / self.resolution)
        return (grid_x, grid_y)

    def grid_to_world(self, grid_pos):
        """Convert grid coordinates to world coordinates."""
        world_x = grid_pos[0] * self.resolution + self.resolution / 2
        world_y = grid_pos[1] * self.resolution + self.resolution / 2
        return np.array([world_x, world_y])

    def is_valid_cell(self, grid_pos):
        """Check if a grid cell is valid (within bounds and not occupied)."""
        x, y = grid_pos
        if x < 0 or x >= self.grid_width or y < 0 or y >= self.grid_height:
            return False
        return self.grid[y, x] == 0  # 0 means free, 1 means occupied

    def get_neighbors(self, grid_pos):
        """Get valid neighboring cells."""
        x, y = grid_pos
        neighbors = []

        # 8-connected neighborhood
        for dx in [-1, 0, 1]:
            for dy in [-1, 0, 1]:
                if dx == 0 and dy == 0:
                    continue  # Skip current cell
                neighbor = (x + dx, y + dy)
                if self.is_valid_cell(neighbor):
                    # Calculate cost (diagonal movement costs more)
                    cost = math.sqrt(2) if dx != 0 and dy != 0 else 1.0
                    neighbors.append((neighbor, cost))

        return neighbors

    def heuristic(self, pos1, pos2):
        """Calculate heuristic distance between two grid positions."""
        return math.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)

    def a_star(self, start_pos, goal_pos, obstacles):
        """
        A* path planning algorithm.

        Args:
            start_pos: Starting position in world coordinates
            goal_pos: Goal position in world coordinates
            obstacles: List of obstacle dictionaries

        Returns:
            List of waypoints in world coordinates, or None if no path found
        """
        # Update grid with obstacles
        self.update_grid_with_obstacles(obstacles)

        # Convert to grid coordinates
        start_grid = self.world_to_grid(start_pos)
        goal_grid = self.world_to_grid(goal_pos)

        # Check if start or goal positions are valid
        if not self.is_valid_cell(start_grid) or not self.is_valid_cell(goal_grid):
            return None

        # A* algorithm
        open_set = [(0, start_grid)]  # (f_score, position)
        came_from = {}
        g_score = {start_grid: 0}
        f_score = {start_grid: self.heuristic(start_grid, goal_grid)}

        visited = set()

        while open_set:
            current = heapq.heappop(open_set)[1]

            if current == goal_grid:
                # Reconstruct path
                path = []
                while current in came_from:
                    path.append(self.grid_to_world(current))
                    current = came_from[current]
                path.append(self.grid_to_world(start_grid))
                path.reverse()
                return path

            visited.add(current)

            for neighbor, cost in self.get_neighbors(current):
                if neighbor in visited:
                    continue

                tentative_g_score = g_score[current] + cost

                if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g_score
                    f_score[neighbor] = tentative_g_score + self.heuristic(neighbor, goal_grid)

                    # Add to open set if not already there
                    if neighbor not in [item[1] for item in open_set]:
                        heapq.heappush(open_set, (f_score[neighbor], neighbor))

        # No path found
        return None

    def update_grid_with_obstacles(self, obstacles):
        """Update the grid with current obstacle positions."""
        self.grid.fill(0)  # Clear the grid

        for obs in obstacles:
            obs_pos = obs['pos']
            obs_radius = obs['radius']

            # Calculate grid bounds for the obstacle
            min_x = max(0, int((obs_pos[0] - obs_radius) / self.resolution))
            max_x = min(self.grid_width, int((obs_pos[0] + obs_radius) / self.resolution) + 1)
            min_y = max(0, int((obs_pos[1] - obs_radius) / self.resolution))
            max_y = min(self.grid_height, int((obs_pos[1] + obs_radius) / self.resolution) + 1)

            # Mark cells as occupied
            for x in range(min_x, max_x):
                for y in range(min_y, max_y):
                    cell_center = self.grid_to_world((x, y))
                    if np.linalg.norm(cell_center - obs_pos) <= obs_radius:
                        self.grid[y, x] = 1


def run_decision_making_demo():
    """
    Run a demonstration of different decision-making algorithms.
    """
    print("Humanoid Robot Decision-Making Algorithms Demo")
    print("=" * 50)
    print("This demo shows various decision-making approaches for humanoid robots:")
    print("- Potential Field Method: Combines attractive and repulsive forces")
    print("- Utility Theory: Evaluates actions based on multiple utility factors")
    print("- Fuzzy Logic: Uses fuzzy membership functions for decision making")
    print("- Monte Carlo Tree Search: Simulates possible futures to make decisions")
    print()

    # Create environment and decision maker
    env = RobotEnvironment(width=20, height=20)
    decision_maker = DecisionMaker(env)
    path_planner = PathPlanner(env_width=20, env_height=20)

    # Define methods to compare
    methods = ['potential_field', 'utility', 'fuzzy', 'mcts']
    method_names = ['Potential Field', 'Utility Theory', 'Fuzzy Logic', 'MCTS']

    # Store trajectories for comparison
    trajectories = {method: [] for method in methods}

    print("Running simulation for each decision-making method...")
    print()

    for method_idx, method in enumerate(methods):
        print(f"Simulating with {method_names[method_idx]} method...")

        # Reset environment for this method
        env.robot_pos = np.array([2.0, 2.0])
        env.time = 0.0

        trajectory = [env.robot_pos.copy()]
        dt = 0.1  # 100ms time step
        max_steps = 500  # Maximum steps to prevent infinite loops

        for step in range(max_steps):
            # Update dynamic obstacles
            env.update_dynamic_obstacles(dt)

            # Get sensor data
            sensor_data = env.get_sensor_data()

            # Make decision
            action = decision_maker.make_decision(sensor_data, method=method)

            # Update robot position
            env.robot_pos += action * dt / 0.5  # Scale to reasonable speed

            # Check if reached goal
            if np.linalg.norm(env.robot_pos - env.goal_pos) < 1.0:
                print(f"  Goal reached in {step * dt:.1f} seconds!")
                break

            # Store position
            trajectory.append(env.robot_pos.copy())

            # Update time
            env.time += dt

            # Progress update
            if step % 100 == 0:
                dist_to_goal = np.linalg.norm(env.robot_pos - env.goal_pos)
                print(f"  Step {step}: Distance to goal: {dist_to_goal:.2f}m")

        trajectories[method] = trajectory
        print(f"  Completed with {len(trajectory)} steps")
        print()

    # Create visualization
    fig, axes = plt.subplots(2, 2, figsize=(15, 15))
    axes = axes.flatten()

    for idx, (method, trajectory) in enumerate(trajectories.items()):
        ax = axes[idx]

        # Plot environment
        ax.set_xlim(0, env.width)
        ax.set_ylim(0, env.height)
        ax.set_aspect('equal')
        ax.set_title(f'{method_names[idx]}\nPath Length: {len(trajectory)} steps')

        # Plot obstacles
        for obs in env.obstacles:
            circle = plt.Circle(obs['pos'], obs['radius'], color='red', alpha=0.5)
            ax.add_patch(circle)

        for obs in env.dynamic_obstacles:
            circle = plt.Circle(obs['pos'], obs['radius'], color='orange', alpha=0.5)
            ax.add_patch(circle)

        # Plot start and goal
        ax.plot(env.robot_pos[0], env.robot_pos[1], 'go', markersize=10, label='Start')
        ax.plot(env.goal_pos[0], env.goal_pos[1], 'ro', markersize=10, label='Goal')

        # Plot trajectory
        traj_array = np.array(trajectory)
        ax.plot(traj_array[:, 0], traj_array[:, 1], 'b-', linewidth=2, alpha=0.7, label='Path')
        ax.scatter(traj_array[0, 0], traj_array[0, 1], c='green', s=100, zorder=5, label='Start')
        ax.scatter(traj_array[-1, 0], traj_array[-1, 1], c='red', s=100, zorder=5, label='End')

        ax.legend()
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

    # Print comparison statistics
    print("Decision-Making Method Comparison:")
    print("-" * 40)
    for method, trajectory in trajectories.items():
        path_length = len(trajectory)
        final_dist = np.linalg.norm(trajectory[-1] - env.goal_pos) if trajectory else float('inf')

        print(f"{method_names[list(trajectories.keys()).index(method)]}:")
        print(f"  - Path length: {path_length} steps")
        print(f"  - Final distance to goal: {final_dist:.2f}m")
        print(f"  - Success: {'Yes' if final_dist < 1.0 else 'No'}")
        print()


def analyze_decision_methods():
    """
    Provide analysis of different decision-making methods.
    """
    print("Analysis of Decision-Making Methods")
    print("=" * 40)

    print("\n1. Potential Field Method:")
    print("   Pros: Simple to implement, real-time capable, smooth motions")
    print("   Cons: Can get stuck in local minima, difficult to tune parameters")
    print("   Best for: Simple obstacle avoidance with clear goal direction")

    print("\n2. Utility Theory:")
    print("   Pros: Systematic approach, handles multiple objectives, interpretable")
    print("   Cons: Requires careful weight tuning, computationally intensive")
    print("   Best for: Situations with multiple competing objectives")

    print("\n3. Fuzzy Logic:")
    print("   Pros: Handles uncertainty well, intuitive rule-based approach")
    print("   Cons: Rule design can be challenging, limited scalability")
    print("   Best for: Situations with imprecise or uncertain information")

    print("\n4. Monte Carlo Tree Search:")
    print("   Pros: Considers future consequences, adapts to environment")
    print("   Cons: Computationally expensive, complex to implement")
    print("   Best for: Complex planning with uncertain outcomes")

    print("\nSelection Guidelines:")
    print("- For real-time obstacle avoidance: Potential Field or Fuzzy Logic")
    print("- For multi-objective decision making: Utility Theory")
    print("- For complex planning: MCTS or similar search methods")
    print("- For learning and adaptation: Reinforcement learning approaches")


def main():
    """Run the decision-making algorithms demonstration."""
    run_decision_making_demo()
    analyze_decision_methods()

    print("\n" + "="*60)
    print("Key Takeaways:")
    print("1. Different decision-making methods have different strengths")
    print("2. Choice depends on computational resources and requirements")
    print("3. Real robots often combine multiple approaches")
    print("4. Simulation helps evaluate and tune decision-making algorithms")
    print("5. Real-time constraints significantly impact algorithm choice")
    print("="*60)


if __name__ == "__main__":
    main()