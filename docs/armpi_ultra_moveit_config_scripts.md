# armpi_ultra_moveit_config 可执行脚本说明

本文档整理 `src/simulations/armpi_ultra_moveit_config/CMakeLists.txt` 中通过 `install(PROGRAMS ...)` 安装的可执行脚本，包含：

- 功能说明
- 推荐运行方式
- 典型命令示例

> 说明：这些脚本在修改后，建议先重新编译并 source 工作空间：
>
> ```bash
> cd /home/tina/tina/sim2real
> colcon build --symlink-install
> source /opt/ros/humble/setup.bash
> source install/setup.bash
> ```
>
> 如果 `ros2 run` 提示 `No executable found`，通常是因为还没有重新编译或没有重新 source `install/setup.bash`。

---

## 1. `scripts/send_joint_goal.py`

### 功能
向仿真机械臂的控制器直接发送一组关节目标角度。

它会把目标分别发送到：
- `/arm_controller/follow_joint_trajectory`
- `/gripper_controller/follow_joint_trajectory`（可选）

适合你想“快速给机械臂一个目标角度”时使用。

### 适用场景
- 快速测试 arm 是否能动
- 快速测试 gripper 是否能动
- 不想手动在 RViz 里拖动目标位姿

### 运行方式
推荐直接用 `python3`：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/send_joint_goal.py \
  --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3
```

如果还要控制夹爪：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/send_joint_goal.py \
  --j1 0.0 --j2 0.5 --j3 -1.0 --j4 -1.0 --j5 0.3 \
  --gripper 1.0 --duration 2.0
```

### 参数说明
- `--j1` ~ `--j5`：机械臂 5 个关节目标（单位：rad）
- `--gripper`：夹爪目标关节 `r_joint`（可选，单位：rad）
- `--duration`：运动持续时间（秒）

---

## 2. `scripts/joint_goal_topic_bridge.py`

### 功能
订阅自定义目标 Topic，把收到的 `trajectory_msgs/msg/JointTrajectory` 消息转发给仿真控制器。

默认订阅：
- `/sim_arm_joint_goal`
- `/sim_gripper_joint_goal`

它适合做“消息中转层”——你自己的程序只需要往自定义 Topic 发消息，桥接节点会帮你转成控制器 action。

### 适用场景
- 其它节点/程序通过 Topic 控制机械臂
- 你想把上层规划和底层控制分离
- 需要一个简单的消息接口来驱动仿真

### 运行方式
```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/joint_goal_topic_bridge.py
```

### 给 arm 发消息示例
```bash
ros2 topic pub --once /sim_arm_joint_goal trajectory_msgs/msg/JointTrajectory \
  "{joint_names: [joint1, joint2, joint3, joint4, joint5], points: [{positions: [0.0, 0.5, -1.0, -1.0, 0.3], time_from_start: {sec: 2}}]}"
```

### 给 gripper 发消息示例
```bash
ros2 topic pub --once /sim_gripper_joint_goal trajectory_msgs/msg/JointTrajectory \
  "{joint_names: [r_joint], points: [{positions: [1.0], time_from_start: {sec: 1}}]}"
```

---

## 3. `scripts/joint_state_subscriber_delta.py`

### 功能
订阅 `/joint_states`，在关节位姿发生变化时打印当前关节值。

它会监听：
- `joint1`
- `joint2`
- `joint3`
- `joint4`
- `joint5`
- `r_joint`

### 适用场景
- 你在 RViz 里点击 `Plan & Execute` 后，想实时看关节是否真的更新
- 想确认 MoveIt 的执行结果有没有反映到 `/joint_states`
- 想观察每次关节变化的日志

