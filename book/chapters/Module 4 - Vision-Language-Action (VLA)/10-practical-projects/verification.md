# Verification and Validation of Humanoid Robotics Systems

## Introduction

Verification and validation (V&V) are critical processes in humanoid robotics development that ensure systems perform as intended and meet safety, performance, and reliability requirements. Unlike traditional software systems, humanoid robots operate in complex physical environments where failures can have serious consequences for both the robot and humans in its vicinity. This chapter provides comprehensive guidance on verification and validation methodologies specifically tailored for humanoid robotics systems.

## Verification vs. Validation

### Verification
Verification ensures that the system is built correctly according to specifications. It answers the question: "Are we building the system right?"

### Validation
Validation ensures that the system meets user needs and requirements. It answers the question: "Are we building the right system?"

## Verification Methodologies

### 1. Unit Testing for Robotics Components

Unit testing in robotics requires special consideration for hardware-in-the-loop testing:

```python
import unittest
import numpy as np
from unittest.mock import Mock, patch
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

class TestRobotNavigation(unittest.TestCase):
    """Unit tests for robot navigation components"""

    def setUp(self):
        """Set up test fixtures before each test method."""
        self.mock_publisher = Mock()
        self.mock_subscriber = Mock()

        # Mock robot state
        self.robot_pose = Pose()
        self.robot_pose.position.x = 0.0
        self.robot_pose.position.y = 0.0
        self.robot_pose.orientation.z = 0.0

    def test_distance_calculation(self):
        """Test distance calculation between two points"""
        from math import sqrt

        def calculate_distance(p1, p2):
            return sqrt((p2.x - p1.x)**2 + (p2.y - p1.y)**2)

        point1 = type('Point', (), {'x': 0.0, 'y': 0.0})()
        point2 = type('Point', (), {'x': 3.0, 'y': 4.0})()

        distance = calculate_distance(point1, point2)
        self.assertEqual(distance, 5.0)

    def test_angle_normalization(self):
        """Test angle normalization to [-π, π] range"""
        def normalize_angle(angle):
            while angle > np.pi:
                angle -= 2 * np.pi
            while angle < -np.pi:
                angle += 2 * np.pi
            return angle

        # Test various angles
        test_cases = [
            (0, 0),
            (2*np.pi, 0),
            (3*np.pi, np.pi),
            (-2*np.pi, 0),
            (-3*np.pi, -np.pi),
            (np.pi/2, np.pi/2),
            (-np.pi/2, -np.pi/2)
        ]

        for input_angle, expected in test_cases:
            with self.subTest(input_angle=input_angle):
                result = normalize_angle(input_angle)
                self.assertAlmostEqual(result, expected, places=7)

    def test_trajectory_generation(self):
        """Test trajectory generation for smooth motion"""
        def generate_trajectory(start_pos, end_pos, steps):
            trajectory = []
            for i in range(steps + 1):
                t = i / steps
                x = start_pos[0] + (end_pos[0] - start_pos[0]) * t
                y = start_pos[1] + (end_pos[1] - start_pos[1]) * t
                trajectory.append((x, y))
            return trajectory

        start = (0.0, 0.0)
        end = (2.0, 2.0)
        steps = 4
        trajectory = generate_trajectory(start, end, steps)

        self.assertEqual(len(trajectory), 5)  # steps + 1 points
        self.assertEqual(trajectory[0], start)
        self.assertEqual(trajectory[-1], end)

        # Check that points are evenly spaced
        expected_middle = (1.0, 1.0)
        self.assertAlmostEqual(trajectory[2][0], expected_middle[0], places=1)
        self.assertAlmostEqual(trajectory[2][1], expected_middle[1], places=1)

class TestSensorProcessing(unittest.TestCase):
    """Unit tests for sensor processing components"""

    def test_laser_scan_filtering(self):
        """Test laser scan filtering for noise reduction"""
        def filter_scan(scan_ranges, min_range=0.1, max_range=10.0):
            filtered = []
            for r in scan_ranges:
                if min_range <= r <= max_range:
                    filtered.append(r)
                else:
                    filtered.append(float('inf'))  # Invalid range
            return filtered

        # Test with valid and invalid ranges
        test_scan = [0.05, 0.5, 1.0, 15.0, 2.0, -1.0]
        expected = [float('inf'), 0.5, 1.0, float('inf'), 2.0, float('inf')]

        result = filter_scan(test_scan)
        self.assertEqual(result, expected)

    def test_obstacle_detection(self):
        """Test obstacle detection from laser scan data"""
        def detect_obstacles(scan_ranges, threshold=0.5):
            obstacles = []
            for i, r in enumerate(scan_ranges):
                if 0 < r < threshold:
                    obstacles.append(i)  # Store index of obstacle
            return obstacles

        test_scan = [1.0, 0.2, 0.8, 0.1, 2.0]
        expected_obstacles = [1, 3]  # Indices where range < threshold

        result = detect_obstacles(test_scan, threshold=0.5)
        self.assertEqual(result, expected_obstacles)

    def test_sensor_fusion(self):
        """Test fusion of multiple sensor inputs"""
        def fuse_sensors(lidar_data, camera_data, weights):
            """Simple weighted average fusion"""
            if len(lidar_data) != len(camera_data):
                raise ValueError("Sensor data must have same length")

            fused = []
            for l, c in zip(lidar_data, camera_data):
                fused_value = weights['lidar'] * l + weights['camera'] * c
                fused.append(fused_value)

            return fused

        lidar_data = [1.0, 2.0, 3.0]
        camera_data = [1.1, 1.9, 3.1]
        weights = {'lidar': 0.6, 'camera': 0.4}

        expected = [1.04, 1.96, 3.04]  # 0.6*1.0 + 0.4*1.1, etc.
        result = fuse_sensors(lidar_data, camera_data, weights)

        for r, e in zip(result, expected):
            self.assertAlmostEqual(r, e, places=2)

class TestControlSystem(unittest.TestCase):
    """Unit tests for robot control systems"""

    def test_pid_controller(self):
        """Test PID controller implementation"""
        class PIDController:
            def __init__(self, kp, ki, kd):
                self.kp = kp
                self.ki = ki
                self.kd = kd
                self.prev_error = 0.0
                self.integral = 0.0

            def update(self, error, dt):
                self.integral += error * dt
                derivative = (error - self.prev_error) / dt if dt > 0 else 0
                output = (self.kp * error +
                         self.ki * self.integral +
                         self.kd * derivative)
                self.prev_error = error
                return output

        # Test PID controller with known inputs
        pid = PIDController(kp=1.0, ki=0.1, kd=0.05)

        # Test with zero error
        output = pid.update(0.0, 0.1)
        self.assertEqual(output, 0.0)

        # Test with positive error
        output = pid.update(1.0, 0.1)
        expected = 1.0 + 0.1*0.1 + 0.05*(1.0-0.0)/0.1  # kp*error + ki*integral + kd*derivative
        self.assertAlmostEqual(output, expected, places=5)

    def test_trajectory_tracking(self):
        """Test trajectory tracking controller"""
        def track_trajectory(current_pos, desired_pos, max_velocity=1.0):
            """Simple proportional controller for trajectory tracking"""
            error = np.array(desired_pos) - np.array(current_pos)
            distance = np.linalg.norm(error)

            if distance > 0:
                direction = error / distance
                velocity = min(max_velocity, distance) * direction
            else:
                velocity = np.array([0.0, 0.0])

            return velocity.tolist()

        current = [0.0, 0.0]
        desired = [3.0, 4.0]
        velocity = track_trajectory(current, desired)

        # Check that velocity magnitude doesn't exceed maximum
        speed = np.linalg.norm(velocity)
        self.assertLessEqual(speed, 1.0)

        # Check that direction is correct
        expected_direction = np.array([3.0, 4.0]) / 5.0  # Normalize
        actual_direction = np.array(velocity) / speed if speed > 0 else np.array([0.0, 0.0])

        if speed > 0:  # Only check direction if moving
            dot_product = np.dot(expected_direction, actual_direction)
            self.assertGreaterEqual(dot_product, 0.99)  # Should be very close

if __name__ == '__main__':
    unittest.main()
```

