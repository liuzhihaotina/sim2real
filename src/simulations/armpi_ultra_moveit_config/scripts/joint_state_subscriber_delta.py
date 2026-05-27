#!/usr/bin/env python3
"""Subscribe to /joint_states and print joint position changes.

Examples:
    python3 joint_state_subscriber.py
    ros2 run armpi_ultra_moveit_config joint_state_subscriber.py

This node is useful when using:
    ros2 launch armpi_ultra_moveit_config demo.launch.py

After you click Plan & Execute in RViz, the node will receive updates from
/joint_states and log the latest joint positions.
"""

from typing import Dict, List

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


DEFAULT_TOPIC = "/joint_states"
DEFAULT_JOINTS = ["joint1", "joint2", "joint3", "joint4", "joint5", "r_joint"]
POSITION_EPS = 1e-4


class JointStateSubscriber(Node):
    def __init__(self) -> None:
        super().__init__("joint_state_subscriber")

        self.declare_parameter("topic", DEFAULT_TOPIC)
        self.declare_parameter("joints", DEFAULT_JOINTS)
        self.declare_parameter("only_on_change", True)

        self.topic_name = self.get_parameter("topic").get_parameter_value().string_value
        self.target_joints = list(
            self.get_parameter("joints").get_parameter_value().string_array_value
        )
        self.only_on_change = (
            self.get_parameter("only_on_change").get_parameter_value().bool_value
        )

        self.last_positions: Dict[str, float] = {}
        self.create_subscription(JointState, self.topic_name, self.joint_state_callback, 10)

        self.get_logger().info(
            "Joint state subscriber started. "
            f"Listening on {self.topic_name}, joints={self.target_joints}, "
            f"only_on_change={self.only_on_change}"
        )

    def joint_state_callback(self, msg: JointState) -> None:
        joint_map = {
            name: position
            for name, position in zip(msg.name, msg.position)
            if not self.target_joints or name in self.target_joints
        }

        if not joint_map:
            return

        changed_joints: List[str] = []
        for name, position in joint_map.items():
            last_position = self.last_positions.get(name)
            if last_position is None or abs(position - last_position) > POSITION_EPS:
                changed_joints.append(f"{name}={position:.4f}")
                self.last_positions[name] = position

        if self.only_on_change:
            if changed_joints:
                self.get_logger().info("Joint update: " + ", ".join(changed_joints))
            return

        ordered_output = []
        for name in self.target_joints:
            if name in joint_map:
                ordered_output.append(f"{name}={joint_map[name]:.4f}")

        remaining_names = [name for name in joint_map if name not in self.target_joints]
        for name in remaining_names:
            ordered_output.append(f"{name}={joint_map[name]:.4f}")

        self.get_logger().info("Joint state: " + ", ".join(ordered_output))
        self.last_positions.update(joint_map)


def main() -> None:
    rclpy.init()
    node = JointStateSubscriber()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