### 运行方式
推荐直接运行：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/joint_state_subscriber_delta.py
```

也可以安装后用 `ros2 run`：

```bash
ros2 run armpi_ultra_moveit_config joint_state_subscriber_delta.py
```

### 行为说明
- 默认只在数值变化时打印日志
- 如果消息里没有目标关节，就忽略
- 适合在执行轨迹后“盯变化”

---

## 4. `scripts/joint_state_subscriber_value.py`

### 功能
订阅 TF，读取末端执行器相对于 `base_link` 的位姿。

注意：这个脚本**不是**订阅 `/joint_states`，而是通过 `tf2_ros` 读取：
- `base_link` → `end_effector_link`

它会周期性打印：
- 末端位置：`x / y / z`
- 末端姿态四元数：`x / y / z / w`

### 适用场景
- 你想直接看末端执行器当前位姿
- 你更关心“末端现在在哪”，而不是具体每个关节角度
- 想检查 TF 树和末端坐标系是否正常

### 运行方式
```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/joint_state_subscriber_value.py
```

如果安装后运行：

```bash
ros2 run armpi_ultra_moveit_config joint_state_subscriber_value.py
```

### 输出内容
每 0.5 秒输出一次：
- `Position: x=..., y=..., z=...`
- `Orientation: x=..., y=..., z=..., w=...`

---

## 5. 脚本与启动方式的关系

这些脚本通常和下面的启动命令搭配使用：

```bash
ros2 launch armpi_ultra_moveit_config demo.launch.py
```

在这个启动方式下：
- MoveIt 会启动
- RViz 会启动
- `/joint_states` 会更新
- 你可以在 RViz 中手动设置目标位姿并执行

然后再开一个终端运行这些脚本中的任意一个，就能观察或驱动仿真机械臂。

---

## 6. 快速参考

| 脚本 | 功能 | 推荐命令 |
| --- | --- | --- |
| `send_joint_goal.py` | 直接发送关节目标到控制器 | `python3 .../send_joint_goal.py --j1 ... --j5 ...` |
| `joint_goal_topic_bridge.py` | 订阅自定义 Topic 并转发轨迹 | `python3 .../joint_goal_topic_bridge.py` |
| `joint_state_subscriber_delta.py` | 订阅 `/joint_states` 并打印关节变化 | `python3 .../joint_state_subscriber_delta.py` |
| `joint_state_subscriber_value.py` | 订阅 TF 并打印末端位姿 | `python3 .../joint_state_subscriber_value.py` |
| `arm_custom_trajectory.py` | 发送多点定制轨迹，让机械臂按预设动作运动 | `python3 .../arm_custom_trajectory.py --motion wave` |

---

## 7. `scripts/arm_custom_trajectory.py`

### 功能
向仿真机械臂的控制器发送一条**多段轨迹**，让机械臂在一段时间内按预设动作运动。

它会直接发送到：
- `/arm_controller/follow_joint_trajectory`

内置了 3 个简单动作：
- `home`：回到一个相对安全的默认姿态
- `reach`：向前伸出并略微抬起
- `wave`：通过摆动 `joint4` / `joint5` 做一个简单的“挥手”动作

### 适用场景
- 想让机械臂连续运动一段时间，而不是只停在单个目标点
- 想做一个最简单的轨迹演示
- 想在仿真里快速验证多段轨迹执行是否正常

### 运行方式
推荐直接用 `python3`：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py --motion wave
```

或者指定动作和时间缩放：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py \
  --motion reach --duration-scale 1.5
```

如果安装并 source 了工作空间，也可以用 `ros2 run`：

```bash
ros2 run armpi_ultra_moveit_config arm_custom_trajectory.py -- --motion home
```

### 参数说明
- `--motion`：要执行的预设动作
  - `home`
  - `reach`
  - `wave`
- `--duration-scale`：把每个 waypoint 的时间整体缩放
  - `1.0` 表示默认速度
  - `2.0` 表示动作更慢
  - `0.5` 表示动作更快

### 当前有哪几种 motion
脚本里当前内置了 3 种动作：
- `home`：回到一个相对安全的默认姿态
- `reach`：向前伸出并略微抬起
- `wave`：通过摆动 `joint4` / `joint5` 做一个简单的“挥手”动作

你可以直接通过下面命令切换动作：

```bash
python3 src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py --motion home
python3 src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py --motion reach
python3 src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py --motion wave
```

### 如果要新增一个 motion，怎么做
1. 打开 `src/simulations/armpi_ultra_moveit_config/scripts/arm_custom_trajectory.py`
2. 找到 `PRESET_MOTIONS` 字典
3. 新增一个键，比如 `salute`，并为它写入若干个 `Waypoint(...)`
4. 每个 `Waypoint` 里要给出：
   - `positions`：5 个关节的目标角度（对应 `joint1 ~ joint5`）
   - `time_from_start`：该点到轨迹开始后的时间（秒）
5. 保存后重新编译并 source 工作空间
6. 用 `--motion salute` 测试

例如，新增动作的结构大致是这样：

```python
PRESET_MOTIONS = {
    "home": [
        Waypoint([0.0, 0.2, -0.9, -1.1, 0.0], 2.0),
    ],
    "salute": [
        Waypoint([0.0, 0.3, -0.8, -0.9, 0.0], 1.5),
        Waypoint([0.2, 0.45, -0.6, -0.7, 0.1], 3.0),
    ],
}
```

### 轨迹特点
- 使用多个 waypoint 组成一条轨迹
- 机械臂会按照时间顺序依次执行
- 适合做“持续一段时间的指定动作”

---

## 8. 备注


当前 `CMakeLists.txt` 中安装的是脚本文件本身，因此这些命令通常可以直接用 `python3` 执行；如果你希望通过 `ros2 run` 调用，务必先重新编译并 `source install/setup.bash`。
