# ArmPi Ultra 纯仿真启动说明

本文档只整理 **不联动真机** 的启动方式，即：
- 只跑 MoveIt + RViz
- 或跑 Ignition Gazebo + ros2_control + MoveIt
- 不涉及真机舵机桥接、不涉及夹爪硬件状态

基于当前仓库代码整理，主要参考：
- `src/simulations/armpi_ultra_moveit_config/launch/demo.launch.py`
- `src/simulations/robot_gazebo/launch/worlds.launch.py`
- `src/simulations/robot_gazebo/launch/spawn_model.launch.py`
- `src/simulations/armpi_ultra_moveit_config/config/ros2_controllers.yaml`

---

## 1. 先确认环境
在仓库根目录：

```bash
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
```

如果你刚改过代码但还没编译，可以先：

```bash
colcon build --symlink-install
source install/setup.bash
```

---

## 2. 两种“纯仿真”模式

当前仓库里推荐分成两种使用方式：

### 模式 A：只开 MoveIt / RViz，不开 Gazebo
用途：
- 看模型
- 做规划
- 测试 MoveIt 配置
- 不关心物理仿真

这一模式使用 `mock_components` / fake ros2_control。

### 模式 B：开 Ignition Gazebo + MoveIt
用途：
- 看机器人在 Gazebo 里运动
- 跑 ros2_control 控制器
- 观察 arm 与 gripper 的仿真联动

---

## 3. 模式 A：只开 MoveIt + RViz

启动命令：

```bash
ros2 launch armpi_ultra_moveit_config demo.launch.py
```

这条命令来自：
- `src/simulations/armpi_ultra_moveit_config/launch/demo.launch.py`

它会启动：
- `move_group`
- `rviz2`
- `robot_state_publisher`
- `ros2_control_node`
- `joint_state_broadcaster`
- `arm_controller`
- `gripper_controller`

### 特点
- 默认 `use_gazebo=false`
- 默认 `use_sim_time=false`
- 使用 `ros2_controllers.yaml` 中的控制器
- 适合先验证 MoveIt 是否能正常规划 arm 和 gripper

### 相关控制器
在 `src/simulations/armpi_ultra_moveit_config/config/ros2_controllers.yaml` 里：
- `arm_controller` 控制：`joint1 ~ joint5`
- `gripper_controller` 控制：`r_joint`

---

## 4. 模式 B：开 Gazebo 世界

启动 Gazebo 仿真世界：

```bash
ros2 launch robot_gazebo worlds.launch.py
```

这条命令来自：
- `src/simulations/robot_gazebo/launch/worlds.launch.py`

它内部会继续拉起：
- Ignition Gazebo
- `spawn_model.launch.py`
- `ros_ign_bridge.launch.py`

### 默认行为
根据 `worlds.launch.py`：
- `use_sim_time=true`
- `world_name=empty`
- `moveit_unite=false`

所以最基础的启动就是：

```bash
ros2 launch robot_gazebo worlds.launch.py use_sim_time:=true world_name:=empty
```

> 注：`world_name` 对应 `src/simulations/robot_gazebo/worlds/` 下的世界文件名，不带 `.sdf` 后缀。

### `spawn_model.launch.py` 做了什么
它会：
1. 发布机器人描述
2. 在 Ignition 中生成机器人
3. 依次启动控制器：
   - `joint_state_broadcaster`
   - `arm_controller`
   - `gripper_controller`

所以如果只想看 Gazebo 中机器人本体和控制器，这条命令已经够用。

---

## 5. Gazebo + MoveIt 联合使用

如果你希望：
- Gazebo 里有机器人
- 同时用 MoveIt/RViz 做规划并驱动仿真机器人

建议开两个终端。

### 终端 1：启动 Gazebo
```bash
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch robot_gazebo worlds.launch.py use_sim_time:=true world_name:=empty
```

