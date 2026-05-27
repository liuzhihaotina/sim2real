cmake_minimum_required(VERSION 3.22)
project(armpi_ultra_moveit_config)

find_package(ament_cmake REQUIRED)

ament_package()

install(DIRECTORY launch DESTINATION share/${PROJECT_NAME}
  PATTERN "setup_assistant.launch" EXCLUDE)
install(DIRECTORY config DESTINATION share/${PROJECT_NAME})
install(FILES .setup_assistant DESTINATION share/${PROJECT_NAME})
install(DIRECTORY rviz DESTINATION share/${PROJECT_NAME})
install(PROGRAMS
  scripts/send_joint_goal.py
  scripts/joint_goal_topic_bridge.py
  scripts/joint_state_subscriber_value.py
  scripts/joint_state_subscriber_delta.py
  scripts/arm_custom_trajectory.py
  DESTINATION lib/${PROJECT_NAME}
)
