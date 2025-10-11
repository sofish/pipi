# pipi_control

**麦克纳姆轮 ros2_control 硬件接口**

## 功能

- 通过串口与机器人控制板通信
- 实现麦克纳姆轮逆运动学
- 提供 ros2_control 硬件接口
- 支持全向移动（前后、左右、旋转、斜向）

## 依赖

```bash
sudo apt install -y \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-controller-manager \
  ros-humble-mecanum-drive-controller \
  ros-humble-joint-state-broadcaster \
  libserial-dev
```

## 编译

```bash
cd ~/codes/new/ros2_ws
colcon build --packages-select pipi_control
source install/setup.bash
```

## 使用

### 1. 确认串口设备

```bash
# 查看串口设备
ls /dev/ttyUSB* /dev/ttyACM*

# 设置串口权限
sudo chmod 666 /dev/ttyUSB0  # 替换为实际设备号
```

### 2. 启动控制器

```bash
ros2 launch pipi_control test_mecanum.launch.py
```

可选参数：
```bash
ros2 launch pipi_control test_mecanum.launch.py \
  serial_port:=/dev/ttyUSB0 \
  baud_rate:=115200
```

### 3. 测试运动

```bash
# 前进 (vx = 0.2 m/s)
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 后退
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: -0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 左平移 (麦克纳姆轮特性)
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 右平移
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: -0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 原地顺时针旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"

# 斜向移动（右前）
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.2, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 停止
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

## 配置

### 机器人参数

需要在 `config/mecanum_controllers.yaml` 中配置实际的机器人参数：

```yaml
mecanum_base_controller:
  ros__parameters:
    wheel_radius: 0.05              # 轮子半径 (m) - 需要测量
    wheel_separation_x: 0.30        # lx: 前后轮距的一半 (m) - 需要测量
    wheel_separation_y: 0.25        # ly: 左右轮距的一半 (m) - 需要测量
```

### 控制板协议

当前代码中 `send_motor_commands()` 函数有 TODO 标记，需要根据实际控制板协议实现：

1. 查看控制板文档或示例代码
2. 确认命令格式（ASCII/二进制/JSON）
3. 确认速度单位（RPM/PWM/rad/s）
4. 在 `src/mecanum_hardware_interface.cpp` 中实现协议

## 调试

### 查看话题

```bash
# 查看所有话题
ros2 topic list

# 查看 cmd_vel
ros2 topic echo /cmd_vel

# 查看里程计
ros2 topic echo /odom

# 查看关节状态
ros2 topic echo /joint_states
```

### 查看控制器状态

```bash
# 列出控制器
ros2 control list_controllers

# 查看硬件组件
ros2 control list_hardware_components

# 查看硬件接口
ros2 control list_hardware_interfaces
```

## 故障排除

### 串口打不开

```bash
# 检查设备是否存在
ls -l /dev/ttyUSB0

# 检查权限
sudo chmod 666 /dev/ttyUSB0

# 或添加用户到 dialout 组
sudo usermod -aG dialout $USER
# 重新登录后生效
```

### 控制器启动失败

```bash
# 查看日志
ros2 launch pipi_control test_mecanum.launch.py --log-level DEBUG

# 检查依赖
ros2 pkg list | grep mecanum
ros2 pkg list | grep controller
```

### 机器人不动或运动异常

1. 检查控制板是否正确接收命令（添加调试日志）
2. 检查机器人参数是否正确（轮子半径、轮距）
3. 检查电机接线顺序（Motor 1-4 对应 FL, FR, RL, RR）
4. 检查电源供电是否充足

## 麦克纳姆轮运动学

### 逆运动学公式

```
ω_fl = (1/r)[vx - vy - (lx + ly)ωz]  # Front Left (Motor1)
ω_fr = (1/r)[vx + vy + (lx + ly)ωz]  # Front Right (Motor2)
ω_rl = (1/r)[vx + vy - (lx + ly)ωz]  # Rear Left (Motor3)
ω_rr = (1/r)[vx - vy + (lx + ly)ωz]  # Rear Right (Motor4)
```

### 运动示例

| 运动方式 | vx | vy | ωz | 轮子转速 (FL, FR, RL, RR) |
|----------|----|----|-----|--------------------------|
| 前进     | + | 0  | 0   | (+, +, +, +) |
| 后退     | - | 0  | 0   | (-, -, -, -) |
| 左平移   | 0 | +  | 0   | (-, +, +, -) |
| 右平移   | 0 | -  | 0   | (+, -, -, +) |
| 顺时针   | 0 | 0  | +   | (-, +, -, +) |
| 右前     | + | +  | 0   | (0, +, +, 0) |

## 下一步

- [ ] 确认控制板通信协议
- [ ] 实现 `send_motor_commands()` 函数
- [ ] 测量实际机器人参数
- [ ] 添加编码器反馈（如果控制板支持）
- [ ] 调试运动控制
- [ ] 集成到 `pipi_bringup`
