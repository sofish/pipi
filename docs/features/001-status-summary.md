# Feature 001: 麦克纳姆轮控制 - 当前状态总结

**更新时间**: 2025-10-05 19:30
**状态**: ✅ 代码框架完成，⏰ 等待用户提供协议信息

---

## ✅ 已完成的工作

### 1. 包结构创建
```
pipi_control/
├── CMakeLists.txt               ✅ 编译配置
├── package.xml                  ✅ 包依赖
├── pipi_control_plugin.xml      ✅ 插件描述
├── include/pipi_control/
│   └── mecanum_hardware_interface.hpp  ✅ 头文件
├── src/
│   └── mecanum_hardware_interface.cpp  ✅ 实现（有TODO）
├── config/
│   └── mecanum_controllers.yaml        ✅ 控制器配置
├── launch/
│   └── test_mecanum.launch.py          ✅ 测试启动文件
└── README.md                    ✅ 使用文档
```

### 2. 核心功能实现

✅ **Hardware Interface 框架**:
- `on_init()` - 读取参数
- `on_configure()` - 初始化状态
- `on_activate()` - 打开串口
- `on_deactivate()` - 停止电机并关闭串口
- `read()` - 读取编码器反馈（当前开环）
- `write()` - 发送电机命令
- `export_state_interfaces()` - 导出状态接口
- `export_command_interfaces()` - 导出命令接口

✅ **麦克纳姆轮逆运动学**:
```cpp
void calculate_inverse_kinematics(
  double linear_x, double linear_y, double angular_z,
  double &wheel_fl, double &wheel_fr, double &wheel_rl, double &wheel_rr)
{
  double l_sum = wheel_separation_x_ + wheel_separation_y_;
  wheel_fl = (1.0 / wheel_radius_) * (linear_x - linear_y - l_sum * angular_z);
  wheel_fr = (1.0 / wheel_radius_) * (linear_x + linear_y + l_sum * angular_z);
  wheel_rl = (1.0 / wheel_radius_) * (linear_x + linear_y - l_sum * angular_z);
  wheel_rr = (1.0 / wheel_radius_) * (linear_x - linear_y + l_sum * angular_z);
}
```

✅ **串口通信框架**:
- 使用 `libserial` 库
- 支持配置波特率
- `open_serial_port()` - 打开串口
- `close_serial_port()` - 关闭串口
- `send_motor_commands()` - **TODO: 需要填充协议**

### 3. 配置文件

✅ **mecanum_controllers.yaml**:
```yaml
mecanum_base_controller:
  ros__parameters:
    wheel_radius: 0.05                    # TODO: 测量实际值
    wheel_separation_x: 0.30              # TODO: 测量实际值
    wheel_separation_y: 0.25              # TODO: 测量实际值
```

### 4. 文档

✅ 创建的文档:
- `docs/features/001-mecanum-wheel-control.md` - 功能文档
- `docs/features/protocol-analysis-guide.md` - 协议分析指南
- `ros2_ws/src/pipi_control/README.md` - 包使用文档

### 5. 测试工具

✅ `scripts/test_serial_port.py`:
- 串口连接测试
- 命令发送测试
- 交互式调试模式

---

## ⏰ 等待用户提供的信息

### 1. 控制板通信协议

需要确认：

| 项目 | 需要确认 | 示例 |
|------|---------|------|
| **串口设备** | `/dev/ttyUSB0` or `/dev/ttyACM0` | `/dev/ttyUSB0` |
| **波特率** | 9600, 57600, 115200, ... | `115200` |
| **数据格式** | ASCII or 二进制 | ASCII |
| **命令格式** | 具体协议 | `M1:100,M2:-50,M3:100,M4:-50\n` |
| **速度范围** | 最小值~最大值 | `-255~255` (PWM) |
| **速度单位** | PWM, RPM, rad/s, ... | PWM |

**如何确认**:
```bash
# 1. 接上控制板
# 2. 查看串口设备
ls -l /dev/ttyUSB* /dev/ttyACM*

# 3. 运行测试脚本
cd ~/codes/new/scripts
python3 test_serial_port.py /dev/ttyUSB0 115200

# 4. 查看控制板文档或示例代码
```

### 2. 机器人物理参数

需要测量：

