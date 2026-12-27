import rclpy
from rclpy.node import Node
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup
from std_msgs.msg import Int32
from sensor_msgs.msg import Imu
from sensor_msgs.msg import FluidPressure
from geometry_msgs.msg import Vector3
from scipy.spatial.transform import Rotation as R
import numpy as np
import gtsam
from gtsam.symbol_shorthand import B, V, X

GRAVITY = 9.81          # m/s^2
ACCEL_NOISE = 1e-4      # m/s^2/sqrt(Hz)
GYRO_NOISE = 1e-4       # rad/s/sqrt(Hz)
ACCEL_WANDER = 1e-4     # m/s^3/sqrt(Hz)
GYRO_WANDER = 1e-4      # rad/s^2/sqrt(Hz)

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
        #     "/sonar/data",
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

        # Timer
        self.command_period: float = 0.5
        self.timer = self.create_timer(self.command_period, self.timer_callback)
        self.kf = 0 # key frame count, increases every 0.5 seconds

        self.graph = gtsam.NonlinearFactorGraph()

        # setup imu
        self.init_imu() 

        # Readings
        self.mag_reading = None
        self.pressure_reading = None
        self.sonar_reading = None

    def init_imu(self):
        # preintegration for imu
        self.imu_params = gtsam.PreintegrationCombinedParams.MakeSharedU(GRAVITY)
        self.imu_params.setAccelerometerCovariance(ACCEL_NOISE**2 * np.eye(3))
        self.imu_params.setGyroscopeCovariance(GYRO_NOISE**2 * np.eye(3))
        self.imu_params.setIntegrationCovariance(1e-8 * np.eye(3))
        self.imu_params.setBiasAccCovariance(ACCEL_WANDER**2 * np.eye(3))
        self.imu_params.setBiasOmegaCovariance(GYRO_WANDER**2 * np.eye(3))

        self.bias = gtsam.imuBias.ConstantBias()     # set bias to 0
        self.pim = gtsam.PreintegratedCombinedMeasurements(self.imu_params, self.bias)

        self.state = gtsam.NavState()

        # noise, random values for now
        self.priorNoise = gtsam.noiseModel.Isotropic.Sigma(6, 0.1)
        self.velNoise = gtsam.noiseModel.Isotropic.Sigma(3, 0.1)

        # add the factors
        self.graph.push_back(gtsam.PriorFactorPose3(X(0), self.state.pose(), self.priorNoise))
        self.graph.push_back(gtsam.PriorFactorVector(V(0), self.state.velocity(), self.velNoise))
        self.graph.push_back(gtsam.PriorFactorConstantBias(B(0), self.bias, self.priorNoise))

        # initial vlaues
        self.initial = gtsam.Values()
        self.initial.insert(X(0), self.state.pose())
        self.initial.insert(V(0), self.state.velocity())
        self.initial.insert(B(0), self.bias)

        self.prevImuT = None

    # Use GenericStereoFactor3D from GTSAM
    def handle_camera(self, msg: Int32):
        return

    # Use BetweenFactorPose3 from GTSAM
    def handle_sonar(self, msg: Int32):
        self.sonar_reading = msg
        return

    # preintegration stuff
    def handle_imu(self, msg: Imu):
        # readings
        acc = np.array([msg.linear_acceleration.x, msg.linear_acceleration.y, msg.linear_acceleration.z])
        omega = np.array([msg.angular_velocity.x, msg.angular_velocity.y, msg.angular_velocity.z])
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 10**-9

        # on first run
        if self.prevImuT is None:
            self.prevImuT = t
            return

        # time stuff
        dt = t - self.prevImuT
        self.prevImuT = t

        # integrate between key frames
        self.pim.integrateMeasurement(acc, omega, dt)
        return

    # Use MagPoseFactorPose3 from GTSAM
    def handle_mag(self, msg: Vector3):
        self.mag_reading = msg
        return

    # Use a custom factor
    def handle_pressure(self, msg: FluidPressure):
        self.pressure_reading = msg
        return

    # update keyframe and optimize GTSAM
    def timer_callback(self):
        imu_factor = gtsam.CombinedImuFactor(
            X(self.kf), V(self.kf), 
            X(self.kf + 1), V(self.kf + 1), 
            B(self.kf), B(self.kf + 1), self.pim)
        self.graph.push_back(imu_factor)

        self.optimize()
        return

    def optimize(self):
        # predict from imu
        guess = self.pim.predict(self.state, self.bias)
        self.initial.insert(X(self.kf + 1), guess.pose())
        self.initial.insert(V(self.kf + 1), guess.velocity())
        self.initial.insert(B(self.kf + 1), self.bias)

        # optimize :D
        optimizer = gtsam.LevenbergMarquardtOptimizer(self.graph, self.initial)
        result = optimizer.optimize()

        # reset imu pre integration
        self.pim.resetIntegration()
        self.initial = result

        # update state and bias
        pose = result.atPose3(X(self.kf + 1))
        velocity = result.atVector(V(self.kf + 1))
        self.state = gtsam.NavState(pose, velocity)
        self.bias = result.atConstantBias(B(self.kf + 1))

        # increment kf
        self.kf += 1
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