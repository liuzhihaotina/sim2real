#!/usr/bin/env python3

import rclpy
from rclpy.node import Node

from tf2_ros import Buffer, TransformListener


class EndEffectorPose(Node):

    def __init__(self):
        super().__init__('ee_pose_listener')

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.timer = self.create_timer(0.5, self.timer_callback)

    def timer_callback(self):

        try:
            trans = self.tf_buffer.lookup_transform(
                'base_link',     # base frame
                'end_effector_link',         # end effector frame
                rclpy.time.Time()
            )

            t = trans.transform.translation
            r = trans.transform.rotation

            self.get_logger().info(
                f'Position: '
                f'x={t.x:.3f}, y={t.y:.3f}, z={t.z:.3f}'
            )

            self.get_logger().info(
                f'Orientation: '
                f'x={r.x:.3f}, y={r.y:.3f}, '
                f'z={r.z:.3f}, w={r.w:.3f}'
            )

        except Exception as e:
            self.get_logger().warn(str(e))


def main():

    rclpy.init()

    node = EndEffectorPose()

    rclpy.spin(node)

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()