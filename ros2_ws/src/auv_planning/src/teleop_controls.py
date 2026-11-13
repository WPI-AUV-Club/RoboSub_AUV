#!/usr/bin/env python3

import rclpy
from rclpy import time
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup
from geometry_msgs.msg import TwistStamped
from sensor_msgs.msg import Joy

"""
Takes in path plan and do controls
"""

class ControlsNode(Node):
    def __init__(self):
        super().__init__('controls_node')

        self.callback_group = ReentrantCallbackGroup()

        self.joystick_subscription = self.create_subscription(
            Joy,
            "/joy",
            self.handle_joy,
            10,
            callback_group=self.callback_group,
        )

        self.twist_publisher = self.create_publisher(
            TwistStamped, 
            "/twist", 
            10
        )

        self.robot_frame = 'robot' # TODO: STANDARDIZE FRAMES


    def handle_joy(self, msg: Joy):
        commanded_twist = TwistStamped()
        commanded_twist.header.stamp = self.get_clock().now().to_msg()
        commanded_twist.header.frame_id = self.robot_frame 

        # Axes (-1 to 1)
        # axes = msg.axes
        l_stick_left = msg.axes[0]
        l_stick_up = msg.axes[1]
        r_stick_left = msg.axes[2]
        r_stick_up = msg.axes[3]

        # Buttons (0 or 1)
        buttons = [float(x) for x in msg.buttons]
        l_bumper = buttons[4]
        r_bumper = buttons[5]
        l_trigger = buttons[6]
        r_trigger = buttons[7]

        # Map controller to robot axes
        commanded_twist.twist.linear.x = l_stick_up # forward
        commanded_twist.twist.linear.y = r_stick_left # left
        commanded_twist.twist.linear.z = r_trigger - l_trigger # up
        commanded_twist.twist.angular.x = r_bumper - l_bumper # roll right
        commanded_twist.twist.angular.y = r_stick_up # pitch down
        commanded_twist.twist.angular.z = l_stick_left # yaw left

        self.publish_twist(commanded_twist)


    def publish_twist(self, msg: TwistStamped):
        self.twist_publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = ControlsNode()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == "__main__":
    main()