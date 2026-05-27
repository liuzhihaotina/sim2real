#!/usr/bin/env python3
"""Send a simple custom joint trajectory to the simulated arm controller.

This script sends a multi-point JointTrajectory to:
    /arm_controller/follow_joint_trajectory

Built-in motions:
- home:   return the arm to a safe default pose
- reach:  move the arm forward and slightly up
- wave:   perform a small waving motion by oscillating joint4/joint5

Examples:
    python3 arm_custom_trajectory.py --motion home
    python3 arm_custom_trajectory.py --motion reach --duration 5.0
    python3 arm_custom_trajectory.py --motion wave --duration 6.0

You can also use ros2 run after building/installing the package:
    ros2 run armpi_ultra_moveit_config arm_custom_trajectory.py -- --motion wave
"""

import argparse
import sys
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node

from builtin_interfaces.msg import Duration
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint


ARM_ACTION = "/arm_controller/follow_joint_trajectory"
ARM_JOINTS = ["joint1", "joint2", "joint3", "joint4", "joint5"]


@dataclass(frozen=True)
class Waypoint:
    positions: Sequence[float]
    time_from_start: float


PRESET_MOTIONS: Dict[str, List[Waypoint]] = {
    "home": [
        Waypoint([0.0, 0.2, -0.9, -1.1, 0.0], 2.0),
    ],
    "reach": [
        Waypoint([0.0, 0.35, -0.8, -0.9, 0.0], 1.5),
        Waypoint([0.1, 0.55, -0.55, -0.75, 0.15], 3.0),
        Waypoint([0.15, 0.7, -0.45, -0.6, 0.2], 4.5),
    ],
    "wave": [
        Waypoint([0.0, 0.35, -0.8, -0.9, 0.0], 1.5),
        Waypoint([0.0, 0.35, -0.8, -0.5, 0.4], 2.5),
        Waypoint([0.0, 0.35, -0.8, -1.2, -0.4], 3.5),
        Waypoint([0.0, 0.35, -0.8, -0.5, 0.4], 4.5),
        Waypoint([0.0, 0.35, -0.8, -1.0, 0.0], 5.5),
    ],
}


class ArmCustomTrajectory(Node):
    def __init__(self) -> None:
        super().__init__("arm_custom_trajectory")
        self.client = ActionClient(self, FollowJointTrajectory, ARM_ACTION)

    def send(self, motion_name: str, duration_scale: float = 1.0) -> bool:
        if motion_name not in PRESET_MOTIONS:
            self.get_logger().error(
                f"Unknown motion '{motion_name}'. Available: {', '.join(PRESET_MOTIONS)}"
            )
            return False

        self.get_logger().info(f"Waiting for action server: {ARM_ACTION}")
        if not self.client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error(f"Action server not available: {ARM_ACTION}")
            return False

        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = ARM_JOINTS
        goal.trajectory.points = [self._make_point(wp, duration_scale) for wp in PRESET_MOTIONS[motion_name]]

        self.get_logger().info(
            f"Sending motion '{motion_name}' with {len(goal.trajectory.points)} waypoints, "
            f"duration_scale={duration_scale}"
        )

        future = self.client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, future)

        goal_handle = future.result()
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error(f"Goal rejected by {ARM_ACTION}")
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future)
        result = result_future.result()
        if result is None:
            self.get_logger().error(f"No result received from {ARM_ACTION}")
            return False

        self.get_logger().info(f"Motion finished with status={result.status}")
        return True

    @staticmethod
    def _make_point(waypoint: Waypoint, duration_scale: float) -> JointTrajectoryPoint:
        point = JointTrajectoryPoint()
        point.positions = [float(v) for v in waypoint.positions]
        scaled_time = max(0.1, float(waypoint.time_from_start) * duration_scale)
        secs = int(scaled_time)
        nsecs = int((scaled_time - secs) * 1e9)
        point.time_from_start = Duration(sec=secs, nanosec=nsecs)
        return point


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send a preset multi-point trajectory to the simulated arm controller."
    )
    parser.add_argument(
        "--motion",
        choices=sorted(PRESET_MOTIONS.keys()),
        default="wave",
        help="Preset motion to execute",
    )
    parser.add_argument(
        "--duration-scale",
        type=float,
        default=1.0,
        help="Scale all waypoint times by this factor (e.g. 2.0 makes it slower)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rclpy.init()
    node = ArmCustomTrajectory()
    try:
        ok = node.send(args.motion, duration_scale=args.duration_scale)
    finally:
        node.destroy_node()
        rclpy.shutdown()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