| 参数 | 说明 | 测量方法 |
|------|------|---------|
| **轮子半径** `r` | 单位: 米 (m) | 用尺子测量轮子直径，除以2 |
| **前后轮距** `2*lx` | 前轮和后轮中心距离 | 测量后除以2得到 `lx` |
| **左右轮距** `2*ly` | 左轮和右轮中心距离 | 测量后除以2得到 `ly` |

**示例**:
```
轮子直径 = 10cm = 0.10m
轮子半径 r = 0.05m

前后轮距 = 60cm = 0.60m
lx = 0.30m

左右轮距 = 50cm = 0.50m
ly = 0.25m
```

### 3. 电机编号映射

需要确认哪个 Motor 对应哪个轮子：

```
    前方 ↑
  FL      FR
   ●------●
   |      |
   |      |
   ●------●
  RL      RR
```

| 控制板接口 | 对应轮子 | 备注 |
|-----------|---------|------|
| Motor 1   | ? | 需要测试确认 |
| Motor 2   | ? | 需要测试确认 |
| Motor 3   | ? | 需要测试确认 |
| Motor 4   | ? | 需要测试确认 |

---

## 🚀 完成协议确认后的步骤

### 步骤 1: 填充 send_motor_commands()

在 `src/mecanum_hardware_interface.cpp` 中：

```cpp
void MecanumHardwareInterface::send_motor_commands(
  double wheel_fl, double wheel_fr, double wheel_rl, double wheel_rr)
{
  if (!serial_port_ || !serial_port_->IsOpen()) {
    return;
  }

  // 转换为控制板格式
  // TODO: 根据实际协议实现

  // 示例:
  const double MAX_SPEED = 10.0;  // rad/s
  const int MAX_PWM = 255;

  int motor1 = (int)((wheel_fl / MAX_SPEED) * MAX_PWM);
  int motor2 = (int)((wheel_fr / MAX_SPEED) * MAX_PWM);
  int motor3 = (int)((wheel_rl / MAX_SPEED) * MAX_PWM);
  int motor4 = (int)((wheel_rr / MAX_SPEED) * MAX_PWM);

  // 构建命令
  std::string command = "M1:" + std::to_string(motor1) +
                        ",M2:" + std::to_string(motor2) +
                        ",M3:" + std::to_string(motor3) +
                        ",M4:" + std::to_string(motor4) + "\n";

  // 发送
  serial_port_->Write(command);
}
```

### 步骤 2: 更新配置

在 `config/mecanum_controllers.yaml` 中更新：

```yaml
mecanum_base_controller:
  ros__parameters:
    wheel_radius: 0.05              # 替换为实际测量值
    wheel_separation_x: 0.30        # 替换为实际测量值
    wheel_separation_y: 0.25        # 替换为实际测量值
```

### 步骤 3: 编译

```bash
cd ~/codes/new/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select pipi_control
source install/setup.bash
```

### 步骤 4: 测试

```bash
# 启动控制器
ros2 launch pipi_control test_mecanum.launch.py

# 在另一个终端测试运动
# 前进
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.2, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 左平移
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.2, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"

# 旋转
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.5}}"

# 停止
ros2 topic pub /cmd_vel geometry_msgs/msg/Twist \
  "{linear: {x: 0.0, y: 0.0, z: 0.0}, angular: {x: 0.0, y: 0.0, z: 0.0}}"
```

---

## 📋 当前任务清单

- [ ] **用户操作**: 接上控制板
- [ ] **用户操作**: 运行 `test_serial_port.py` 确认协议
- [ ] **用户操作**: 测量轮子半径和轮距
- [ ] **用户操作**: 测试确认 Motor 编号映射
- [ ] **开发**: 实现 `send_motor_commands()` 函数
- [ ] **开发**: 更新配置文件参数
- [ ] **开发**: 编译和测试
- [ ] **开发**: 调试运动控制

---

## 📞 需要帮助？

当你完成协议确认后，请提供以下信息：

```
1. 串口设备: /dev/ttyUSB0
2. 波特率: 115200
3. 命令格式: M1:100,M2:-50,M3:100,M4:-50\n
4. 速度范围: -255~255
5. 速度单位: PWM
6. 轮子半径: 0.05m
7. lx (前后轮距的一半): 0.30m
8. ly (左右轮距的一半): 0.25m
9. Motor 映射: Motor1=FL, Motor2=FR, Motor3=RL, Motor4=RR
```

我会立即帮你完成代码实现并测试！

---

**状态**: ✅ 框架完成，⏰ 等待协议确认
