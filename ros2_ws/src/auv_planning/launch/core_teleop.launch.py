from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
from launch.actions import ExecuteProcess


def generate_launch_description():   

    uart_arg = DeclareLaunchArgument(
        'uart',
        default_value="false",
        description="true/false value determining whether to launch uart node"
    )

    teleop_control = Node(
        package = "auv_planning", 
        executable = "teleop_controls.py"
    )
    
    motor_cmds = Node(
        package = "auv_motors", 
        executable = "motor_commands.py"
    )
    
    uart_manager = Node(
        package = "auv_motors", 
        executable = "uart_manager.py",
        condition=IfCondition(LaunchConfiguration('uart')),
    )

    # Launch Foxglove to monitor data
    # foxglove_studio = ExecuteProcess(cmd=["foxglove-studio"])
    foxglove_bridge = ExecuteProcess(cmd=["ros2", "launch", "foxglove_bridge", "foxglove_bridge_launch.xml", "port:=8765"])

    return LaunchDescription([
        teleop_control,
        motor_cmds,
        uart_manager,
        # foxglove_studio,
        foxglove_bridge
    ])

