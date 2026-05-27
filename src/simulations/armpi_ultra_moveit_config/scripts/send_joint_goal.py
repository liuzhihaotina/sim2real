#!/usr/bin/env python3
"""Send a single joint goal to the simulated arm/gripper controllers.

Examples:
    python3 send_joint_goal.py --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3
    python3 send_joint_goal.py --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3 --gripper 1.0
"""

import argparse
import sys
from typing import List

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint


ARM_JOINTS = ["joint1", "joint2", "joint3", "joint4", "joint5"]
GRIPPER_JOINTS = ["r_joint"]


class JointGoalSender(Node):
    def __init__(self) -> None:
        super().__init__("send_joint_goal")
        self.arm_client = ActionClient(
            self,
            FollowJointTrajectory,
            "/arm_controller/follow_joint_trajectory",
        )
        self.gripper_client = ActionClient(
            self,
            FollowJointTrajectory,
            "/gripper_controller/follow_joint_trajectory",
        )

    def send_goal(self, joint_names: List[str], positions: List[float], duration: float, is_gripper: bool = False) -> bool:
        client = self.gripper_client if is_gripper else self.arm_client
        action_name = client.action_name

        self.get_logger().info(f"Waiting for action server: {action_name}")
        if not client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error(f"Action server not available: {action_name}")
            return False

        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = joint_names

        point = JointTrajectoryPoint()
        point.positions = [float(v) for v in positions]
        secs = int(duration)
        nsecs = int((duration - secs) * 1e9)
        point.time_from_start = Duration(sec=secs, nanosec=nsecs)
        goal.trajectory.points = [point]

        self.get_logger().info(
            f"Sending {'gripper' if is_gripper else 'arm'} goal: "
            f"joints={joint_names}, positions={positions}, duration={duration}s"
        )
        future = client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future)

        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error(f"Goal rejected by {action_name}")
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result()
        if result is None:
            self.get_logger().error(f"No result received from {action_name}")
            return False

        self.get_logger().info(f"Goal finished with status={result.status}")
        return True


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send a joint goal to the simulated robot arm.")
    parser.add_argument("--j1", type=float, required=True, help="Target position for joint1 (rad)")
    parser.add_argument("--j2", type=float, required=True, help="Target position for joint2 (rad)")
    parser.add_argument("--j3", type=float, required=True, help="Target position for joint3 (rad)")
    parser.add_argument("--j4", type=float, required=True, help="Target position for joint4 (rad)")
    parser.add_argument("--j5", type=float, required=True, help="Target position for joint5 (rad)")
    parser.add_argument("--gripper", type=float, default=None, help="Optional target position for r_joint (rad)")
    parser.add_argument("--duration", type=float, default=2.0, help="Motion duration in seconds")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rclpy.init()
    node = JointGoalSender()

    ok = node.send_goal(
        ARM_JOINTS,
        [args.j1, args.j2, args.j3, args.j4, args.j5],
        duration=args.duration,
        is_gripper=False,
    )

    if ok and args.gripper is not None:
        ok = node.send_goal(
            GRIPPER_JOINTS,
            [args.gripper],
            duration=min(args.duration, 1.5),
            is_gripper=True,
        )

    node.destroy_node()
    rclpy.shutdown()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
