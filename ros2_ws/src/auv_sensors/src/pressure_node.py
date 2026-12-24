#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from sensor_msgs.msg import FluidPressure

import ms5837
import time

class PressureNode(Node):
    def __init__(self):
        super().__init__('PressureNode')

        self.pressure_publisher = self.create_publisher(
            FluidPressure, 
            "/pressure/data", 
            10
        )

        self.sensor = ms5837.MS5837_30BA()
        self.pressure_id = 'pressure'

        # We must initialize the sensor before reading it
        if not self.sensor.init():
                raise RuntimeError("Pressure sensor could not be initialized")

        # Periodic Timer
        self.command_period: float = 0.1
        self.timer = self.create_timer(self.command_period, self.timer_callback)

    def timer_callback(self):        
        pressure = FluidPressure()
        pressure.header.stamp = self.get_clock().now().to_msg()
        pressure.header.frame_id = self.pressure_id

        if not self.sensor.read():
            print("Pressure sensor failed to read")
            return

        pressure.fluid_pressure = self.sensor.pressure(ms5837.UNITS_Pa)
        pressure.variance = 0.0

        self.pressure_publisher.publish(pressure)

def main(args=None):
    rclpy.init(args=args)
    node = PressureNode()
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