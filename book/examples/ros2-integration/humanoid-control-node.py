#!/usr/bin/env python3
"""
Chapter 4: Humanoid Robot Control with ROS 2
This example demonstrates humanoid robot control using ROS 2, including
balance control, motion planning, and sensor integration.
"""

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy
from sensor_msgs.msg import JointState, Imu, Joy
from geometry_msgs.msg import Vector3, PointStamped
from std_msgs.msg import Float64MultiArray
from builtin_interfaces.msg import Duration
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from control_msgs.msg import JointTrajectoryControllerState
import numpy as np
import math
from collections import deque
import time


class HumanoidController(Node):
    """
    A ROS 2 node for controlling a humanoid robot, demonstrating
    balance control, motion planning, and sensor integration.
    """

    def __init__(self):
        super().__init__('humanoid_controller')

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
        self.desired_joint_positions = np.zeros(self.num_joints)

        # Balance control parameters
        self.com_height = 0.8  # Center of mass height in meters
        self.gravity = 9.81
        self.balance_gain = 1.0
        self.standing_com_offset = np.array([0.0, 0.0])  # [x, y] offset

        # Sensor buffers for filtering
        self.imu_buffer = deque(maxlen=10)
        self.com_buffer = deque(maxlen=20)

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
            PointStamped, '/center_of_mass', qos_profile
        )
        self.zmp_pub = self.create_publisher(
            PointStamped, '/zero_moment_point', qos_profile
        )

        # Subscribers
        self.joint_state_sub = self.create_subscription(
            JointState, '/joint_states', self.joint_state_callback, qos_profile
        )
        self.imu_sub = self.create_subscription(
            Imu, '/imu/data', self.imu_callback, qos_profile
        )
        self.joy_sub = self.create_subscription(
            Joy, '/joy', self.joystick_callback, qos_profile
        )

        # Timer for control loop
        self.control_timer = self.create_timer(0.01, self.control_loop)  # 100Hz

        # Motion state
        self.motion_command = np.array([0.0, 0.0, 0.0])  # [vx, vy, omega]
        self.balance_active = True
        self.walk_active = False

        self.get_logger().info("Humanoid Controller initialized")

    def joint_state_callback(self, msg):
        """Callback for joint state updates."""
        try:
            # Update current joint positions and velocities
            for i, name in enumerate(self.joint_names):
                if name in msg.name:
                    idx = msg.name.index(name)
                    if idx < len(msg.position):
                        self.current_joint_positions[i] = msg.position[idx]
                    if idx < len(msg.velocity):
                        self.current_joint_velocities[i] = msg.velocity[idx]

            # Calculate center of mass (simplified model)
            com = self.calculate_center_of_mass()

            # Store in buffer for filtering
            self.com_buffer.append(com)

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

    def joystick_callback(self, msg):
        """Callback for joystick commands."""
        try:
            # Map joystick axes to motion commands
            self.motion_command[0] = msg.axes[1] * 0.5  # Forward/backward
            self.motion_command[1] = msg.axes[0] * 0.3  # Left/right
            self.motion_command[2] = msg.axes[3] * 0.5  # Rotation

            # Button mapping
            if len(msg.buttons) > 0:
                self.balance_active = bool(msg.buttons[0])  # Button 0 toggles balance
            if len(msg.buttons) > 1:
                self.walk_active = bool(msg.buttons[1])    # Button 1 toggles walking

        except Exception as e:
            self.get_logger().warn(f"Error in joystick callback: {e}")

    def calculate_center_of_mass(self):
        """
        Simplified calculation of center of mass based on joint positions.
        In a real robot, this would use more detailed kinematic models.
        """
        # This is a simplified model - in reality, CoM calculation would be more complex
        # based on actual robot kinematics and link masses

        # Approximate CoM as weighted average of key joint positions
        # For this example, we'll use a simplified approach
        hip_avg_x = (self.current_joint_positions[2] + self.current_joint_positions[8]) / 2.0
        hip_avg_y = (self.current_joint_positions[1] + self.current_joint_positions[7]) / 2.0

        # Scale factors based on approximate robot dimensions
        scale_factor = 0.3  # Approximate scaling for CoM calculation

        com_x = hip_avg_x * scale_factor
        com_y = hip_avg_y * scale_factor
        com_z = self.com_height  # Fixed height approximation

        return np.array([com_x, com_y, com_z])

    def calculate_zero_moment_point(self):
        """
        Calculate the Zero Moment Point (ZMP) based on CoM and acceleration.
        ZMP = CoM_xy - (h/g) * CoM_acc_xy
        """
        if len(self.com_buffer) < 2:
            return np.array([0.0, 0.0, 0.0])

        # Get recent CoM positions to estimate velocity and acceleration
        recent_coms = list(self.com_buffer)[-3:]  # Last 3 measurements

        if len(recent_coms) < 2:
            return np.array([0.0, 0.0, 0.0])

        # Calculate CoM velocity (approximate)
        dt = 0.01  # Assuming 100Hz control loop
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

        # Simple proportional control for balance
        balance_correction = self.balance_gain * zmp_error

        # Map balance corrections to joint adjustments
        # This is a simplified mapping - real robots would use more sophisticated methods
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
        Generate walking pattern based on desired motion command.
        """
        if not self.walk_active:
            return np.zeros(self.num_joints)

        # Simplified walking pattern generator
        # In a real robot, this would use more sophisticated gait generation

        t = time.time()

        # Basic walking gait parameters
        step_frequency = 1.0  # Hz
        step_length = self.motion_command[0] * 0.2  # Forward step size
        step_width = 0.1  # Lateral step distance

        phase = (t * step_frequency) % 1.0

        # Generate walking pattern
        walking_joints = np.zeros(self.num_joints)

        # Simplified walking pattern for legs
        left_swing_phase = phase
        right_swing_phase = (phase + 0.5) % 1.0  # Opposite phase for right leg

        # Left leg swing motion
        if left_swing_phase < 0.5:
            # Swing phase - lift and move forward
            swing_lift = math.sin(left_swing_phase * 2 * math.pi) * 0.1
            swing_forward = math.sin(left_swing_phase * 2 * math.pi) * step_length / 2
            walking_joints[2] += swing_forward  # Hip pitch
            walking_joints[4] -= swing_lift    # Ankle pitch (lift foot)
        else:
            # Stance phase - plant foot
            walking_joints[4] += 0.05  # Plant foot back down

        # Right leg swing motion
        if right_swing_phase < 0.5:
            # Swing phase - lift and move forward
            swing_lift = math.sin(right_swing_phase * 2 * math.pi) * 0.1
            swing_forward = math.sin(right_swing_phase * 2 * math.pi) * step_length / 2
            walking_joints[8] += swing_forward  # Hip pitch
            walking_joints[10] -= swing_lift   # Ankle pitch (lift foot)
        else:
            # Stance phase - plant foot
            walking_joints[10] += 0.05  # Plant foot back down

        # Add lateral adjustment based on desired side-step
        lateral_adjustment = self.motion_command[1] * 0.1
        walking_joints[1] += lateral_adjustment  # Left hip roll
        walking_joints[7] += lateral_adjustment  # Right hip roll

        # Add turning motion
        turn_adjustment = self.motion_command[2] * 0.05
        walking_joints[0] += turn_adjustment  # Left hip yaw
        walking_joints[6] -= turn_adjustment  # Right hip yaw

        return walking_joints

    def control_loop(self):
        """Main control loop running at 100Hz."""
        try:
            # Calculate balance corrections
            balance_corrections = self.balance_control()

            # Calculate walking pattern if walking is active
            walking_pattern = self.walking_pattern_generator()

            # Combine all control components
            total_corrections = balance_corrections + walking_pattern

            # Calculate desired joint positions
            desired_positions = self.current_joint_positions + total_corrections

            # Publish CoM and ZMP for visualization
            if len(self.com_buffer) > 0:
                current_com = self.com_buffer[-1]
                com_msg = PointStamped()
                com_msg.header.stamp = self.get_clock().now().to_msg()
                com_msg.header.frame_id = "base_link"
                com_msg.point.x = float(current_com[0])
                com_msg.point.y = float(current_com[1])
                com_msg.point.z = float(current_com[2])
                self.com_pub.publish(com_msg)

                # Publish ZMP
                current_zmp = self.calculate_zero_moment_point()
                zmp_msg = PointStamped()
                zmp_msg.header.stamp = self.get_clock().now().to_msg()
                zmp_msg.header.frame_id = "base_link"
                zmp_msg.point.x = float(current_zmp[0])
                zmp_msg.point.y = float(current_zmp[1])
                zmp_msg.point.z = float(current_zmp[2])
                self.zmp_pub.publish(zmp_msg)

            # Send joint trajectory command
            self.send_joint_trajectory(desired_positions)

            # Log status
            self.get_logger().debug(f"Control loop: balance={self.balance_active}, walk={self.walk_active}")

        except Exception as e:
            self.get_logger().error(f"Error in control loop: {e}")

    def send_joint_trajectory(self, positions):
        """Send joint trajectory command to robot."""
        try:
            traj_msg = JointTrajectory()
            traj_msg.joint_names = self.joint_names

            point = JointTrajectoryPoint()
            point.positions = [float(p) for p in positions]

            # Set small time from start (10ms) for real-time control
            point.time_from_start = Duration(sec=0, nanosec=10000000)  # 10ms

            traj_msg.points = [point]

            self.joint_trajectory_pub.publish(traj_msg)

        except Exception as e:
            self.get_logger().error(f"Error sending joint trajectory: {e}")


def main(args=None):
    """Main function to run the humanoid controller node."""
    print("Humanoid Robot Control with ROS 2")
    print("=================================")
    print("This example demonstrates:")
    print("- Balance control using ZMP theory")
    print("- Walking pattern generation")
    print("- Sensor integration and feedback control")
    print("- Real-time control with ROS 2")
    print()
    print("Controls (via joystick):")
    print("- Axes 0,1: Move forward/backward, left/right")
    print("- Axis 3: Rotate in place")
    print("- Button 0: Toggle balance control")
    print("- Button 1: Toggle walking mode")
    print()

    rclpy.init(args=args)

    controller = HumanoidController()

    try:
        print("Starting humanoid controller node...")
        rclpy.spin(controller)
    except KeyboardInterrupt:
        print("\nShutting down humanoid controller...")
    finally:
        controller.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()