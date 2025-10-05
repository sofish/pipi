# Feature 001: 麦克纳姆轮控制

**创建日期**: 2025-10-05
**状态**: 🚧 进行中
**优先级**: P0（第一个功能）

---

## 目标

通过 ROS 2 控制板上的 4 个麦克纳姆轮电机（Motor 1-4），实现全向移动功能。

## 控制板信息

- **类型**: ROS 机器人控制板
- **电机接口**: Motor 1~4
- **轮子类型**: 麦克纳姆轮（Mecanum Wheels）
- **通信方式**: 串口（USB/UART）

### 麦克纳姆轮特性
- ✅ 前后移动
- ✅ 左右平移
- ✅ 原地旋转
- ✅ 斜向移动
- ✅ 全向自由移动

---

## 实现架构

### 方案选择: ros2_control + 串口通信

采用 ROS 2 标准架构，分为三层：

1. **硬件接口层** (`pipi_control`) - 与控制板串口通信
2. **控制器层** (`mecanum_drive_controller`) - 运动学计算
3. **应用层** - 接收 `/cmd_vel` 话题，发布里程计

### 麦克纳姆轮逆运动学公式

```
ω_fl = (1/r)[vx - vy - (lx + ly)ωz]  # Front Left (Motor1)
ω_fr = (1/r)[vx + vy + (lx + ly)ωz]  # Front Right (Motor2)
ω_rl = (1/r)[vx + vy - (lx + ly)ωz]  # Rear Left (Motor3)
ω_rr = (1/r)[vx - vy + (lx + ly)ωz]  # Rear Right (Motor4)
```

其中：
- `vx`, `vy`: 机器人在 x, y 方向的线速度
- `ωz`: 绕 z 轴的角速度
- `r`: 轮子半径
- `lx`, `ly`: 轮子到机器人中心的距离（x, y 方向投影）

---

## 实现步骤

### ✅ 已完成

1. ✅ 项目结构组织完成
2. ✅ 创建 `pipi_control` 包目录结构
3. ✅ 创建 `package.xml` 和 `CMakeLists.txt`
4. ✅ 创建插件描述文件 `pipi_control_plugin.xml`
5. ✅ 实现 `MecanumHardwareInterface` 类框架
   - ✅ 头文件: `include/pipi_control/mecanum_hardware_interface.hpp`
   - ✅ 实现文件: `src/mecanum_hardware_interface.cpp`
   - ✅ 麦克纳姆轮逆运动学函数
   - ✅ 串口通信框架（libserial）
   - ⏰ TODO: `send_motor_commands()` 等待协议确认
6. ✅ 创建控制器配置文件 `config/mecanum_controllers.yaml`
7. ✅ 创建测试启动文件 `launch/test_mecanum.launch.py`
8. ✅ 创建 README 文档

### 🚧 进行中 - 等待用户操作

- [ ] **步骤 1**: 确认控制板通信协议 ⏰
  - **需要用户接上控制板**
  - 查看串口号: `/dev/ttyUSB0` 或 `/dev/ttyACM0`
  - 确认波特率（常见: 115200, 57600, 9600）
  - 确认数据格式和命令协议
  - 查看控制板文档或测试程序

### ⏳ 待办

- [ ] **步骤 2**: 填充协议实现 ⏰
  - 在 `send_motor_commands()` 中实现实际协议
  - 测试串口通信
  - 确认电机响应

- [ ] **步骤 3**: 测量机器人参数 ⏰
  - 测量轮子半径 `r`
  - 测量轮距 `lx` 和 `ly`
  - 更新配置文件

- [ ] **步骤 4**: 编译和测试
  - 前后移动测试
  - 左右平移测试
  - 原地旋转测试
  - 斜向移动测试
  - 综合运动测试

---

## 文件清单

### 新建文件

1. `pipi_control/`
   - `include/pipi_control/mecanum_hardware_interface.hpp`
   - `src/mecanum_hardware_interface.cpp`
   - `config/mecanum_controllers.yaml`
   - `launch/test_mecanum.launch.py`
   - `package.xml`
   - `CMakeLists.txt`

2. `pipi_description/`
   - `urdf/pipi_robot.urdf.xacro`
   - `urdf/mecanum_base.xacro`

3. `pipi_bringup/`
   - `launch/mecanum_control.launch.py`
   - `config/mecanum_controllers.yaml`

### 配置文件

- `config/ros2_control/mecanum_controllers.yaml`

---

## 依赖项

```bash
sudo apt install -y \
  ros-humble-ros2-control \
  ros-humble-ros2-controllers \
  ros-humble-controller-manager \
  ros-humble-joint-state-broadcaster \
  libserial-dev
```

---

## 测试命令

### 启动控制器
```bash
ros2 launch pipi_bringup mecanum_control.launch.py
```

### 测试运动

```bash
# 前进
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 左平移
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 原地旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"

# 斜向移动（右前）
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.2, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

---

## 估计时间

- 步骤 1（协议确认）：1-2 小时 ⏰
- 步骤 2（Hardware Interface）：4-6 小时
- 步骤 3（URDF 配置）：1-2 小时
- 步骤 4（控制器配置）：1-2 小时
- 步骤 5（启动文件）：1 小时
- 步骤 6（测试调试）：2-4 小时

**总计**: 10-17 小时

---

## 备选方案

如果控制板不支持复杂协议，可以使用轻量级方案：
- 直接订阅 `/cmd_vel`
- 在 ROS 节点中计算逆运动学
- 通过串口发送简单的电机速度命令
- 实现时间：3-5 小时

---

## 注意事项

1. 🔌 需要用户接上控制板才能确认通信协议
2. ⚡ 确保电源供电充足（电机驱动需要足够电流）
3. 📏 需要测量实际的轮子参数：
   - 轮子半径 `r`
   - 轮距 `lx` 和 `ly`
4. 🔒 设置合理的速度限制避免电机过载

---

## 当前状态

**等待用户**: 请接上控制板，以便确认通信协议和参数

**下一步**: 一旦确认协议，立即开始实现 Hardware Interface
