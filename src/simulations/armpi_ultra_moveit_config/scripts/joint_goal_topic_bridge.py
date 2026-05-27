#!/usr/bin/env python3
"""Subscribe to custom topics and forward joint goals to simulated controllers.

Default topics:
- /sim_arm_joint_goal      (trajectory_msgs/JointTrajectory)
- /sim_gripper_joint_goal  (trajectory_msgs/JointTrajectory)

Examples:
    python3 joint_goal_topic_bridge.py

    ros2 topic pub --once /sim_arm_joint_goal trajectory_msgs/msg/JointTrajectory \
      "{joint_names: [joint1, joint2, joint3, joint4, joint5], points: [{positions: [0.0, 0.5, -1.0, -1.0, 0.3], time_from_start: {sec: 2}}]}"

    ros2 topic pub --once /sim_gripper_joint_goal trajectory_msgs/msg/JointTrajectory \
      "{joint_names: [r_joint], points: [{positions: [1.0], time_from_start: {sec: 1}}]}"
"""

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory


ARM_TOPIC = "/sim_arm_joint_goal"
GRIPPER_TOPIC = "/sim_gripper_joint_goal"
ARM_ACTION = "/arm_controller/follow_joint_trajectory"
GRIPPER_ACTION = "/gripper_controller/follow_joint_trajectory"


class JointGoalTopicBridge(Node):
    def __init__(self) -> None:
        super().__init__("joint_goal_topic_bridge")
        self.arm_client = ActionClient(self, FollowJointTrajectory, ARM_ACTION)
        self.gripper_client = ActionClient(self, FollowJointTrajectory, GRIPPER_ACTION)

        self.create_subscription(JointTrajectory, ARM_TOPIC, self.arm_callback, 10)
        self.create_subscription(JointTrajectory, GRIPPER_TOPIC, self.gripper_callback, 10)

        self.get_logger().info(
            "Joint goal topic bridge started. "
            f"Listening on {ARM_TOPIC} and {GRIPPER_TOPIC}."
        )

    def arm_callback(self, msg: JointTrajectory) -> None:
        self._forward_goal(self.arm_client, ARM_ACTION, msg)

    def gripper_callback(self, msg: JointTrajectory) -> None:
        self._forward_goal(self.gripper_client, GRIPPER_ACTION, msg)

    def _forward_goal(self, client: ActionClient, action_name: str, msg: JointTrajectory) -> None:
        if not msg.points:
            self.get_logger().warning(f"Ignoring empty JointTrajectory on {action_name}")
            return

        if not client.wait_for_server(timeout_sec=2.0):
            self.get_logger().error(f"Action server not available: {action_name}")
            return

        goal = FollowJointTrajectory.Goal()
        goal.trajectory = msg

        self.get_logger().info(
            f"Forwarding goal to {action_name}: joints={msg.joint_names}, "
            f"points={len(msg.points)}"
        )
        future = client.send_goal_async(goal)
        future.add_done_callback(lambda f: self._goal_response_callback(f, action_name))

    def _goal_response_callback(self, future, action_name: str) -> None:
        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error(f"Goal rejected by {action_name}")
            return

        self.get_logger().info(f"Goal accepted by {action_name}")
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(lambda f: self._result_callback(f, action_name))

    def _result_callback(self, future, action_name: str) -> None:
        result = future.result()
        if result is None:
            self.get_logger().error(f"No result returned by {action_name}")
            return

        self.get_logger().info(f"Goal finished on {action_name} with status={result.status}")


def main() -> None:
    rclpy.init()
    node = JointGoalTopicBridge()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
