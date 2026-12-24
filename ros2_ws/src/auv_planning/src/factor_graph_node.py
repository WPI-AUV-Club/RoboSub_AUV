import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup
from std_msgs.msg import Int32
from sensor_msgs.msg import Imu
from sensor_msgs.msg import FluidPressure
from geometry_msgs.msg import Vector3

class FactorGraphNode(Node):
    def __init__(self):
        super().__init__('factor_graph_node')

        self.callback_group = ReentrantCallbackGroup()

        # self.camera_subscription = self.create_subscription(
        #     Int32,
        #     "/camera/data",
        #     self.handle_camera,
        #     10,
        #     callback_group=self.callback_group,
        # )

        # self.sonar_subscription = self.create_subscription(
        #     Int32,
        #     "/camera/data",
        #     self.handle_sonar,
        #     10,
        #     callback_group=self.callback_group,
        # )

        self.imu_subscription = self.create_subscription(
            Imu,
            "/imu/data",
            self.handle_imu,
            10,
            callback_group=self.callback_group,
        )

        self.mag_subscription = self.create_subscription(
            Vector3,
            "/mag/data",
            self.handle_mag,
            10,
            callback_group=self.callback_group,
        )

        self.imu_subscription = self.create_subscription(
            Int32,
            "/pressure/data",
            self.handle_pressure,
            10,
            callback_group=self.callback_group,
        )

        self.state_publisher = self.create_publisher(
            Int32, 
            "/localization/state", 
            10
        )

    # def handle_camera(self, msg: Int32):
    #     return

    # def handle_sonar(self, msg: Int32):
    #     return

    def handle_imu(self, msg: Imu):
        
        return

    def handle_mag(self, msg: Vector3):

        return

    def handle_pressure(self, msg: FluidPressure):

        return


def main(args=None):
    rclpy.init(args=args)
    node = FactorGraphNode()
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