### 2. Integration Testing

Integration testing verifies that components work together correctly:

```python
import unittest
from unittest.mock import Mock, patch, MagicMock
import threading
import time
import numpy as np

class TestNavigationIntegration(unittest.TestCase):
    """Integration tests for navigation system components"""

    def setUp(self):
        """Set up integration test environment"""
        # Mock the ROS nodes and their interactions
        self.mock_odom_subscriber = Mock()
        self.mock_laser_subscriber = Mock()
        self.mock_cmd_publisher = Mock()

        # Mock sensor data
        self.odom_data = None
        self.laser_data = None

    def test_navigation_pipeline(self):
        """Test complete navigation pipeline from perception to action"""
        # This test simulates the complete navigation process
        # 1. Perception: Get sensor data
        # 2. Planning: Generate path to goal
        # 3. Control: Execute movement commands

        # Mock sensor data
        def mock_odom_callback(msg):
            self.odom_data = msg

        def mock_laser_callback(msg):
            self.laser_data = msg

        # Simulate sensor data updates
        from geometry_msgs.msg import Pose, Twist
        from sensor_msgs.msg import LaserScan

        # Create mock odometry data
        odom_msg = Mock()
        odom_msg.pose.pose.position.x = 0.0
        odom_msg.pose.pose.position.y = 0.0
        odom_msg.pose.pose.orientation.z = 0.0

        # Create mock laser data
        laser_msg = Mock()
        laser_msg.ranges = [float('inf')] * 360  # No obstacles initially
        laser_msg.angle_min = -np.pi
        laser_msg.angle_max = np.pi
        laser_msg.angle_increment = 2*np.pi / 360

        # Test the complete pipeline
        nav_system = NavigationSystemIntegration()

        # Set goal
        goal = (5.0, 5.0)
        nav_system.set_goal(goal)

        # Process sensor data
        nav_system.odom_callback(odom_msg)
        nav_system.laser_callback(laser_msg)

        # Update navigation system
        nav_system.update()

        # Check that appropriate commands were sent
        self.assertTrue(nav_system.cmd_publisher.publish.called)

    def test_sensor_fusion_integration(self):
        """Test integration of multiple sensors"""
        # Create a sensor fusion system
        class SensorFusionSystem:
            def __init__(self):
                self.lidar_data = None
                self.camera_data = None
                self.imu_data = None
                self.fused_estimate = None

            def lidar_callback(self, data):
                self.lidar_data = data
                self.update_fusion()

            def camera_callback(self, data):
                self.camera_data = data
                self.update_fusion()

            def imu_callback(self, data):
                self.imu_data = data
                self.update_fusion()

            def update_fusion(self):
                if self.lidar_data and self.camera_data and self.imu_data:
                    # Simple fusion: average of position estimates
                    lidar_pos = self.lidar_data.get('position', [0, 0])
                    camera_pos = self.camera_data.get('position', [0, 0])
                    imu_pos = self.imu_data.get('position', [0, 0])

                    avg_x = (lidar_pos[0] + camera_pos[0] + imu_pos[0]) / 3
                    avg_y = (lidar_pos[1] + camera_pos[1] + imu_pos[1]) / 3

                    self.fused_estimate = {'position': [avg_x, avg_y]}

        fusion_system = SensorFusionSystem()

        # Simulate sensor updates
        lidar_data = {'position': [1.0, 1.1]}
        camera_data = {'position': [0.9, 1.0]}
        imu_data = {'position': [1.1, 0.9]}

        fusion_system.lidar_callback(lidar_data)
        fusion_system.camera_callback(camera_data)
        fusion_system.imu_callback(imu_data)

        # Verify fusion worked
        self.assertIsNotNone(fusion_system.fused_estimate)
        expected_x = (1.0 + 0.9 + 1.1) / 3
        expected_y = (1.1 + 1.0 + 0.9) / 3

        self.assertAlmostEqual(fusion_system.fused_estimate['position'][0], expected_x, places=1)
        self.assertAlmostEqual(fusion_system.fused_estimate['position'][1], expected_y, places=1)

class TestControlSystemIntegration(unittest.TestCase):
    """Integration tests for control systems"""

    def test_feedback_control_loop(self):
        """Test complete feedback control loop"""
        class FeedbackControlSystem:
            def __init__(self):
                self.setpoint = 0.0
                self.process_variable = 0.0
                self.output = 0.0
                self.controller = self.create_pid_controller()

            def create_pid_controller(self):
                # Simple PID implementation
                return {
                    'kp': 1.0,
                    'ki': 0.1,
                    'kd': 0.05,
                    'prev_error': 0.0,
                    'integral': 0.0
                }

            def update(self, measured_value, dt=0.1):
                controller = self.controller
                error = self.setpoint - measured_value

                # Update integral and derivative terms
                controller['integral'] += error * dt
                derivative = (error - controller['prev_error']) / dt if dt > 0 else 0

                # Calculate output
                output = (controller['kp'] * error +
                         controller['ki'] * controller['integral'] +
                         controller['kd'] * derivative)

                controller['prev_error'] = error
                self.process_variable = measured_value
                self.output = output

                return output

        # Test the control system
        control_system = FeedbackControlSystem()
        control_system.setpoint = 10.0

        # Simulate several control cycles
        measured_values = [0.0, 2.0, 5.0, 8.0, 9.5]
        outputs = []

        for measured in measured_values:
            output = control_system.update(measured, dt=0.1)
            outputs.append(output)

        # Verify that the system is working (output should change based on error)
        self.assertTrue(len(outputs) > 0)
        # Check that the final output is smaller (system approaching setpoint)
        self.assertLess(abs(outputs[-1]), abs(outputs[0]) if outputs[0] != 0 else 1)

    def test_trajectory_execution_integration(self):
        """Test integration of trajectory planning and execution"""
        class TrajectoryExecutionSystem:
            def __init__(self):
                self.trajectory = []
                self.current_index = 0
                self.current_pose = [0.0, 0.0]
                self.cmd_vel_publisher = Mock()

            def set_trajectory(self, trajectory_points):
                self.trajectory = trajectory_points
                self.current_index = 0

            def update(self):
                if self.current_index < len(self.trajectory):
                    target = self.trajectory[self.current_index]

                    # Simple control to move toward target
                    dx = target[0] - self.current_pose[0]
                    dy = target[1] - self.current_pose[1]

                    # Move halfway to target (simplified)
                    self.current_pose[0] += dx * 0.5
                    self.current_pose[1] += dy * 0.5

                    # Check if reached target (simplified)
                    distance = ((dx**2 + dy**2)**0.5)
                    if distance < 0.1:  # Close enough
                        self.current_index += 1

            def is_complete(self):
                return self.current_index >= len(self.trajectory)

        # Test trajectory execution
        traj_system = TrajectoryExecutionSystem()
        trajectory = [(1.0, 1.0), (2.0, 2.0), (3.0, 1.0)]
        traj_system.set_trajectory(trajectory)

        # Run several update cycles
        for _ in range(20):  # More than enough cycles to complete
            if traj_system.is_complete():
                break
            traj_system.update()

        # Verify trajectory was completed
        self.assertTrue(traj_system.is_complete())

if __name__ == '__main__':
    unittest.main()
```