### 终端 2：启动 MoveIt，并告诉它使用 Gazebo 时钟
```bash
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch armpi_ultra_moveit_config demo.launch.py use_gazebo:=true use_sim_time:=true
```

### 为什么这里 `use_gazebo:=true`
在 `demo.launch.py` 里：
- 当 `use_gazebo=false` 时，会自己启动 `ros2_control_node` 和几个控制器
- 当 `use_gazebo=true` 时，这些控制器不由 MoveIt 这边再起

这样可以避免和 Gazebo 侧已经启动的控制器重复。

### 推荐联合启动方式
```bash
# 终端1
ros2 launch robot_gazebo worlds.launch.py use_sim_time:=true world_name:=empty

# 终端2
ros2 launch armpi_ultra_moveit_config demo.launch.py use_gazebo:=true use_sim_time:=true
```

---

## 6. 如何检查启动是否正常

### 6.1 看控制器
```bash
ros2 control list_controllers
```

期望至少看到：
- `joint_state_broadcaster`
- `arm_controller`
- `gripper_controller`

### 6.2 看 joint states
```bash
ros2 topic echo /joint_states
```

如果是 MoveIt fake 模式，或者 Gazebo 模式正常，应该能看到：
- `joint1`
- `joint2`
- `joint3`
- `joint4`
- `joint5`
- `r_joint`

### 6.3 看 MoveIt action / controller 是否存在
```bash
ros2 action list | grep follow_joint_trajectory
```

期望看到类似：
- `/arm_controller/follow_joint_trajectory`
- `/gripper_controller/follow_joint_trajectory`

---

## 7. 夹爪在仿真里的控制说明

当前仿真配置中：
- arm 使用 `joint1 ~ joint5`
- gripper 使用 `r_joint`

另外从 URDF/xacro 可见：
- `r_joint` 是夹爪主动关节
- 其它夹爪关节多为 mimic 关节

所以在仿真里如果夹爪不动，优先检查：
1. `gripper_controller` 是否成功启动
2. `/joint_states` 中是否包含 `r_joint`
3. MoveIt 是否把夹爪规划发送给 `gripper_controller`

---

## 8. 关于 `moveit_setup_assistant` 报错
你之前遇到：

```bash
ros2 launch moveit_setup_assistant setup_assistant.launch.py
```

报：

```bash
Package 'moveit_setup_assistant' not found
```

这和“纯仿真启动”不是一回事。

### 纯仿真不需要 Setup Assistant
如果你只是想跑当前仓库里的仿真：
- **不需要** `moveit_setup_assistant`
- 直接用上面的 `demo.launch.py` 和 `worlds.launch.py` 即可

### 如果以后你确实要打开 Setup Assistant
需要额外安装 MoveIt Setup Assistant 对应包。比如在 ROS 2 Humble 常见环境下通常需要安装 MoveIt 相关二进制包。

但就你当前目标“只做仿真”而言，可以先忽略这个问题。

---

## 9. 通过脚本或 Topic 控制仿真机械臂

如果你想查看 `src/simulations/armpi_ultra_moveit_config/CMakeLists.txt` 中所有可执行脚本的功能说明、运行方式和示例命令，可以直接参考：

- [`docs/armpi_ultra_moveit_config_scripts.md`](armpi_ultra_moveit_config_scripts.md)


在你已经启动好：

```bash
ros2 launch armpi_ultra_moveit_config demo.launch.py
```

之后，可以不用手动在 RViz 里拖动目标，也可以直接通过脚本或 Topic 发目标，让 RViz 实时显示变化。

### 9.1 直接发送单次关节目标
仓库里新增了脚本：

- `src/simulations/armpi_ultra_moveit_config/scripts/send_joint_goal.py`

使用前建议先重新编译并 source：

```bash
cd /home/tina/tina/sim2real
colcon build --symlink-install
source /opt/ros/humble/setup.bash
source install/setup.bash
```

