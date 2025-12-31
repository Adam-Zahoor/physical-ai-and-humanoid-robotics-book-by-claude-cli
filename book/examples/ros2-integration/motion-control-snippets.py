#!/usr/bin/env python3
"""
Chapter 6: Motion Control Code Snippets for ROS 2
This file contains code snippets demonstrating motion control techniques in ROS 2 for humanoid robots.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import JointState, Imu
from geometry_msgs.msg import Pose, Twist, Vector3
from std_msgs.msg import Float64MultiArray
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from control_msgs.msg import JointTrajectoryControllerState
from builtin_interfaces.msg import Duration
import numpy as np
import math
from scipy.spatial.transform import Rotation as R
from collections import deque
import time


class HumanoidMotionController(Node):
    """
    A ROS 2 node demonstrating motion control techniques for humanoid robots.
    """

    def __init__(self):
        super().__init__('humanoid_motion_controller')

        # Robot configuration
        self.joint_names = [
            'left_hip_yaw', 'left_hip_roll', 'left_hip_pitch',
            'left_knee', 'left_ankle_pitch', 'left_ankle_roll',
            'right_hip_yaw', 'right_hip_roll', 'right_hip_pitch',
            'right_knee', 'right_ankle_pitch', 'right_ankle_roll',
            'left_shoulder_pitch', 'left_shoulder_roll', 'left_elbow',
            'right_shoulder_pitch', 'right_shoulder_roll', 'right_elbow'
        ]

        self.num_joints = len(self.joint_names)
        self.current_joint_positions = np.zeros(self.num_joints)
        self.current_joint_velocities = np.zeros(self.num_joints)
        self.current_joint_efforts = np.zeros(self.num_joints)
        self.desired_joint_positions = np.zeros(self.num_joints)

        # Control parameters
        self.control_rate = 100  # Hz
        self.dt = 1.0 / self.control_rate

        # Balance control parameters
        self.com_height = 0.8  # Center of mass height
        self.gravity = 9.81
        self.balance_kp = 10.0  # Proportional gain for balance
        self.balance_kd = 2.0   # Derivative gain for balance

        # Create publishers and subscribers
        qos_profile = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE
        )

        # Publishers
        self.joint_trajectory_pub = self.create_publisher(
            JointTrajectory, '/joint_trajectory', qos_profile
        )
        self.com_pub = self.create_publisher(
            Vector3, '/center_of_mass', qos_profile
        )
        self.zmp_pub = self.create_publisher(
            Vector3, '/zero_moment_point', qos_profile
        )

        # Subscribers
        self.joint_state_sub = self.create_subscription(
            JointState, '/joint_states', self.joint_state_callback, qos_profile
        )
        self.imu_sub = self.create_subscription(
            Imu, '/imu/data', self.imu_callback, qos_profile
        )

        # Timer for control loop
        self.control_timer = self.create_timer(1.0/self.control_rate, self.control_loop)

        # Data buffers
        self.imu_buffer = deque(maxlen=10)
        self.com_buffer = deque(maxlen=20)
        self.zmp_buffer = deque(maxlen=20)

        # Motion control states
        self.balance_active = True
        self.walking_pattern = False
        self.current_walk_phase = 0.0
        self.walk_freq = 1.0  # Hz

        self.get_logger().info("Humanoid Motion Controller initialized")

    def joint_state_callback(self, msg):
        """Callback for joint state updates."""
        try:
            # Update current joint positions, velocities, and efforts
            for i, name in enumerate(self.joint_names):
                if name in msg.name:
                    idx = msg.name.index(name)
                    if idx < len(msg.position):
                        self.current_joint_positions[i] = msg.position[idx]
                    if idx < len(msg.velocity):
                        self.current_joint_velocities[i] = msg.velocity[idx]
                    if idx < len(msg.effort):
                        self.current_joint_efforts[i] = msg.effort[idx]

        except Exception as e:
            self.get_logger().warn(f"Error in joint state callback: {e}")

    def imu_callback(self, msg):
        """Callback for IMU data."""
        try:
            # Store IMU data for filtering
            imu_data = {
                'orientation': [msg.orientation.x, msg.orientation.y, msg.orientation.z, msg.orientation.w],
                'angular_velocity': [msg.angular_velocity.x, msg.angular_velocity.y, msg.angular_velocity.z],
                'linear_acceleration': [msg.linear_acceleration.x, msg.linear_acceleration.y, msg.linear_acceleration.z]
            }
            self.imu_buffer.append(imu_data)

        except Exception as e:
            self.get_logger().warn(f"Error in IMU callback: {e}")

    def calculate_center_of_mass(self):
        """
        Calculate center of mass based on current joint positions.
        This is a simplified model - real robots would use kinematic models.
        """
        # Simplified CoM calculation based on key joint positions
        # In a real implementation, this would use forward kinematics and link masses

        # Calculate hip center position
        hip_center_x = (self.current_joint_positions[2] + self.current_joint_positions[8]) / 2.0
        hip_center_y = (self.current_joint_positions[1] + self.current_joint_positions[7]) / 2.0

        # Approximate CoM as hip center with fixed height
        com_x = hip_center_x * 0.2  # Scale factor for hip contribution
        com_y = hip_center_y * 0.2
        com_z = self.com_height

        return np.array([com_x, com_y, com_z])

    def calculate_zero_moment_point(self):
        """
        Calculate the Zero Moment Point (ZMP) based on CoM and acceleration.
        ZMP = CoM_xy - (h/g) * CoM_acc_xy
        """
        if len(self.com_buffer) < 2:
            return np.array([0.0, 0.0, 0.0])

        # Get recent CoM positions to estimate acceleration
        recent_coms = list(self.com_buffer)[-3:]  # Last 3 measurements

        if len(recent_coms) < 2:
            return np.array([0.0, 0.0, 0.0])

        # Calculate CoM velocity (approximate)
        dt = self.dt
        current_com = recent_coms[-1]
        prev_com = recent_coms[-2]

        com_vel = (current_com[:2] - prev_com[:2]) / dt

        # If we have 3 measurements, estimate acceleration
        if len(recent_coms) >= 3:
            prev_prev_com = recent_coms[-3]
            com_acc = (current_com[:2] - 2*prev_com[:2] + prev_prev_com[:2]) / (dt*dt)
        else:
            # If not enough data, assume zero acceleration
            com_acc = np.array([0.0, 0.0])

        # Calculate ZMP
        zmp = current_com[:2] - (self.com_height / self.gravity) * com_acc

        return np.array([zmp[0], zmp[1], 0.0])  # ZMP is on ground plane (z=0)

    def balance_control(self):
        """
        Implement balance control using ZMP-based approach.
        """
        if not self.balance_active:
            return np.zeros(self.num_joints)

        # Calculate current ZMP
        current_zmp = self.calculate_zero_moment_point()

        # Desired ZMP (should be within support polygon)
        # For standing, keep ZMP near center of feet
        support_polygon_center = np.array([0.0, 0.0])  # Simplified

        # Calculate ZMP error
        zmp_error = support_polygon_center - current_zmp[:2]

        # Simple proportional-derivative control for balance
        # Calculate CoM velocity for derivative term
        com_vel = np.array([0.0, 0.0])
        if len(self.com_buffer) >= 2:
            recent_coms = list(self.com_buffer)
            com_vel = (recent_coms[-1][:2] - recent_coms[-2][:2]) / self.dt

        balance_correction = (
            self.balance_kp * zmp_error -
            self.balance_kd * com_vel[:2] * 0.1  # Scale down velocity term
        )

        # Map balance corrections to joint adjustments
        # This is a simplified mapping - real robots would use whole-body control
        joint_corrections = np.zeros(self.num_joints)

        # Apply corrections to hip and ankle joints for balance
        # Left leg
        joint_corrections[0] = balance_correction[1] * 0.1  # Hip roll
        joint_corrections[2] = balance_correction[0] * 0.1  # Hip pitch
        joint_corrections[4] = -balance_correction[0] * 0.1  # Ankle pitch
        joint_corrections[5] = -balance_correction[1] * 0.1  # Ankle roll

        # Right leg
        joint_corrections[6] = balance_correction[1] * 0.1  # Hip roll
        joint_corrections[8] = balance_correction[0] * 0.1  # Hip pitch
        joint_corrections[10] = -balance_correction[0] * 0.1  # Ankle pitch
        joint_corrections[11] = -balance_correction[1] * 0.1  # Ankle roll

        return joint_corrections

    def walking_pattern_generator(self):
        """
        Generate walking pattern based on current walk phase.
        """
        if not self.walking_pattern:
            return np.zeros(self.num_joints)

        # Update walk phase
        self.current_walk_phase += 2 * math.pi * self.walk_freq * self.dt
        if self.current_walk_phase >= 2 * math.pi:
            self.current_walk_phase -= 2 * math.pi

        # Generate walking pattern
        walking_joints = np.zeros(self.num_joints)

        # Simplified walking gait for legs
        left_swing_phase = self.current_walk_phase
        right_swing_phase = (self.current_walk_phase + math.pi) % (2 * math.pi)  # Opposite phase

        # Left leg swing motion
        left_swing_factor = math.sin(left_swing_phase) if left_swing_phase < math.pi else 0
        if left_swing_phase < math.pi:  # Swing phase
            walking_joints[2] += left_swing_factor * 0.1  # Hip pitch (lifting leg)
            walking_joints[4] -= left_swing_factor * 0.1  # Ankle pitch (clearing ground)
        else:  # Stance phase
            walking_joints[4] += 0.05  # Plant foot

        # Right leg swing motion
        right_swing_factor = math.sin(right_swing_phase) if right_swing_phase < math.pi else 0
        if right_swing_phase < math.pi:  # Swing phase
            walking_joints[8] += right_swing_factor * 0.1  # Hip pitch (lifting leg)
            walking_joints[10] -= right_swing_factor * 0.1  # Ankle pitch (clearing ground)
        else:  # Stance phase
            walking_joints[10] += 0.05  # Plant foot

        # Add torso compensation for balance during walking
        walking_joints[12] = -math.sin(self.current_walk_phase) * 0.02  # Left shoulder
        walking_joints[15] = math.sin(self.current_walk_phase) * 0.02   # Right shoulder

        return walking_joints

    def pid_control(self, desired_positions, current_positions, kp=2.0, ki=0.1, kd=0.05):
        """
        Simple PID control for joint positions.

        Args:
            desired_positions: Desired joint positions
            current_positions: Current joint positions
            kp: Proportional gain
            ki: Integral gain
            kd: Derivative gain

        Returns:
            Control corrections for each joint
        """
        error = desired_positions - current_positions

        # For simplicity, only using proportional control
        # In a real implementation, you would track integral and derivative terms
        control_output = kp * error

        return control_output

    def control_loop(self):
        """Main control loop running at the specified rate."""
        try:
            # Calculate balance corrections
            balance_corrections = self.balance_control()

            # Calculate walking pattern if active
            walking_pattern = self.walking_pattern_generator()

            # Calculate PID control for tracking desired positions
            pid_corrections = self.pid_control(
                self.desired_joint_positions,
                self.current_joint_positions
            )

            # Combine all control components
            total_corrections = balance_corrections + walking_pattern + pid_corrections

            # Calculate desired positions
            desired_positions = self.current_joint_positions + total_corrections * self.dt

            # Publish CoM and ZMP for visualization
            current_com = self.calculate_center_of_mass()
            self.com_buffer.append(current_com)

            com_msg = Vector3()
            com_msg.x = float(current_com[0])
            com_msg.y = float(current_com[1])
            com_msg.z = float(current_com[2])
            self.com_pub.publish(com_msg)

            # Publish ZMP
            current_zmp = self.calculate_zero_moment_point()
            self.zmp_buffer.append(current_zmp)

            zmp_msg = Vector3()
            zmp_msg.x = float(current_zmp[0])
            zmp_msg.y = float(current_zmp[1])
            zmp_msg.z = float(current_zmp[2])
            self.zmp_pub.publish(zmp_msg)

            # Send joint trajectory command
            self.send_joint_trajectory(desired_positions)

        except Exception as e:
            self.get_logger().error(f"Error in control loop: {e}")

    def send_joint_trajectory(self, positions):
        """Send joint trajectory command to robot."""
        try:
            traj_msg = JointTrajectory()
            traj_msg.joint_names = self.joint_names

            point = JointTrajectoryPoint()
            point.positions = [float(p) for p in positions]

            # Set time from start (make it slightly in the future to account for transmission)
            point.time_from_start = Duration(sec=0, nanosec=int(self.dt * 1e9))

            traj_msg.points = [point]

            self.joint_trajectory_pub.publish(traj_msg)

        except Exception as e:
            self.get_logger().error(f"Error sending joint trajectory: {e}")

    def start_walking(self):
        """Activate walking pattern generation."""
        self.walking_pattern = True
        self.get_logger().info("Walking pattern activated")

    def stop_walking(self):
        """Deactivate walking pattern generation."""
        self.walking_pattern = False
        self.get_logger().info("Walking pattern deactivated")

    def set_balance_control(self, active):
        """Enable or disable balance control."""
        self.balance_active = active
        status = "enabled" if active else "disabled"
        self.get_logger().info(f"Balance control {status}")


class TrajectoryInterpolator(Node):
    """
    A ROS 2 node for trajectory interpolation and smoothing.
    """

    def __init__(self):
        super().__init__('trajectory_interpolator')

        # Create publisher for interpolated trajectories
        qos_profile = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE
        )

        self.interpolated_traj_pub = self.create_publisher(
            JointTrajectory, '/interpolated_trajectory', qos_profile
        )

        # Store trajectory queue
        self.trajectory_queue = deque()
        self.current_trajectory = None
        self.trajectory_idx = 0
        self.trajectory_start_time = None

        # Interpolation parameters
        self.interpolation_dt = 0.01  # 10ms interpolation
        self.max_velocity = 1.0  # rad/s
        self.max_acceleration = 2.0  # rad/s^2

        self.get_logger().info("Trajectory Interpolator initialized")

    def add_trajectory(self, waypoints, times):
        """
        Add a new trajectory to be interpolated.

        Args:
            waypoints: List of joint position arrays
            times: Corresponding time stamps
        """
        # Perform cubic spline interpolation
        interpolated_traj = self.interpolate_trajectory(waypoints, times)
        self.trajectory_queue.append(interpolated_traj)

    def interpolate_trajectory(self, waypoints, times):
        """
        Interpolate trajectory using cubic splines.

        Args:
            waypoints: List of joint position arrays
            times: Corresponding time stamps

        Returns:
            Interpolated trajectory as list of (time, positions) tuples
        """
        if len(waypoints) < 2:
            return []

        waypoints = np.array(waypoints)
        times = np.array(times)

        # Create time vector for interpolation
        total_time = times[-1] - times[0]
        interp_times = np.arange(times[0], times[-1], self.interpolation_dt)

        # Interpolate each joint separately using cubic splines
        interpolated_positions = np.zeros((len(interp_times), waypoints.shape[1]))

        for joint_idx in range(waypoints.shape[1]):
            # Use cubic interpolation for each joint
            joint_positions = waypoints[:, joint_idx]

            # Simple linear interpolation (in practice, use scipy.interpolate)
            for i, t in enumerate(interp_times):
                # Find the segment this time falls into
                for seg_idx in range(len(times) - 1):
                    if times[seg_idx] <= t <= times[seg_idx + 1]:
                        # Linear interpolation between waypoints
                        t_start = times[seg_idx]
                        t_end = times[seg_idx + 1]
                        p_start = joint_positions[seg_idx]
                        p_end = joint_positions[seg_idx + 1]

                        alpha = (t - t_start) / (t_end - t_start)
                        interpolated_positions[i, joint_idx] = p_start + alpha * (p_end - p_start)
                        break

        # Create trajectory points
        trajectory = []
        for i, t in enumerate(interp_times):
            trajectory.append((t, interpolated_positions[i, :]))

        return trajectory

    def publish_interpolated_trajectory(self):
        """Publish the next point in the current interpolated trajectory."""
        if self.current_trajectory is None or self.trajectory_idx >= len(self.current_trajectory):
            if self.trajectory_queue:
                # Start next trajectory
                self.current_trajectory = self.trajectory_queue.popleft()
                self.trajectory_idx = 0
                self.trajectory_start_time = self.get_clock().now().nanoseconds / 1e9
            else:
                return

        # Get current trajectory point
        traj_time, positions = self.current_trajectory[self.trajectory_idx]
        current_time = self.get_clock().now().nanoseconds / 1e9

        # Publish if it's time for this point
        if current_time >= traj_time:
            traj_msg = JointTrajectory()
            traj_msg.joint_names = [f'joint_{i}' for i in range(len(positions))]  # Placeholder names

            point = JointTrajectoryPoint()
            point.positions = [float(p) for p in positions]
            point.time_from_start = Duration(
                sec=int(traj_time - self.trajectory_start_time),
                nanosec=int((traj_time - self.trajectory_start_time - int(traj_time - self.trajectory_start_time)) * 1e9)
            )

            traj_msg.points = [point]
            self.interpolated_traj_pub.publish(traj_msg)

            self.trajectory_idx += 1

            # Move to next trajectory if current one is complete
            if self.trajectory_idx >= len(self.current_trajectory):
                self.current_trajectory = None


class WholeBodyController(Node):
    """
    A ROS 2 node implementing whole-body control for humanoid robots.
    """

    def __init__(self):
        super().__init__('whole_body_controller')

        # Control parameters
        self.num_joints = 18  # Example humanoid robot
        self.joint_names = [f'joint_{i}' for i in range(self.num_joints)]

        # Task priorities (simplified)
        self.task_priorities = {
            'balance': 1,      # Highest priority
            'collision_avoidance': 2,
            'manipulation': 3,
            'posture': 4       # Lowest priority
        }

        # Publishers and subscribers
        qos_profile = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.VOLATILE
        )

        self.joint_cmd_pub = self.create_publisher(
            JointTrajectory, '/whole_body_trajectory', qos_profile
        )

        # Initialize joint states
        self.current_positions = np.zeros(self.num_joints)
        self.current_velocities = np.zeros(self.num_joints)

        # Control timer
        self.control_period = 0.01  # 100Hz
        self.control_timer = self.create_timer(self.control_period, self.whole_body_control_loop)

        self.get_logger().info("Whole Body Controller initialized")

    def whole_body_control_loop(self):
        """
        Main whole-body control loop implementing priority-based task control.
        """
        try:
            # Define tasks with priorities
            tasks = self.define_tasks()

            # Solve prioritized task control problem
            joint_commands = self.solve_priority_based_control(tasks)

            # Publish commands
            self.publish_joint_commands(joint_commands)

        except Exception as e:
            self.get_logger().error(f"Error in whole body control: {e}")

    def define_tasks(self):
        """
        Define current tasks with priorities and Jacobians.

        Returns:
            List of tasks with priority, desired motion, and Jacobian
        """
        tasks = []

        # Task 1: Balance control (highest priority)
        # Simplified: try to keep CoM over support polygon
        balance_jacobian = np.zeros((2, self.num_joints))  # CoM x,y motion
        # In practice, this would be computed from kinematic model
        balance_desired = np.zeros(2)  # Desired CoM displacement
        tasks.append({
            'priority': self.task_priorities['balance'],
            'jacobian': balance_jacobian,
            'desired': balance_desired,
            'name': 'balance'
        })

        # Task 2: Collision avoidance
        collision_jacobian = np.zeros((1, self.num_joints))  # Simplified
        collision_desired = np.zeros(1)
        tasks.append({
            'priority': self.task_priorities['collision_avoidance'],
            'jacobian': collision_jacobian,
            'desired': collision_desired,
            'name': 'collision_avoidance'
        })

        # Task 3: Manipulation task (if applicable)
        manip_jacobian = np.zeros((6, self.num_joints))  # 6-DOF end-effector
        manip_desired = np.zeros(6)
        tasks.append({
            'priority': self.task_priorities['manipulation'],
            'jacobian': manip_jacobian,
            'desired': manip_desired,
            'name': 'manipulation'
        })

        # Task 4: Posture control (lowest priority)
        posture_jacobian = np.eye(self.num_joints)  # Identity for joint space
        desired_posture = np.zeros(self.num_joints)  # Default joint angles
        tasks.append({
            'priority': self.task_priorities['posture'],
            'jacobian': posture_jacobian,
            'desired': desired_posture,
            'name': 'posture'
        })

        # Sort tasks by priority (lower number = higher priority)
        tasks.sort(key=lambda x: x['priority'])
        return tasks

    def solve_priority_based_control(self, tasks):
        """
        Solve priority-based control problem using null-space projections.

        Args:
            tasks: List of tasks sorted by priority

        Returns:
            Joint velocity commands
        """
        # Initialize joint velocity
        qdot = np.zeros(self.num_joints)
        I = np.eye(self.num_joints)  # Identity matrix
        current_projection = I.copy()

        for task in tasks:
            J = task['jacobian']
            desired = task['desired']

            # Project the task Jacobian into the current null space
            J_proj = J @ current_projection

            # Compute pseudo-inverse
            if J_proj.size > 0 and J_proj.shape[0] <= J_proj.shape[1]:
                # Use Moore-Penrose pseudo-inverse
                J_inv = np.linalg.pinv(J_proj)
            else:
                # Use damped least squares if needed
                damping = 0.01
                J_inv = J_proj.T @ np.linalg.inv(J_proj @ J_proj.T + damping**2 * np.eye(J_proj.shape[0]))

            # Compute task contribution to joint velocity
            qdot_task = J_inv @ (desired - J @ qdot)

            # Add to total joint velocity
            qdot += current_projection @ qdot_task

            # Update null-space projection matrix
            current_projection = current_projection @ (I - J_inv @ J_proj)

        return qdot

    def publish_joint_commands(self, joint_velocities):
        """Publish joint velocity commands."""
        try:
            # Convert velocities to positions for trajectory message
            dt = self.control_period
            new_positions = self.current_positions + joint_velocities * dt

            traj_msg = JointTrajectory()
            traj_msg.joint_names = self.joint_names

            point = JointTrajectoryPoint()
            point.positions = [float(p) for p in new_positions]
            point.velocities = [float(v) for v in joint_velocities]
            point.time_from_start = Duration(sec=0, nanosec=int(dt * 1e9))

            traj_msg.points = [point]
            self.joint_cmd_pub.publish(traj_msg)

            # Update current positions
            self.current_positions = new_positions

        except Exception as e:
            self.get_logger().error(f"Error publishing joint commands: {e}")


def main(args=None):
    """Main function to demonstrate motion control techniques."""
    print("Humanoid Robot Motion Control with ROS 2")
    print("=========================================")
    print("This example demonstrates:")
    print("- Balance control using ZMP theory")
    print("- Walking pattern generation")
    print("- PID control for joint tracking")
    print("- Whole-body control with task prioritization")
    print("- Trajectory interpolation and smoothing")
    print()

    rclpy.init(args=args)

    # Create nodes
    controller = HumanoidMotionController()
    interpolator = TrajectoryInterpolator()
    wb_controller = WholeBodyController()

    # Example: Set up a simple trajectory
    waypoints = [
        np.zeros(18),  # Start position
        np.array([0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]),  # Mid position
        np.zeros(18)   # End position
    ]
    times = [0.0, 2.0, 4.0]  # Times in seconds

    interpolator.add_trajectory(waypoints, times)

    # Example: Start walking
    controller.start_walking()

    try:
        # Spin all nodes
        executor = rclpy.executors.MultiThreadedExecutor()
        executor.add_node(controller)
        executor.add_node(interpolator)
        executor.add_node(wb_controller)

        print("Starting motion control nodes...")
        print("Ctrl+C to stop")
        executor.spin()

    except KeyboardInterrupt:
        print("\nShutting down motion control nodes...")
    finally:
        controller.destroy_node()
        interpolator.destroy_node()
        wb_controller.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()