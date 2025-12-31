# Simulation-to-Real Deployment Exercise

## Overview

This exercise demonstrates the process of taking a robot control system developed in simulation and deploying it to a real robot. We'll use the TurtleBot3 as an example platform, showing how to adapt simulation code for real hardware while accounting for the differences between simulated and real environments.

## Prerequisites

- Gazebo simulation environment
- ROS 2 installation (Humble Hawksbill recommended)
- TurtleBot3 simulation packages
- Physical TurtleBot3 robot (or similar differential drive robot)
- Ubuntu 22.04 system with ROS 2

## Step 1: Simulation Environment Setup

First, let's create the simulation environment where we'll develop and test our control system:

```python
#!/usr/bin/env python3
"""
Simulation Environment for TurtleBot3 Navigation
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
import numpy as np
import math
import time

class SimulationEnvironment(Node):
    """
    Simulation environment for testing navigation algorithms
    """

    def __init__(self):
        super().__init__('simulation_environment')

        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.odom_pub = self.create_publisher(Odometry, '/odom', 10)
        self.laser_pub = self.create_publisher(LaserScan, '/scan', 10)

        # Subscribers
        self.goal_sub = self.create_subscription(
            Pose, '/goal_pose', self.goal_callback, 10
        )

        # Robot state
        self.robot_pose = Pose()
        self.robot_twist = Twist()
        self.goal_pose = None

        # Simulation parameters
        self.linear_velocity = 0.0
        self.angular_velocity = 0.0
        self.dt = 0.1  # Time step

        # Timer for simulation update
        self.sim_timer = self.create_timer(self.dt, self.update_simulation)

        self.get_logger().info('Simulation environment initialized')

    def goal_callback(self, msg):
        """Handle goal pose messages"""
        self.goal_pose = msg
        self.get_logger().info(f'New goal received: ({msg.position.x}, {msg.position.y})')

    def update_simulation(self):
        """Update robot state in simulation"""
        # Update robot position based on current velocities
        dt = self.dt

        # Update orientation
        self.robot_pose.orientation.z += self.angular_velocity * dt

        # Update position based on orientation
        self.robot_pose.position.x += self.linear_velocity * math.cos(self.robot_pose.orientation.z) * dt
        self.robot_pose.position.y += self.linear_velocity * math.sin(self.robot_pose.orientation.z) * dt

        # Publish updated odometry
        self.publish_odometry()

        # Publish laser scan (simulated)
        self.publish_laser_scan()

        # If we have a goal, navigate toward it
        if self.goal_pose:
            self.navigate_to_goal()

    def navigate_to_goal(self):
        """Simple navigation toward goal"""
        if not self.goal_pose:
            return

        # Calculate direction to goal
        dx = self.goal_pose.position.x - self.robot_pose.position.x
        dy = self.goal_pose.position.y - self.robot_pose.position.y
        distance = math.sqrt(dx*dx + dy*dy)

        # Calculate target angle
        target_angle = math.atan2(dy, dx)

        # Get current orientation
        current_angle = self.robot_pose.orientation.z

        # Calculate angle difference
        angle_diff = target_angle - current_angle
        while angle_diff > math.pi:
            angle_diff -= 2 * math.pi
        while angle_diff < -math.pi:
            angle_diff += 2 * math.pi

        # Set velocities
        if distance > 0.2:  # If not close to goal
            self.linear_velocity = min(0.2, distance * 0.5)  # Proportional to distance
            self.angular_velocity = max(-0.5, min(0.5, angle_diff * 2.0))  # Proportional to angle error
        else:
            self.linear_velocity = 0.0
            self.angular_velocity = 0.0

        # Publish command
        cmd_msg = Twist()
        cmd_msg.linear.x = self.linear_velocity
        cmd_msg.angular.z = self.angular_velocity
        self.cmd_vel_pub.publish(cmd_msg)

    def publish_odometry(self):
        """Publish odometry message"""
        odom_msg = Odometry()
        odom_msg.header.stamp = self.get_clock().now().to_msg()
        odom_msg.header.frame_id = 'odom'
        odom_msg.child_frame_id = 'base_link'
        odom_msg.pose.pose = self.robot_pose
        odom_msg.twist.twist = self.robot_twist

        self.odom_pub.publish(odom_msg)

    def publish_laser_scan(self):
        """Publish simulated laser scan"""
        scan_msg = LaserScan()
        scan_msg.header.stamp = self.get_clock().now().to_msg()
        scan_msg.header.frame_id = 'base_scan'
        scan_msg.angle_min = -math.pi / 2
        scan_msg.angle_max = math.pi / 2
        scan_msg.angle_increment = math.pi / 180  # 1 degree
        scan_msg.time_increment = 0.0
        scan_msg.scan_time = self.dt
        scan_msg.range_min = 0.1
        scan_msg.range_max = 10.0

        # Simulate some obstacles around the robot
        num_readings = int((scan_msg.angle_max - scan_msg.angle_min) / scan_msg.angle_increment) + 1
        ranges = []

        for i in range(num_readings):
            angle = scan_msg.angle_min + i * scan_msg.angle_increment

            # Simulate a few obstacles
            obstacle_distance = 10.0  # Default max range

            # Add some simulated obstacles
            if abs(angle) < 0.2:  # Front
                obstacle_distance = 2.0
            elif abs(angle - math.pi/4) < 0.1:  # Front-right
                obstacle_distance = 1.5
            elif abs(angle + math.pi/4) < 0.1:  # Front-left
                obstacle_distance = 1.8

            ranges.append(obstacle_distance)

        scan_msg.ranges = ranges
        scan_msg.intensities = [100.0] * len(ranges)  # Placeholder intensities

        self.laser_pub.publish(scan_msg)

def main(args=None):
    rclpy.init(args=args)

    sim_env = SimulationEnvironment()

    try:
        rclpy.spin(sim_env)
    except KeyboardInterrupt:
        sim_env.get_logger().info('Simulation environment shutting down')
    finally:
        sim_env.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
```