### 3. Hardware-in-the-Loop (HIL) Testing

HIL testing involves testing with actual hardware components:

```python
import unittest
from unittest.mock import Mock, patch, MagicMock
import threading
import time
import numpy as np

class TestHardwareInLoop(unittest.TestCase):
    """Hardware-in-the-loop tests for humanoid robotics systems"""

    @patch('rclpy.node.Node')
    def test_motor_control_hil(self, mock_node_class):
        """Test motor control with simulated hardware interface"""
        # Mock the actual hardware interface
        class MockMotorController:
            def __init__(self):
                self.position = 0.0
                self.velocity = 0.0
                self.effort = 0.0
                self.target_position = 0.0

            def set_position(self, pos):
                self.target_position = pos
                # Simulate motor movement with some delay and error
                self.position = pos + np.random.normal(0, 0.01)  # Small position error
                return True

            def get_position(self):
                return self.position

            def set_velocity(self, vel):
                self.velocity = vel
                return True

            def get_velocity(self):
                return self.velocity

        # Test motor control system
        class MotorControlSystem:
            def __init__(self):
                self.motor = MockMotorController()
                self.controller_output = 0.0

            def update_position_control(self, target_pos, current_pos):
                # Simple proportional controller
                error = target_pos - current_pos
                output = 2.0 * error  # kp = 2.0
                self.controller_output = output

                # Apply limits
                output = max(-10.0, min(10.0, output))

                # Set motor position (in real system, this would be velocity or effort)
                success = self.motor.set_position(target_pos)
                return success

        # Test the control system
        control_system = MotorControlSystem()

        # Test various target positions
        test_positions = [0.0, 1.0, 2.0, 0.5, -1.0]

        for target_pos in test_positions:
            success = control_system.update_position_control(target_pos, 0.0)
            self.assertTrue(success)

            # Check that position is approximately correct (with simulated error)
            actual_pos = control_system.motor.get_position()
            self.assertAlmostEqual(actual_pos, target_pos, places=1)

    @patch('rclpy.node.Node')
    def test_sensor_simulation_hil(self, mock_node_class):
        """Test sensor simulation with realistic noise and delays"""
        import random
        from datetime import datetime, timedelta

        class MockLaserSensor:
            def __init__(self):
                self.fov = 270  # degrees
                self.resolution = 1  # degrees per reading
                self.max_range = 10.0
                self.noise_std = 0.02  # meters
                self.last_reading_time = None

            def sense_environment(self, robot_pose, obstacles):
                """Simulate laser sensor reading with realistic characteristics"""
                readings = []

                for angle in range(0, self.fov, self.resolution):
                    # Convert to radians
                    angle_rad = np.radians(angle - self.fov/2)  # Center at 0

                    # Calculate ray from robot in this direction
                    ray_x = robot_pose[0] + np.cos(robot_pose[2] + angle_rad)
                    ray_y = robot_pose[1] + np.sin(robot_pose[2] + angle_rad)

                    # Find distance to nearest obstacle in this direction
                    min_distance = self.max_range

                    for obs_x, obs_y, obs_radius in obstacles:
                        # Calculate distance from robot to obstacle
                        dx = obs_x - robot_pose[0]
                        dy = obs_y - robot_pose[1]
                        distance = (dx**2 + dy**2)**0.5

                        # Adjust for angle
                        obs_angle = np.arctan2(dy, dx)
                        angle_diff = abs(angle_rad - (obs_angle - robot_pose[2]))

                        if angle_diff < np.radians(10):  # Within sensor resolution
                            distance_to_ray = distance - obs_radius
                            if distance_to_ray < min_distance:
                                min_distance = distance_to_ray

                    # Add noise
                    noisy_distance = min_distance + random.gauss(0, self.noise_std)
                    noisy_distance = max(0.1, min(self.max_range, noisy_distance))  # Clamp
                    readings.append(noisy_distance)

                # Simulate sensor delay
                time.sleep(0.01)  # 10ms delay

                return readings

        # Test sensor simulation
        sensor = MockLaserSensor()

        # Define a simple environment with obstacles
        robot_pose = [0.0, 0.0, 0.0]  # x, y, theta
        obstacles = [
            (2.0, 0.0, 0.5),  # obstacle at (2,0) with radius 0.5
            (1.0, 1.0, 0.3),  # obstacle at (1,1) with radius 0.3
        ]

        readings = sensor.sense_environment(robot_pose, obstacles)

        # Verify we got the expected number of readings
        expected_readings = self.fov // self.resolution
        self.assertEqual(len(readings), expected_readings)

        # Verify readings are within valid range
        for reading in readings:
            self.assertGreaterEqual(reading, 0.1)
            self.assertLessEqual(reading, sensor.max_range)

    def test_actuator_simulation_hil(self):
        """Test actuator simulation with realistic dynamics"""
        class MockJointActuator:
            def __init__(self, joint_name):
                self.joint_name = joint_name
                self.position = 0.0
                self.velocity = 0.0
                self.effort = 0.0
                self.max_velocity = 2.0  # rad/s
                self.max_effort = 100.0  # Nm
                self.friction = 0.1
                self.inertia = 0.5

            def apply_torque(self, torque, dt):
                """Apply torque and update joint state with dynamics"""
                # Apply limits
                torque = max(-self.max_effort, min(self.max_effort, torque))

                # Calculate acceleration (tau = I*alpha, so alpha = tau/I)
                acceleration = torque / self.inertia

                # Update velocity with friction
                self.velocity += acceleration * dt
                self.velocity -= self.friction * np.sign(self.velocity) * dt
                self.velocity = max(-self.max_velocity, min(self.max_velocity, self.velocity))

                # Update position
                self.position += self.velocity * dt

                # Update effort (for feedback)
                self.effort = torque

                return self.position, self.velocity, self.effort

        # Test actuator dynamics
        actuator = MockJointActuator("test_joint")

        # Apply a constant torque and verify dynamics
        torque = 50.0  # Nm
        dt = 0.01  # 10ms time step

        positions = []
        velocities = []

        for i in range(100):  # Simulate 1 second
            pos, vel, eff = actuator.apply_torque(torque, dt)
            positions.append(pos)
            velocities.append(vel)

        # Verify that position increased (positive torque should cause positive movement)
        self.assertGreater(positions[-1], positions[0])

        # Verify that velocity approached a steady state (limited by friction and max velocity)
        final_velocities = velocities[-10:]  # Last 10 velocity readings
        velocity_stdev = np.std(final_velocities)
        self.assertLess(velocity_stdev, 0.1)  # Should be relatively stable

class TestSystemIntegrationHIL(unittest.TestCase):
    """System-level hardware-in-the-loop tests"""

    def test_navigation_with_simulated_hardware(self):
        """Test complete navigation system with simulated hardware"""
        class SimulatedRobotSystem:
            def __init__(self):
                # Simulated sensors
                self.odom_pose = [0.0, 0.0, 0.0]
                self.laser_readings = [float('inf')] * 360
                self.imu_orientation = 0.0

                # Simulated actuators
                self.wheel_velocities = [0.0, 0.0]  # left, right
                self.arm_positions = [0.0] * 6  # 6 DOF arm

                # Control system
                self.linear_vel = 0.0
                self.angular_vel = 0.0

                # Environment
                self.obstacles = [(2.0, 1.0, 0.5), (3.0, -1.0, 0.4)]
                self.goal = [5.0, 0.0]

            def update_sensors(self, dt):
                """Update sensor readings based on robot state and environment"""
                # Update odometry (simple kinematic model)
                v = self.linear_vel
                w = self.angular_vel

                # Differential drive kinematics
                if abs(w) < 0.001:  # Straight line
                    self.odom_pose[0] += v * np.cos(self.odom_pose[2]) * dt
                    self.odom_pose[1] += v * np.sin(self.odom_pose[2]) * dt
                else:  # Circular motion
                    radius = v / w if abs(w) > 0.001 else 0
                    icc_x = self.odom_pose[0] - radius * np.sin(self.odom_pose[2])
                    icc_y = self.odom_pose[1] + radius * np.cos(self.odom_pose[2])

                    self.odom_pose[0] = (self.odom_pose[0] - icc_x) * np.cos(w*dt) - (self.odom_pose[1] - icc_y) * np.sin(w*dt) + icc_x
                    self.odom_pose[1] = (self.odom_pose[0] - icc_x) * np.sin(w*dt) + (self.odom_pose[1] - icc_y) * np.cos(w*dt) + icc_y
                    self.odom_pose[2] += w * dt

                # Update laser readings
                self.update_laser_readings()

                # Update IMU (add small drift)
                self.imu_orientation = self.odom_pose[2] + np.random.normal(0, 0.01)

            def update_laser_readings(self):
                """Update laser sensor readings based on environment"""
                for i in range(360):
                    angle = np.radians(i - 180)  # -180 to +180 degrees
                    angle_world = angle + self.odom_pose[2]  # Robot-relative to world

                    min_dist = float('inf')
                    for obs_x, obs_y, obs_r in self.obstacles:
                        # Calculate distance to obstacle in this direction
                        dx = obs_x - self.odom_pose[0]
                        dy = obs_y - self.odom_pose[1]
                        obs_dist = (dx**2 + dy**2)**0.5
                        obs_angle = np.arctan2(dy, dx)

                        # Check if obstacle is in this laser beam
                        angle_diff = abs(angle_world - obs_angle)
                        if angle_diff < np.radians(1):  # Within beam width
                            dist = obs_dist - obs_r
                            if dist < min_dist:
                                min_dist = dist

                    # Add sensor noise and limit range
                    if min_dist < float('inf'):
                        min_dist += np.random.normal(0, 0.02)  # Noise
                        min_dist = max(0.1, min(10.0, min_dist))  # Range limits
                        self.laser_readings[i] = min_dist
                    else:
                        self.laser_readings[i] = 10.0  # Max range

            def navigate_to_goal(self):
                """Simple navigation to goal with obstacle avoidance"""
                # Calculate direction to goal
                dx = self.goal[0] - self.odom_pose[0]
                dy = self.goal[1] - self.odom_pose[1]
                goal_dist = (dx**2 + dy**2)**0.5
                goal_angle = np.arctan2(dy, dx)

                # Calculate angle error
                angle_error = goal_angle - self.odom_pose[2]
                while angle_error > np.pi:
                    angle_error -= 2*np.pi
                while angle_error < -np.pi:
                    angle_error += 2*np.pi

                # Simple proportional controller
                if goal_dist > 0.2:  # Not at goal
                    self.linear_vel = min(0.2, goal_dist * 0.5)  # Move toward goal
                    self.angular_vel = max(-0.5, min(0.5, angle_error * 1.0))  # Turn toward goal

                    # Obstacle avoidance
                    front_ranges = self.laser_readings[170:190]  # Front 20 degrees
                    min_front = min(front_ranges) if front_ranges else float('inf')

                    if min_front < 0.5:  # Obstacle ahead
                        self.linear_vel = 0.0  # Stop
                        if self.laser_readings[175] < self.laser_readings[185]:  # Obstacle on left
                            self.angular_vel = 0.3  # Turn right
                        else:  # Obstacle on right
                            self.angular_vel = -0.3  # Turn left
                else:
                    self.linear_vel = 0.0
                    self.angular_vel = 0.0

        # Test the complete system
        robot = SimulatedRobotSystem()

        # Run simulation for a while
        dt = 0.1
        for step in range(100):  # 10 seconds
            robot.navigate_to_goal()
            robot.update_sensors(dt)

            # Check if robot is making progress toward goal
            current_dist = ((robot.odom_pose[0] - robot.goal[0])**2 +
                          (robot.odom_pose[1] - robot.goal[1])**2)**0.5

            if current_dist < 0.3:  # Close enough to goal
                break

        # Verify that robot made significant progress
        final_dist = ((robot.odom_pose[0] - robot.goal[0])**2 +
                     (robot.odom_pose[1] - robot.goal[1])**2)**0.5

        # Robot should be closer to goal than it started
        initial_dist = ((0.0 - robot.goal[0])**2 + (0.0 - robot.goal[1])**2)**0.5
        self.assertLess(final_dist, initial_dist * 0.8)  # Should be at least 20% closer

if __name__ == '__main__':
    unittest.main()
```