然后执行：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/send_joint_goal.py \
  --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3
```

如果还想顺便控制夹爪：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/send_joint_goal.py \
  --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3 \
  --gripper 1.0 --duration 2.0
```

这个脚本内部会给下面两个 action 发目标：
- `/arm_controller/follow_joint_trajectory`
- `/gripper_controller/follow_joint_trajectory`

所以执行后，`/joint_states` 会更新，RViz 中的机械臂姿态也会实时变化。

### 9.2 订阅自定义 Topic，收到消息后自动驱动机械臂
仓库里还新增了一个桥接节点：

- `src/simulations/armpi_ultra_moveit_config/scripts/joint_goal_topic_bridge.py`

先启动它：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/joint_goal_topic_bridge.py
```

它会订阅两个自定义话题：
- `/sim_arm_joint_goal`
- `/sim_gripper_joint_goal`

消息类型都是：
- `trajectory_msgs/msg/JointTrajectory`

#### 给 arm 发消息
```bash
ros2 topic pub --once /sim_arm_joint_goal trajectory_msgs/msg/JointTrajectory \
  "{joint_names: [joint1, joint2, joint3, joint4, joint5], points: [{positions: [0.0, 0.5, -1.0, -1.0, 0.3], time_from_start: {sec: 2}}]}"
```

#### 给 gripper 发消息
```bash
ros2 topic pub --once /sim_gripper_joint_goal trajectory_msgs/msg/JointTrajectory \
  "{joint_names: [r_joint], points: [{positions: [1.0], time_from_start: {sec: 1}}]}"
```

桥接节点收到消息后，会自动转发到：
- `/arm_controller/follow_joint_trajectory`
- `/gripper_controller/follow_joint_trajectory`

这样就实现了：
> 你向自定义 Topic 发消息 → 仿真机械臂自动运动 → RViz 实时显示变化

### 9.3 什么时候用哪种方式
- **只想快速发一个目标**：用 `send_joint_goal.py`
- **想让别的节点/程序发消息控制机械臂**：用 `joint_goal_topic_bridge.py`

---

## 10. 推荐命令速查

### 只开 MoveIt/RViz
```bash
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch armpi_ultra_moveit_config demo.launch.py
```

### 只开 Gazebo 仿真
```bash
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch robot_gazebo worlds.launch.py use_sim_time:=true world_name:=empty
```

### Gazebo + MoveIt 联动
```bash
# 终端1
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch robot_gazebo worlds.launch.py use_sim_time:=true world_name:=empty

# 终端2
cd /home/tina/tina/sim2real
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch armpi_ultra_moveit_config demo.launch.py use_gazebo:=true use_sim_time:=true
```

### 检查控制器
```bash
ros2 control list_controllers
```

### 检查关节状态
```bash
ros2 topic echo /joint_states
```

### 检查轨迹 action
```bash
ros2 action list | grep follow_joint_trajectory
```

---

## 11. 建议的使用顺序
如果你现在只想稳定验证仿真，建议按下面顺序来：

1. 先跑 **模式 A：MoveIt + RViz**
   - 确认规划本身正常
2. 再跑 **模式 B：Gazebo + MoveIt**
   - 确认控制器联动正常
3. 最后再考虑真机
   - 这样能把“仿真问题”和“硬件问题”分开

---

## 12. 当前仓库里发现的一个小问题
在 `spawn_model.launch.py` 中有一行：

```python
controller_config_file = os.path.join(robot_gazebo_path, 'config', 'robot_cofig.yaml')
```

这里文件名看起来像是把 `config` 写成了 `cofig`。不过这行变量当前没有真正用到，所以**不影响你现在按本文档启动纯仿真**。

---

如果后续你愿意，我还可以继续帮你补一版：
- **“仿真常见故障排查文档”**
- 包括控制器没起来、`/joint_states` 没数据、RViz 能规划但 Gazebo 不动等常见问题。