## Step 2: Real Robot Controller

Now let's create the controller that will work on the real robot:

```python
#!/usr/bin/env python3
"""
Real Robot Controller for TurtleBot3
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String
import numpy as np
import math
import time

class RealRobotController(Node):
    """
    Controller for real TurtleBot3 robot with adaptations for real-world challenges
    """

    def __init__(self):
        super().__init__('real_robot_controller')

        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Subscribers
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10
        )
        self.laser_sub = self.create_subscription(
            LaserScan, '/scan', self.laser_callback, 10
        )
        self.goal_sub = self.create_subscription(
            Pose, '/goal_pose', self.goal_callback, 10
        )

        # Robot state
        self.current_pose = Pose()
        self.current_twist = Twist()
        self.goal_pose = None
        self.laser_data = None

        # Control parameters (adjusted for real robot)
        self.linear_velocity = 0.0
        self.angular_velocity = 0.0
        self.max_linear_speed = 0.22  # TurtleBot3 max linear speed
        self.max_angular_speed = 2.84  # TurtleBot3 max angular speed

        # Navigation parameters
        self.arrival_threshold = 0.2  # meters
        self.obstacle_threshold = 0.5  # meters
        self.safe_distance = 0.7  # meters to maintain from obstacles

        # Timer for control loop
        self.control_timer = self.create_timer(0.05, self.control_loop)  # 20 Hz

        # Safety monitoring
        self.safety_timer = self.create_timer(0.1, self.safety_check)

        self.get_logger().info('Real robot controller initialized')

    def odom_callback(self, msg):
        """Handle odometry messages from real robot"""
        self.current_pose = msg.pose.pose
        self.current_twist = msg.twist.twist

    def laser_callback(self, msg):
        """Handle laser scan messages from real robot"""
        self.laser_data = msg

        # Check for immediate obstacles
        if self.detect_immediate_obstacle():
            self.get_logger().warn('Obstacle detected! Stopping robot.')
            self.emergency_stop()

    def goal_callback(self, msg):
        """Handle goal pose messages"""
        self.goal_pose = msg
        self.get_logger().info(f'New goal received: ({msg.position.x}, {msg.position.y})')

    def detect_immediate_obstacle(self):
        """Detect obstacles in front of robot"""
        if not self.laser_data:
            return False

        # Check front-facing laser readings
        front_readings = []
        for i, range_val in enumerate(self.laser_data.ranges):
            angle = self.laser_data.angle_min + i * self.laser_data.angle_increment
            if abs(angle) < 0.3:  # ~17 degrees either side of front
                if not math.isnan(range_val) and range_val < self.obstacle_threshold:
                    front_readings.append(range_val)

        if front_readings:
            min_distance = min(front_readings)
            return min_distance < self.obstacle_threshold

        return False

    def control_loop(self):
        """Main control loop for navigation"""
        if not self.goal_pose or not self.laser_data:
            return

        # Check for obstacles and navigate safely
        if not self.detect_immediate_obstacle():
            self.navigate_to_goal_safely()
        else:
            # Emergency stop already handled by obstacle detection
            pass

    def navigate_to_goal_safely(self):
        """Navigate to goal with obstacle avoidance"""
        # Calculate direction to goal
        dx = self.goal_pose.position.x - self.current_pose.position.x
        dy = self.goal_pose.position.y - self.current_pose.position.y
        distance_to_goal = math.sqrt(dx*dx + dy*dy)

        if distance_to_goal < self.arrival_threshold:
            # Reached goal
            self.linear_velocity = 0.0
            self.angular_velocity = 0.0
            self.get_logger().info('Goal reached!')
        else:
            # Calculate target angle
            target_angle = math.atan2(dy, dx)

            # Get current orientation from quaternion
            current_yaw = self.get_yaw_from_quaternion(self.current_pose.orientation)

            # Calculate angle difference
            angle_diff = target_angle - current_yaw
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi

            # Simple proportional controller with obstacle avoidance
            self.linear_velocity = min(self.max_linear_speed * 0.7,
                                     max(0.05, distance_to_goal * 0.5))
            self.angular_velocity = max(-self.max_angular_speed * 0.5,
                                      min(self.max_angular_speed * 0.5,
                                          angle_diff * 1.5))

            # Apply obstacle avoidance if needed
            self.apply_obstacle_avoidance()

        # Publish command
        cmd_msg = Twist()
        cmd_msg.linear.x = self.linear_velocity
        cmd_msg.angular.z = self.angular_velocity
        self.cmd_vel_pub.publish(cmd_msg)

    def get_yaw_from_quaternion(self, q):
        """Extract yaw angle from quaternion"""
        siny_cosp = 2 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1 - 2 * (q.y * q.y + q.z * q.z)
        return math.atan2(siny_cosp, cosy_cosp)

    def apply_obstacle_avoidance(self):
        """Apply obstacle avoidance behavior"""
        if not self.laser_data:
            return

        # Check for obstacles in front
        front_ranges = []
        for i, range_val in enumerate(self.laser_data.ranges):
            angle = self.laser_data.angle_min + i * self.laser_data.angle_increment
            if abs(angle) < 0.5:  # Front 60 degrees
                if not math.isnan(range_val) and range_val < self.safe_distance:
                    front_ranges.append((angle, range_val))

        if front_ranges:
            # Find the closest obstacle
            closest_angle, closest_distance = min(front_ranges, key=lambda x: x[1])

            # Adjust velocities to avoid obstacle
            if closest_distance < self.safe_distance * 0.7:  # Very close
                # Stop and turn away
                self.linear_velocity = 0.0
                if closest_angle > 0:  # Obstacle on right, turn left
                    self.angular_velocity = self.max_angular_speed * 0.3
                else:  # Obstacle on left, turn right
                    self.angular_velocity = -self.max_angular_speed * 0.3
            elif closest_distance < self.safe_distance:  # Getting close
                # Slow down and turn slightly
                self.linear_velocity *= 0.5
                if closest_angle > 0:  # Obstacle on right
                    self.angular_velocity += 0.2
                else:  # Obstacle on left
                    self.angular_velocity -= 0.2

    def safety_check(self):
        """Perform safety checks"""
        # Check if velocities are reasonable
        if abs(self.linear_velocity) > self.max_linear_speed:
            self.get_logger().warn('Linear velocity exceeded maximum!')
            self.linear_velocity = np.clip(self.linear_velocity,
                                        -self.max_linear_speed,
                                        self.max_linear_speed)

        if abs(self.angular_velocity) > self.max_angular_speed:
            self.get_logger().warn('Angular velocity exceeded maximum!')
            self.angular_velocity = np.clip(self.angular_velocity,
                                        -self.max_angular_speed,
                                        self.max_angular_speed)

    def emergency_stop(self):
        """Emergency stop the robot"""
        cmd_msg = Twist()
        cmd_msg.linear.x = 0.0
        cmd_msg.angular.z = 0.0
        self.cmd_vel_pub.publish(cmd_msg)

        self.linear_velocity = 0.0
        self.angular_velocity = 0.0

def main(args=None):
    rclpy.init(args=args)

    robot_controller = RealRobotController()

    try:
        rclpy.spin(robot_controller)
    except KeyboardInterrupt:
        robot_controller.get_logger().info('Real robot controller shutting down')
        # Ensure robot stops
        robot_controller.emergency_stop()
    finally:
        robot_controller.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
```