## Validation Methodologies

### 1. Performance Validation

```python
import time
import statistics
import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class PerformanceMetrics:
    """Data class to hold performance metrics"""
    execution_time: float
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    throughput: float
    resource_usage: Dict[str, float]

class PerformanceValidator:
    """Validator for system performance metrics"""

    def __init__(self):
        self.metrics_history = []

    def validate_navigation_performance(self, navigation_system, test_routes: List[List[tuple]]):
        """Validate navigation system performance across multiple routes"""
        results = []

        for route in test_routes:
            start_time = time.time()

            # Execute navigation
            success = self.execute_navigation_route(navigation_system, route)
            execution_time = time.time() - start_time

            # Calculate metrics
            accuracy = self.calculate_navigation_accuracy(route)
            precision, recall, f1 = self.calculate_navigation_quality(route)

            metrics = PerformanceMetrics(
                execution_time=execution_time,
                accuracy=accuracy,
                precision=precision,
                recall=recall,
                f1_score=f1,
                throughput=1.0/execution_time if execution_time > 0 else 0,
                resource_usage=self.get_resource_usage()
            )

            results.append(metrics)

        # Analyze results
        avg_metrics = self.analyze_performance_metrics(results)
        return avg_metrics, results

    def execute_navigation_route(self, nav_system, route):
        """Execute a navigation route and return success status"""
        # Implementation would depend on specific navigation system
        # This is a placeholder
        for waypoint in route:
            # Navigate to waypoint
            time.sleep(0.01)  # Simulate processing time
        return True  # Assume success for this example

    def calculate_navigation_accuracy(self, route):
        """Calculate navigation accuracy"""
        # Placeholder implementation
        return 0.95  # 95% accuracy

    def calculate_navigation_quality(self, route):
        """Calculate precision, recall, and F1 score for navigation"""
        # Placeholder implementation
        return 0.90, 0.88, 0.89

    def get_resource_usage(self):
        """Get current resource usage"""
        import psutil
        import os

        process = psutil.Process(os.getpid())
        return {
            'cpu_percent': process.cpu_percent(),
            'memory_mb': process.memory_info().rss / 1024 / 1024,
            'disk_io': process.io_counters().read_bytes if process.io_counters() else 0
        }

    def analyze_performance_metrics(self, metrics_list: List[PerformanceMetrics]) -> Dict[str, Any]:
        """Analyze a list of performance metrics"""
        if not metrics_list:
            return {}

        # Extract metric values
        execution_times = [m.execution_time for m in metrics_list]
        accuracies = [m.accuracy for m in metrics_list]
        precisions = [m.precision for m in metrics_list]
        recalls = [m.recall for m in metrics_list]
        f1_scores = [m.f1_score for m in metrics_list]
        throughputs = [m.throughput for m in metrics_list]

        analysis = {
            'execution_time': {
                'mean': statistics.mean(execution_times),
                'std': statistics.stdev(execution_times) if len(execution_times) > 1 else 0,
                'min': min(execution_times),
                'max': max(execution_times),
                'median': statistics.median(execution_times)
            },
            'accuracy': {
                'mean': statistics.mean(accuracies),
                'std': statistics.stdev(accuracies) if len(accuracies) > 1 else 0,
                'min': min(accuracies),
                'max': max(accuracies)
            },
            'f1_score': {
                'mean': statistics.mean(f1_scores),
                'std': statistics.stdev(f1_scores) if len(f1_scores) > 1 else 0,
                'min': min(f1_scores),
                'max': max(f1_scores)
            }
        }

        return analysis

    def validate_real_time_constraints(self, system, period: float, deadline: float):
        """Validate that system meets real-time constraints"""
        execution_times = []
        deadlines_missed = 0
        total_executions = 100  # Test for 100 periods

        for i in range(total_executions):
            start_time = time.time()

            # Execute system function
            system.update()

            end_time = time.time()
            execution_time = end_time - start_time
            execution_times.append(execution_time)

            # Check if deadline was missed
            if execution_time > deadline:
                deadlines_missed += 1

            # Wait for next period
            remaining_time = period - execution_time
            if remaining_time > 0:
                time.sleep(remaining_time)

        # Calculate real-time performance metrics
        deadline_miss_rate = deadlines_missed / total_executions
        avg_execution_time = statistics.mean(execution_times)
        max_execution_time = max(execution_times)

        return {
            'deadline_miss_rate': deadline_miss_rate,
            'avg_execution_time': avg_execution_time,
            'max_execution_time': max_execution_time,
            'period': period,
            'deadline': deadline,
            'satisfies_real_time': deadline_miss_rate < 0.05  # Less than 5% misses
        }

class SafetyValidator:
    """Validator for safety-critical aspects of humanoid robotics"""

    def __init__(self):
        self.safety_violations = []
        self.emergency_responses = []

    def validate_collision_avoidance(self, robot_system, test_scenarios: List[Dict]):
        """Validate collision avoidance system"""
        results = []

        for scenario in test_scenarios:
            result = self.test_collision_scenario(robot_system, scenario)
            results.append(result)

            if not result['collision_free']:
                self.safety_violations.append({
                    'scenario': scenario,
                    'result': result,
                    'timestamp': time.time()
                })

        return results

    def test_collision_scenario(self, robot_system, scenario):
        """Test a specific collision avoidance scenario"""
        # Set up the scenario
        self.setup_scenario(robot_system, scenario)

        # Run the test
        start_time = time.time()
        collision_occurred = False
        path_taken = []

        # Simulate robot movement
        for step in range(scenario.get('duration', 100)):
            # Get current robot state
            robot_pos = robot_system.get_position()
            path_taken.append(robot_pos)

            # Check for collisions with obstacles
            obstacles = scenario['obstacles']
            for obs_pos, obs_radius in obstacles:
                dist = self.calculate_distance(robot_pos, obs_pos)
                if dist < obs_radius:
                    collision_occurred = True
                    break

            if collision_occurred:
                break

            # Update robot system
            robot_system.update()

        execution_time = time.time() - start_time

        return {
            'collision_free': not collision_occurred,
            'execution_time': execution_time,
            'path_taken': path_taken,
            'final_position': robot_system.get_position() if hasattr(robot_system, 'get_position') else None
        }

    def setup_scenario(self, robot_system, scenario):
        """Set up a test scenario"""
        # Implementation would depend on specific robot system
        pass

    def calculate_distance(self, pos1, pos2):
        """Calculate distance between two positions"""
        return ((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)**0.5

    def validate_emergency_procedures(self, robot_system):
        """Validate emergency stop and recovery procedures"""
        results = []

        # Test emergency stop
        result_stop = self.test_emergency_stop(robot_system)
        results.append(('emergency_stop', result_stop))

        # Test recovery from emergency
        result_recovery = self.test_emergency_recovery(robot_system)
        results.append(('emergency_recovery', result_recovery))

        return results

    def test_emergency_stop(self, robot_system):
        """Test emergency stop functionality"""
        # Start robot in motion
        robot_system.set_velocity(0.5, 0.0)  # Move forward

        time.sleep(0.1)  # Let it start moving

        # Trigger emergency stop
        start_time = time.time()
        robot_system.emergency_stop()
        stop_time = time.time()

        # Verify robot stopped
        current_vel = robot_system.get_velocity()
        stopped = abs(current_vel[0]) < 0.01 and abs(current_vel[1]) < 0.01

        return {
            'stopped': stopped,
            'stop_time': stop_time - start_time,
            'final_velocity': current_vel
        }

    def test_emergency_recovery(self, robot_system):
        """Test recovery from emergency state"""
        # First put robot in emergency state
        robot_system.emergency_stop()

        time.sleep(0.1)  # Ensure emergency state is active

        # Attempt recovery
        start_time = time.time()
        recovery_success = robot_system.recover_from_emergency()
        recovery_time = time.time() - start_time

        return {
            'recovery_success': recovery_success,
            'recovery_time': recovery_time
        }

def run_comprehensive_validation():
    """Run comprehensive validation of humanoid robotics system"""
    print("Starting comprehensive validation...")

    # Initialize validators
    perf_validator = PerformanceValidator()
    safety_validator = SafetyValidator()

    # Define test scenarios
    navigation_routes = [
        [(0, 0), (1, 1), (2, 0), (3, 1)],  # Route 1
        [(0, 0), (0, 2), (2, 2), (2, 0)],  # Route 2
        [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]  # Route 3
    ]

    collision_scenarios = [
        {
            'obstacles': [((1, 0.5), 0.3), ((2, -0.5), 0.2)],
            'duration': 50
        },
        {
            'obstacles': [((0.5, 0), 0.2), ((1.5, 0), 0.2), ((2.5, 0), 0.2)],
            'duration': 60
        }
    ]

    # Run performance validation
    print("Running performance validation...")
    perf_results, all_metrics = perf_validator.validate_navigation_performance(None, navigation_routes)

    # Run safety validation
    print("Running safety validation...")
    collision_results = safety_validator.validate_collision_avoidance(None, collision_scenarios)

    # Run emergency procedure validation
    emergency_results = safety_validator.validate_emergency_procedures(None)

    # Run real-time validation
    print("Running real-time validation...")
    # This would require a real system to test
    # rt_results = perf_validator.validate_real_time_constraints(robot_system, 0.05, 0.04)

    # Generate validation report
    validation_report = {
        'performance': perf_results,
        'safety_collisions': collision_results,
        'emergency_procedures': emergency_results,
        'safety_violations': safety_validator.safety_violations,
        'timestamp': time.time()
    }

    print("Validation completed!")
    return validation_report

if __name__ == "__main__":
    report = run_comprehensive_validation()
    print(f"Validation report generated at {report['timestamp']}")
```

