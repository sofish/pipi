# 下一步操作指南

**当前状态**:
- ✅ **v2.0.0 架构完成** - 100% 扁平化 + 自包含结构
- ✅ **麦克纳姆轮控制框架已完成** - 等待协议确认

**项目版本**: v2.0.0 (2025-10-11)

---

## 🎉 v2.0.0 新架构说明

**重要变更**: 项目已重构为完全扁平化结构

**新位置**:
- ROS 2 包: `~/codes/pipi/pipi_*/` (不再是 `ros2_ws/src/`)
- 配置文件: `~/codes/pipi/pipi_*/config/` (每个包独立)
- 构建命令: 在项目根目录 `cd ~/codes/pipi && colcon build`

详见 [CHANGELOG.md](CHANGELOG.md) 和 [PROJECT_STATUS.md](PROJECT_STATUS.md)

---

## 📋 立即执行（需要用户）

### 1. 接上控制板并确认串口

```bash
# 1.1 将控制板通过 USB 连接到 Jetson
# 插入 USB 线

# 1.2 查看串口设备
ls -l /dev/ttyUSB* /dev/ttyACM*

# 应该看到类似：
# crw-rw---- 1 root dialout 188, 0 Oct  5 19:00 /dev/ttyUSB0

# 1.3 设置串口权限
sudo chmod 666 /dev/ttyUSB0  # 替换为实际设备号
```

### 2. 安装 Python 串口库

```bash
pip3 install -i https://pypi.tuna.tsinghua.edu.cn/simple pyserial
```

### 3. 测试串口通信

```bash
cd ~/codes/pipi/scripts
python3 test_serial_port.py /dev/ttyUSB0 115200

# 如果 115200 不行，尝试其他波特率：
# python3 test_serial_port.py /dev/ttyUSB0 57600
# python3 test_serial_port.py /dev/ttyUSB0 9600
```

**观察**:
- [ ] 串口能否成功打开？
- [ ] 发送命令后有响应吗？
- [ ] 电机有动作吗？

### 4. 查找控制板文档

**寻找以下信息**:
- 通信协议说明
- 命令格式示例
- 示例代码（Arduino/Python）
- 电机控制说明

**可能的位置**:
- 控制板包装盒
- 卖家提供的资料链接
- 官方网站
- GitHub 仓库

### 5. 测量机器人参数

```bash
# 使用卷尺或游标卡尺测量

# 5.1 轮子半径
# 测量轮子直径，除以 2
# 示例：直径 10cm → r = 0.05m

# 5.2 前后轮距
# 测量前轮中心到后轮中心的距离，除以 2
# 示例：前后距离 60cm → lx = 0.30m

# 5.3 左右轮距
# 测量左轮中心到右轮中心的距离，除以 2
# 示例：左右距离 50cm → ly = 0.25m
```

---

## 📝 协议信息表单

**请填写以下信息后告诉我**:

```yaml
# ========================================
# 控制板通信协议信息
# ========================================

串口设备: /dev/ttyUSB0           # 或 /dev/ttyACM0
波特率: 115200                    # 或 9600, 57600 等

数据格式: ASCII                   # 或 Binary

命令格式: |
  # 请填写实际格式，示例：
  M1:100,M2:-50,M3:100,M4:-50\n
  # 或
  100 -50 100 -50\n
  # 或其他格式

速度值范围:
  最小值: -255                    # 或其他
  最大值: 255                     # 或其他
  单位: PWM                       # 或 RPM, rad/s 等

电机编号映射:
  Motor1: FL                      # Front Left, Front Right, Rear Left, Rear Right
  Motor2: FR
  Motor3: RL
  Motor4: RR

# ========================================
# 机器人物理参数
# ========================================

轮子半径_r: 0.05                  # 单位：米 (m)
前后轮距的一半_lx: 0.30           # 单位：米 (m)
左右轮距的一半_ly: 0.25           # 单位：米 (m)

# ========================================
# 测试结果
# ========================================

串口打开成功: true                # true/false
发送命令有响应: true              # true/false
电机有动作: true                  # true/false

备注: |
  # 任何额外的观察或问题
```

---

## 🔧 我完成协议后的工作

当你提供上述信息后，我将：

### 1. 实现 send_motor_commands()

```cpp
// 在 mecanum_hardware_interface.cpp 中填充：
void MecanumHardwareInterface::send_motor_commands(
  double wheel_fl, double wheel_fr, double wheel_rl, double wheel_rr)
{
  // 根据你提供的协议实现
  // ...
}
```

### 2. 更新配置文件

```yaml
# config/mecanum_controllers.yaml
mecanum_base_controller:
  ros__parameters:
    wheel_radius: [你测量的值]
    wheel_separation_x: [你测量的值]
    wheel_separation_y: [你测量的值]
```

### 3. 创建完整的 URDF

```xml
<!-- pipi_description/urdf/pipi_robot.urdf.xacro -->
<!-- 添加完整的机器人描述 -->
```

### 4. 提供编译和测试命令

```bash
# 编译
cd ~/codes/new/ros2_ws
colcon build --packages-select pipi_control

# 测试
ros2 launch pipi_control test_mecanum.launch.py
```

---

## 🎯 测试计划

### 阶段 1: 基础测试

```bash
# 1. 停止（确保初始状态安全）
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 2. 低速前进
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.1, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 3. 停止
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

### 阶段 2: 方向测试

```bash
# 前进
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 后退
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: -0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 左平移（麦克纳姆轮特性）
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 右平移
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: -0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

### 阶段 3: 旋转测试

```bash
# 逆时针旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"

# 顺时针旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: -0.5}}"
```

### 阶段 4: 组合运动测试

```bash
# 右前斜向
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 左后斜向
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: -0.2, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 前进 + 旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.3}}"
```

---

## 🚨 安全注意事项

### 测试前检查

- [ ] 确保机器人放在安全的开阔区域
- [ ] 确认周围没有障碍物和人
- [ ] 准备好紧急停止的方法（拔电源或按 Ctrl+C）
- [ ] 从低速开始测试
- [ ] 确保电池电量充足

### 调试提示

```bash
# 1. 查看日志（如果电机不动）
ros2 launch pipi_control test_mecanum.launch.py --log-level DEBUG

# 2. 查看话题（确认命令发送）
ros2 topic echo /cmd_vel

# 3. 查看控制器状态
ros2 control list_controllers

# 4. 查看关节状态
ros2 topic echo /joint_states
```

---

## 📞 遇到问题？

### 常见问题排查

**问题 1: 串口打不开**
```bash
# 解决方案
sudo chmod 666 /dev/ttyUSB0
# 或
sudo usermod -aG dialout $USER
# （需要重新登录）
```

**问题 2: 电机不动**
- 检查电源供电
- 检查命令格式是否正确
- 查看串口是否有数据发送
- 用示例代码测试控制板

**问题 3: 运动方向错误**
- 检查电机接线
- 检查 Motor 编号映射
- 在代码中取反对应电机

**问题 4: 编译失败**
```bash
# 安装依赖
sudo apt install -y \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-controller-manager \
  libserial-dev
```

---

## ✅ 当前任务清单

- [ ] 接上控制板
- [ ] 查看串口设备
- [ ] 安装 pyserial
- [ ] 运行串口测试脚本
- [ ] 查找控制板文档
- [ ] 确认通信协议
- [ ] 测量机器人参数
- [ ] 提供协议信息给开发者
- [ ] 等待代码实现
- [ ] 编译和测试
- [ ] 调试运动控制

---

**准备好后，请提供协议信息表单，我会立即完成代码实现！**