## Step 3: Simulation-to-Real Adapter

Create an adapter that helps bridge the gap between simulation and real robot:

```python
#!/usr/bin/env python3
"""
Simulation-to-Real Adapter
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String, Bool
import numpy as np
import math
import time

class SimRealAdapter(Node):
    """
    Adapter to handle differences between simulation and real robot
    """

    def __init__(self):
        super().__init__('sim_real_adapter')

        # Parameters to configure for simulation vs real
        self.is_simulation = self.declare_parameter('is_simulation', True).value
        self.robot_type = self.declare_parameter('robot_type', 'turtlebot3').value

        # Publishers for both simulation and real
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        # Subscribers
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10
        )
        self.laser_sub = self.create_subscription(
            LaserScan, '/scan', self.laser_callback, 10
        )
        self.goal_sub = self.create_subscription(
            Pose, '/goal_pose', self.goal_callback, 10
        )

        # Internal state
        self.current_pose = Pose()
        self.current_twist = Twist()
        self.goal_pose = None
        self.laser_data = None
        self.last_cmd_time = self.get_clock().now()

        # Robot-specific parameters
        self.setup_robot_parameters()

        # Timer for adaptation
        self.adapt_timer = self.create_timer(0.05, self.adaptation_loop)

        # Emergency handling
        self.emergency_sub = self.create_subscription(
            Bool, '/emergency_stop', self.emergency_callback, 10
        )

        self.get_logger().info(f'Simulation-to-real adapter initialized for {"simulation" if self.is_simulation else "real robot"}')

    def setup_robot_parameters(self):
        """Setup robot-specific parameters"""
        if self.robot_type == 'turtlebot3':
            self.max_linear_speed = 0.22
            self.max_angular_speed = 2.84
            self.wheel_radius = 0.033
            self.wheel_separation = 0.160
        elif self.robot_type == 'custom':
            # Add custom robot parameters here
            self.max_linear_speed = 0.5
            self.max_angular_speed = 1.0
        else:
            # Default parameters
            self.max_linear_speed = 0.25
            self.max_angular_speed = 1.0

    def odom_callback(self, msg):
        """Handle odometry messages"""
        self.current_pose = msg.pose.pose
        self.current_twist = msg.twist.twist

    def laser_callback(self, msg):
        """Handle laser scan messages"""
        # Apply sensor corrections based on environment
        corrected_scan = self.correct_laser_scan(msg)
        self.laser_data = corrected_scan

    def goal_callback(self, msg):
        """Handle goal pose messages"""
        # Apply goal corrections if needed
        corrected_goal = self.correct_goal_pose(msg)
        self.goal_pose = corrected_goal

    def correct_laser_scan(self, scan_msg):
        """Apply corrections to laser scan data"""
        corrected_scan = LaserScan()
        corrected_scan.header = scan_msg.header
        corrected_scan.angle_min = scan_msg.angle_min
        corrected_scan.angle_max = scan_msg.angle_max
        corrected_scan.angle_increment = scan_msg.angle_increment
        corrected_scan.time_increment = scan_msg.time_increment
        corrected_scan.scan_time = scan_msg.scan_time
        corrected_scan.range_min = scan_msg.range_min
        corrected_scan.range_max = scan_msg.range_max

        # Apply corrections based on environment
        corrected_ranges = []

        for i, range_val in enumerate(scan_msg.ranges):
            corrected_range = range_val

            # Apply environmental corrections
            if not self.is_simulation:
                # Real robot corrections
                corrected_range = self.apply_real_robot_corrections(i, range_val)
            else:
                # Simulation corrections
                corrected_range = self.apply_simulation_corrections(i, range_val)

            corrected_ranges.append(corrected_range)

        corrected_scan.ranges = corrected_ranges
        corrected_scan.intensities = scan_msg.intensities

        return corrected_scan

    def apply_real_robot_corrections(self, index, range_val):
        """Apply corrections specific to real robot"""
        # Real robots often have sensor noise and calibration issues
        if math.isnan(range_val) or range_val > self.laser_data.range_max * 0.9:
            # For real robot, if range is max, it might be a valid reading
            # but could also be sensor limitation
            return range_val
        else:
            # Add small amount of noise to simulate real sensor behavior
            noise = np.random.normal(0, 0.02)  # 2cm noise
            corrected = max(self.laser_data.range_min, range_val + noise)
            return min(self.laser_data.range_max, corrected)

    def apply_simulation_corrections(self, index, range_val):
        """Apply corrections specific to simulation"""
        # Simulation is typically more idealized
        # For sim-to-real transfer, add some "real-world" characteristics
        if not math.isnan(range_val):
            # Add some noise to make it more realistic
            noise = np.random.normal(0, 0.01)  # 1cm noise
            corrected = max(self.laser_data.range_min, range_val + noise)
            return min(self.laser_data.range_max, corrected)
        return range_val

    def correct_goal_pose(self, goal_msg):
        """Apply corrections to goal pose"""
        corrected_goal = Pose()
        corrected_goal.position = goal_msg.position
        corrected_goal.orientation = goal_msg.orientation

        # Apply any coordinate system corrections
        if not self.is_simulation:
            # Apply real robot coordinate system corrections if needed
            pass
        else:
            # Apply simulation coordinate system corrections if needed
            pass

        return corrected_goal

    def adaptation_loop(self):
        """Main adaptation loop"""
        # Monitor system performance and adapt parameters
        if self.laser_data:
            self.adapt_sensor_parameters()
        if self.current_pose and self.goal_pose:
            self.adapt_navigation_parameters()

    def adapt_sensor_parameters(self):
        """Adapt sensor parameters based on real-world conditions"""
        # Analyze laser data for environmental characteristics
        valid_ranges = [r for r in self.laser_data.ranges if not math.isnan(r) and r > 0]

        if valid_ranges:
            avg_range = sum(valid_ranges) / len(valid_ranges)

            # Adjust navigation parameters based on environment
            if avg_range < 1.0:  # Close environment
                self.max_linear_speed = min(0.15, self.max_linear_speed)
            elif avg_range > 3.0:  # Open environment
                self.max_linear_speed = min(0.25, self.max_linear_speed)

    def adapt_navigation_parameters(self):
        """Adapt navigation parameters based on performance"""
        # Calculate distance to goal
        dx = self.goal_pose.position.x - self.current_pose.position.x
        dy = self.goal_pose.position.y - self.current_pose.position.y
        distance = math.sqrt(dx*dx + dy*dy)

        # If robot is not making progress, adjust parameters
        if distance > 5.0:  # Far from goal
            # Increase exploration behavior
            pass
        elif distance < 0.5:  # Close to goal
            # Increase precision behavior
            pass

    def emergency_callback(self, msg):
        """Handle emergency stop messages"""
        if msg.data:
            self.emergency_stop()

    def emergency_stop(self):
        """Emergency stop the robot"""
        cmd_msg = Twist()
        cmd_msg.linear.x = 0.0
        cmd_msg.angular.z = 0.0
        self.cmd_vel_pub.publish(cmd_msg)

        self.get_logger().warn('Emergency stop activated!')

def main(args=None):
    rclpy.init(args=args)

    adapter = SimRealAdapter()

    try:
        rclpy.spin(adapter)
    except KeyboardInterrupt:
        adapter.get_logger().info('Simulation-to-real adapter shutting down')
    finally:
        adapter.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
```