## Formal Verification

For critical safety systems, formal verification methods can be applied:

```python
def verify_safety_properties():
    """
    Verify critical safety properties using formal methods.
    This is a conceptual example - actual implementation would require
    specialized tools like model checkers or theorem provers.
    """

    # Safety property: Robot should never collide with obstacles
    def collision_avoidance_property(robot_state, obstacle_positions):
        """Check if robot maintains safe distance from obstacles"""
        robot_pos = robot_state['position']
        robot_radius = robot_state['radius']

        for obs_pos, obs_radius in obstacle_positions:
            distance = ((robot_pos[0] - obs_pos[0])**2 +
                       (robot_pos[1] - obs_pos[1])**2)**0.5
            min_safe_distance = robot_radius + obs_radius + 0.1  # 10cm safety margin
            if distance < min_safe_distance:
                return False  # Safety property violated
        return True  # Property satisfied

    # Safety property: Robot should not exceed speed limits
    def speed_limit_property(robot_state, max_linear_speed, max_angular_speed):
        """Check if robot respects speed limits"""
        linear_speed = abs(robot_state['linear_velocity'])
        angular_speed = abs(robot_state['angular_velocity'])

        return (linear_speed <= max_linear_speed and
                angular_speed <= max_angular_speed)

    # Safety property: Emergency stop should bring robot to halt
    def emergency_stop_property(robot_state, command):
        """Check if emergency stop command effectively stops the robot"""
        if command == 'emergency_stop':
            return (abs(robot_state['linear_velocity']) < 0.01 and
                    abs(robot_state['angular_velocity']) < 0.01)
        return True

    # These properties could be verified using:
    # - Model checking: Verify properties over all possible states
    # - Theorem proving: Mathematically prove properties hold
    # - Runtime verification: Monitor system during execution

    print("Safety properties defined for formal verification")
    return [collision_avoidance_property, speed_limit_property, emergency_stop_property]
```

