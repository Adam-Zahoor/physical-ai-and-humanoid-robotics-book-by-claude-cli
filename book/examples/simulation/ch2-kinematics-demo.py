#!/usr/bin/env python3
"""
Chapter 2: Kinematics Demo
This simulation demonstrates forward and inverse kinematics for a simple 2D robot arm.
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
import math


class SimpleArm:
    """A simple 2D robot arm to demonstrate kinematics concepts."""

    def __init__(self, lengths=[1.0, 1.0]):
        """
        Initialize robot arm with given link lengths.
        lengths: list of link lengths [l1, l2, ...]
        """
        self.lengths = lengths
        self.num_joints = len(lengths)
        self.joint_angles = [0.0] * self.num_joints  # In radians

    def forward_kinematics(self, angles=None):
        """
        Calculate end-effector position from joint angles.
        Returns list of joint positions [base, joint1, joint2, ..., end_effector]
        """
        if angles is None:
            angles = self.joint_angles

        positions = [(0, 0)]  # Base position
        current_angle = 0  # Absolute angle in world frame

        for i, (length, angle) in enumerate(zip(self.lengths, angles)):
            current_angle += angle
            prev_x, prev_y = positions[-1]
            new_x = prev_x + length * math.cos(current_angle)
            new_y = prev_y + length * math.sin(current_angle)
            positions.append((new_x, new_y))

        return positions

    def inverse_kinematics(self, target_x, target_y, elbow_up=True):
        """
        Calculate joint angles to reach target position (2-DOF planar arm).
        Returns joint angles [theta1, theta2] or None if target is unreachable.
        """
        if len(self.lengths) != 2:
            raise NotImplementedError("Inverse kinematics only implemented for 2-DOF arm")

        l1, l2 = self.lengths

        # Distance from origin to target
        r = math.sqrt(target_x**2 + target_y**2)

        # Check if target is reachable
        if r > l1 + l2:
            return None  # Target is too far
        if r < abs(l1 - l2):
            return None  # Target is too close

        # Calculate second joint angle
        cos_theta2 = (l1**2 + l2**2 - r**2) / (2 * l1 * l2)
        # Clamp to avoid numerical errors
        cos_theta2 = max(-1, min(1, cos_theta2))
        theta2 = math.acos(cos_theta2)

        if not elbow_up:
            theta2 = -theta2

        # Calculate first joint angle
        alpha = math.atan2(target_y, target_x)
        beta = math.atan2(l2 * math.sin(theta2), l1 + l2 * math.cos(theta2))
        theta1 = alpha - beta

        return [theta1, theta2]

    def set_angles(self, angles):
        """Set joint angles."""
        if len(angles) != self.num_joints:
            raise ValueError(f"Expected {self.num_joints} angles, got {len(angles)}")
        self.joint_angles = angles

    def get_end_effector(self):
        """Get current end-effector position."""
        positions = self.forward_kinematics()
        return positions[-1]


def animate_arm_movement():
    """Animate the robot arm moving to different positions."""
    arm = SimpleArm([1.0, 0.8])  # Two-segment arm

    # Define target positions
    targets = [
        (1.2, 0.5),
        (0.8, 1.0),
        (-0.5, 1.2),
        (-1.0, -0.5),
        (0.5, -1.0),
        (1.2, 0.5)  # Return to start
    ]

    # Set up the plot
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.set_xlim(-2.5, 2.5)
    ax.set_ylim(-2.0, 2.0)
    ax.set_aspect('equal')
    ax.set_title('Robot Arm Kinematics: Forward and Inverse Kinematics Demo')
    ax.grid(True, alpha=0.3)

    # Initialize plot elements
    arm_line, = ax.plot([], [], 'o-', lw=4, markersize=10, label='Robot Arm')
    target_point = ax.scatter([], [], c='red', s=100, marker='x', label='Target')
    end_effector = ax.scatter([], [], c='blue', s=100, marker='o', label='End Effector')
    path_line, = ax.plot([], [], 'g--', alpha=0.5, label='End Effector Path')

    # Store path for visualization
    path_x, path_y = [], []

    print("Robot Arm Kinematics Demo")
    print("This simulation demonstrates forward and inverse kinematics:")
    print("- Forward kinematics: calculating end-effector position from joint angles")
    print("- Inverse kinematics: calculating joint angles to reach a target position")
    print()

    # Animate movement to each target
    for i, (target_x, target_y) in enumerate(targets):
        print(f"Moving to target {i+1}: ({target_x:.1f}, {target_y:.1f})")

        # Calculate inverse kinematics
        angles = arm.inverse_kinematics(target_x, target_y, elbow_up=(i % 2 == 0))
        if angles is None:
            print(f"  Target unreachable!")
            continue

        print(f"  Calculated angles: θ1={math.degrees(angles[0]):.1f}°, θ2={math.degrees(angles[1]):.1f}°")

        # Set the angles
        arm.set_angles(angles)

        # Calculate forward kinematics to verify
        positions = arm.forward_kinematics()
        end_x, end_y = positions[-1]
        print(f"  End-effector at: ({end_x:.2f}, {end_y:.2f})")
        print(f"  Error from target: {math.sqrt((end_x-target_x)**2 + (end_y-target_y)**2):.3f}")
        print()

        # Update visualization
        x_vals = [pos[0] for pos in positions]
        y_vals = [pos[1] for pos in positions]

        arm_line.set_data(x_vals, y_vals)
        target_point.set_offsets([target_x, target_y])
        end_effector.set_offsets([end_x, end_y])

        # Add to path
        path_x.append(end_x)
        path_y.append(end_y)
        path_line.set_data(path_x, path_y)

        # Pause for animation
        plt.pause(1.5)

    # Add legend and labels
    ax.legend()
    ax.set_xlabel('X (m)')
    ax.set_ylabel('Y (m)')

    print("Animation complete!")
    print()
    print("Key Observations:")
    print("- Inverse kinematics calculates the joint angles needed to reach a target")
    print("- Multiple solutions may exist (elbow-up vs elbow-down configurations)")
    print("- Targets outside the workspace are unreachable")
    print("- Forward kinematics verifies the end-effector position")

    plt.show()


def demonstrate_kinematics_concepts():
    """Demonstrate basic kinematics concepts with examples."""
    print("Kinematics Concepts Demonstration")
    print("=" * 40)

    # Create a simple arm
    arm = SimpleArm([1.0, 0.8])

    # Example 1: Forward kinematics
    print("\n1. Forward Kinematics Example:")
    print("   Setting joint angles: θ1=45°, θ2=30°")
    angles = [math.radians(45), math.radians(30)]
    arm.set_angles(angles)
    positions = arm.forward_kinematics()
    end_pos = positions[-1]
    print(f"   End-effector position: ({end_pos[0]:.2f}, {end_pos[1]:.2f})")

    # Example 2: Inverse kinematics
    print("\n2. Inverse Kinematics Example:")
    target = (1.2, 0.5)
    print(f"   Target position: ({target[0]}, {target[1]})")
    ik_angles = arm.inverse_kinematics(target[0], target[1])
    if ik_angles:
        print(f"   Calculated joint angles: θ1={math.degrees(ik_angles[0]):.1f}°, θ2={math.degrees(ik_angles[1]):.1f}°")
        # Verify with forward kinematics
        arm.set_angles(ik_angles)
        fk_positions = arm.forward_kinematics()
        fk_end = fk_positions[-1]
        print(f"   Verified end-effector: ({fk_end[0]:.2f}, {fk_end[1]:.2f})")
        error = math.sqrt((fk_end[0]-target[0])**2 + (fk_end[1]-target[1])**2)
        print(f"   Error: {error:.3f}")
    else:
        print("   Target is unreachable!")

    # Example 3: Workspace analysis
    print("\n3. Workspace Analysis:")
    print("   Maximum reach:", sum(arm.lengths))
    print("   Minimum reach:", max(arm.lengths) - min(arm.lengths))
    print("   The arm can reach any point within this annular region")

    print("\n" + "=" * 40)


def main():
    """Run the kinematics demonstration."""
    demonstrate_kinematics_concepts()
    animate_arm_movement()


if __name__ == "__main__":
    main()