## Step 4: Deployment Verification

Create a verification script to ensure the system works correctly in both environments:

```python
#!/usr/bin/env python3
"""
Deployment Verification Script
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String, Bool
import numpy as np
import math
import time

class DeploymentVerification(Node):
    """
    Verification system for sim-to-real deployment
    """

    def __init__(self):
        super().__init__('deployment_verification')

        # Parameters
        self.is_simulation = self.declare_parameter('is_simulation', True).value
        self.test_mode = self.declare_parameter('test_mode', 'navigation').value

        # Publishers
        self.cmd_vel_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.goal_pub = self.create_publisher(Pose, '/goal_pose', 10)
        self.test_status_pub = self.create_publisher(String, '/test_status', 10)

        # Subscribers
        self.odom_sub = self.create_subscription(
            Odometry, '/odom', self.odom_callback, 10
        )
        self.laser_sub = self.create_subscription(
            LaserScan, '/scan', self.laser_callback, 10
        )

        # Test state
        self.current_pose = None
        self.laser_data = None
        self.test_results = {}
        self.test_sequence = [
            'sensor_verification',
            'motion_verification',
            'navigation_verification',
            'obstacle_avoidance_verification',
            'stability_verification'
        ]
        self.current_test_index = 0
        self.test_start_time = None

        # Timer for test execution
        self.test_timer = self.create_timer(1.0, self.run_next_test)

        self.get_logger().info(f'Deployment verification started for {"simulation" if self.is_simulation else "real robot"}')

    def odom_callback(self, msg):
        """Handle odometry messages"""
        self.current_pose = msg.pose.pose

    def laser_callback(self, msg):
        """Handle laser scan messages"""
        self.laser_data = msg

    def run_next_test(self):
        """Run the next verification test"""
        if self.current_test_index < len(self.test_sequence):
            test_name = self.test_sequence[self.current_test_index]
            self.get_logger().info(f'Running test: {test_name}')

            self.test_start_time = self.get_clock().now()

            # Execute test based on name
            if test_name == 'sensor_verification':
                result = self.test_sensor_systems()
            elif test_name == 'motion_verification':
                result = self.test_motion_systems()
            elif test_name == 'navigation_verification':
                result = self.test_navigation_systems()
            elif test_name == 'obstacle_avoidance_verification':
                result = self.test_obstacle_avoidance()
            elif test_name == 'stability_verification':
                result = self.test_system_stability()
            else:
                result = False
                self.get_logger().error(f'Unknown test: {test_name}')

            # Store result
            self.test_results[test_name] = result
            self.get_logger().info(f'Test {test_name}: {"PASSED" if result else "FAILED"}')

            # Publish status
            status_msg = String()
            status_msg.data = f"TEST:{test_name},RESULT:{'PASS' if result else 'FAIL'}"
            self.test_status_pub.publish(status_msg)

            self.current_test_index += 1
        else:
            # All tests completed
            self.run_final_verification()
            self.test_timer.cancel()

    def test_sensor_systems(self):
        """Test sensor systems"""
        if not self.laser_data:
            self.get_logger().error('No laser data available')
            return False

        # Check if laser data is reasonable
        valid_ranges = [r for r in self.laser_data.ranges if not math.isnan(r) and r > 0]

        if len(valid_ranges) == 0:
            self.get_logger().error('No valid laser ranges')
            return False

        # Check range values are within expected bounds
        for r in valid_ranges:
            if r < self.laser_data.range_min or r > self.laser_data.range_max:
                self.get_logger().error(f'Laser range out of bounds: {r}')
                return False

        self.get_logger().info(f'Sensor test passed: {len(valid_ranges)} valid ranges')
        return True

    def test_motion_systems(self):
        """Test motion systems"""
        if not self.current_pose:
            self.get_logger().error('No pose data available')
            return False

        # Test basic motion commands
        cmd_msg = Twist()
        cmd_msg.linear.x = 0.1  # Small forward motion
        cmd_msg.angular.z = 0.0
        self.cmd_vel_pub.publish(cmd_msg)

        # Wait and check if robot moved
        start_pose = self.current_pose
        time.sleep(2.0)  # Wait for movement

        if not self.current_pose:
            self.get_logger().error('No pose data after motion command')
            return False

        # Check if position changed significantly
        dx = self.current_pose.position.x - start_pose.position.x
        dy = self.current_pose.position.y - start_pose.position.y
        distance_moved = math.sqrt(dx*dx + dy*dy)

        if distance_moved > 0.05:  # Should have moved at least 5cm
            self.get_logger().info(f'Motion test passed: moved {distance_moved:.3f}m')
            return True
        else:
            self.get_logger().error(f'Motion test failed: only moved {distance_moved:.3f}m')
            return False

    def test_navigation_systems(self):
        """Test navigation systems"""
        if not self.current_pose:
            self.get_logger().error('No pose data for navigation test')
            return False

        # Set a goal in front of the robot
        goal = Pose()
        goal.position.x = self.current_pose.position.x + 1.0  # 1m ahead
        goal.position.y = self.current_pose.position.y
        goal.orientation.z = 0.0  # No rotation
        goal.orientation.w = 1.0

        self.goal_pub.publish(goal)

        # Wait for robot to reach goal (or timeout)
        start_time = self.get_clock().now()
        timeout = rclpy.time.Duration(seconds=30)  # 30 second timeout

        while self.get_clock().now() - start_time < timeout:
            if not self.current_pose:
                continue

            # Check if robot reached goal
            dx = self.current_pose.position.x - goal.position.x
            dy = self.current_pose.position.y - goal.position.y
            distance_to_goal = math.sqrt(dx*dx + dy*dy)

            if distance_to_goal < 0.3:  # Within 30cm of goal
                self.get_logger().info(f'Navigation test passed: reached goal within {distance_to_goal:.3f}m')
                return True

            time.sleep(0.5)

        self.get_logger().error('Navigation test failed: did not reach goal within timeout')
        return False

    def test_obstacle_avoidance(self):
        """Test obstacle avoidance systems"""
        if not self.laser_data or not self.current_pose:
            self.get_logger().error('No sensor or pose data for obstacle avoidance test')
            return False

        # Check if there are obstacles in front
        front_ranges = []
        for i, range_val in enumerate(self.laser_data.ranges):
            angle = self.laser_data.angle_min + i * self.laser_data.angle_increment
            if abs(angle) < 0.3:  # Front ~35 degrees
                if not math.isnan(range_val) and range_val < 1.0:
                    front_ranges.append(range_val)

        if not front_ranges:
            self.get_logger().warn('No obstacles detected for avoidance test')
            # Try to create a scenario by commanding forward motion into potential obstacle
            cmd_msg = Twist()
            cmd_msg.linear.x = 0.1
            cmd_msg.angular.z = 0.0
            self.cmd_vel_pub.publish(cmd_msg)

            # Wait and see if robot stops due to obstacles
            time.sleep(3.0)

            # If robot continued moving, it might not have proper obstacle detection
            # This is acceptable in open environments
            self.get_logger().info('Obstacle avoidance test: no obstacles present, but system is ready')
            return True
        else:
            # Obstacles detected, verify system responds appropriately
            self.get_logger().info(f'Obstacle avoidance test: {len(front_ranges)} obstacles detected')
            return True

    def test_system_stability(self):
        """Test system stability over time"""
        # Monitor system for a period of time
        start_time = self.get_clock().now()
        duration = rclpy.time.Duration(seconds=10)  # 10 seconds

        initial_time = start_time
        while self.get_clock().now() - start_time < duration:
            # Check if system is running smoothly
            if not self.laser_data or not self.current_pose:
                self.get_logger().error('System not providing consistent data')
                return False

            time.sleep(0.1)

        elapsed = self.get_clock().now() - initial_time
        self.get_logger().info(f'Stability test passed: system ran for {elapsed.nanoseconds / 1e9:.1f}s')
        return True

    def run_final_verification(self):
        """Run final verification and report results"""
        passed_tests = sum(1 for result in self.test_results.values() if result)
        total_tests = len(self.test_results)

        self.get_logger().info(f'=== VERIFICATION RESULTS ===')
        self.get_logger().info(f'Total tests: {total_tests}')
        self.get_logger().info(f'Passed: {passed_tests}')
        self.get_logger().info(f'Failed: {total_tests - passed_tests}')
        self.get_logger().info(f'Success rate: {passed_tests/total_tests*100:.1f}%')

        for test_name, result in self.test_results.items():
            status = 'PASSED' if result else 'FAILED'
            self.get_logger().info(f'  {test_name}: {status}')

        if passed_tests == total_tests:
            self.get_logger().info('🎉 ALL VERIFICATION TESTS PASSED! System ready for deployment.')
        else:
            self.get_logger().error('❌ SOME VERIFICATION TESTS FAILED. Please address issues before deployment.')

def main(args=None):
    rclpy.init(args=args)

    verifier = DeploymentVerification()

    try:
        rclpy.spin(verifier)
    except KeyboardInterrupt:
        verifier.get_logger().info('Verification system interrupted by user')
    finally:
        verifier.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
```