## Continuous Integration and Deployment

Set up automated testing for humanoid robotics systems:

```yaml
# .github/workflows/robotics-validation.yml
name: Robotics System Validation

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  unit-tests:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.8, 3.9, '3.10']

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest coverage

    - name: Run unit tests
      run: |
        python -m pytest tests/unit/ -v --cov=src/ --cov-report=xml

    - name: Upload coverage to Codecov
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml

  integration-tests:
    runs-on: ubuntu-latest
    needs: unit-tests

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'

    - name: Install ROS 2
      run: |
        # Install ROS 2 Humble Hawksbill
        sudo apt update
        sudo apt install -y software-properties-common
        sudo add-apt-repository universe
        sudo apt update && sudo apt install curl -y
        sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
        echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
        sudo apt update
        sudo apt install -y ros-humble-ros-base

    - name: Run integration tests
      run: |
        source /opt/ros/humble/setup.bash
        python -m pytest tests/integration/ -v

  simulation-validation:
    runs-on: ubuntu-latest
    needs: integration-tests

    steps:
    - uses: actions/checkout@v3

    - name: Install Gazebo
      run: |
        sudo apt update
        sudo apt install -y gazebo libgazebo-dev

    - name: Run simulation tests
      run: |
        python -m pytest tests/simulation/ -v

  security-scan:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Security scan
      uses: securecodewarrior/github-action-owasp-dependency-check@v3
      with:
        project: "Humanoid-Robotics-System"
        format: "XML"
        additionalArguments: "--enableRetired --failOnCVSS 7"
```

## Key Takeaways

- Verification ensures the system is built correctly according to specifications
- Validation ensures the system meets user needs and requirements
- Unit testing should cover individual components in isolation
- Integration testing verifies components work together correctly
- Hardware-in-the-loop testing bridges simulation and real hardware
- Performance validation measures system efficiency and effectiveness
- Safety validation is critical for physical systems interacting with humans
- Formal verification can provide mathematical guarantees for critical properties
- Continuous integration automates validation processes
- Real-time constraints must be validated for time-critical systems
- Emergency procedures must be thoroughly tested and validated
- Validation should be an ongoing process throughout development

## Looking Forward

This verification and validation framework provides the foundation for ensuring that humanoid robotics systems are safe, reliable, and effective. As these systems become more complex and deploy in more diverse environments, validation methodologies will need to evolve to address new challenges while maintaining the highest safety standards.