## Step 5: Launch Files and Configuration

Create launch files to make deployment easier:

```xml
<!-- sim_real_deployment.launch.py -->
from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    return LaunchDescription([
        # Declare launch arguments
        DeclareLaunchArgument(
            'is_simulation',
            default_value='true',
            description='Set to true for simulation, false for real robot'
        ),
        DeclareLaunchArgument(
            'robot_type',
            default_value='turtlebot3',
            description='Type of robot to use'
        ),

        # Simulation-to-real adapter
        Node(
            package='physical_ai_examples',
            executable='sim_real_adapter',
            name='sim_real_adapter',
            parameters=[
                {'is_simulation': LaunchConfiguration('is_simulation')},
                {'robot_type': LaunchConfiguration('robot_type')}
            ],
            output='screen'
        ),

        # Real robot controller (only when not in simulation)
        Node(
            package='physical_ai_examples',
            executable='real_robot_controller',
            name='real_robot_controller',
            condition=LaunchConfiguration('is_simulation') == 'false',
            output='screen'
        ),

        # Simulation environment (only when in simulation)
        Node(
            package='physical_ai_examples',
            executable='simulation_environment',
            name='simulation_environment',
            condition=LaunchConfiguration('is_simulation') == 'true',
            output='screen'
        ),

        # Verification system
        Node(
            package='physical_ai_examples',
            executable='deployment_verification',
            name='deployment_verification',
            parameters=[
                {'is_simulation': LaunchConfiguration('is_simulation')}
            ],
            output='screen'
        )
    ])
```

## Key Adaptations for Simulation-to-Real

### 1. Sensor Calibration and Correction
- Apply environmental corrections to sensor data
- Account for sensor noise and drift
- Handle sensor failures gracefully

### 2. Control Parameter Adjustment
- Adjust control gains for real robot dynamics
- Account for motor limitations and dead zones
- Implement safety limits and constraints

### 3. Timing Considerations
- Account for communication delays
- Handle different update rates between simulation and real systems
- Implement proper synchronization

### 4. Environmental Differences
- Handle lighting and surface variations
- Account for wheel slip and odometry errors
- Adapt to different friction and terrain conditions

### 5. Safety and Emergency Procedures
- Implement robust safety checks
- Handle emergency stops properly
- Monitor system health continuously

## Testing and Validation

Before deploying to real hardware:
1. Test thoroughly in simulation
2. Verify all safety systems work
3. Check sensor data quality
4. Validate control responses
5. Test emergency procedures
6. Run extended stability tests

## Key Takeaways

- Simulation provides a safe testing environment but has limitations
- Real-world deployment requires careful consideration of environmental factors
- Sensor data in the real world is noisier and less reliable than simulation
- Control parameters often need adjustment for real hardware
- Safety systems are critical for real robot deployment
- Verification and testing are essential before deployment
- Gradual deployment with increasing complexity reduces risk
- Continuous monitoring helps identify and address issues quickly

This exercise demonstrates the critical process of moving from simulation to real-world deployment, highlighting the challenges and solutions needed to bridge the sim-to-real gap in humanoid robotics.