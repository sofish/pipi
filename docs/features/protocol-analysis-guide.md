# 控制板协议分析指南

**目的**: 确认控制板通信协议，以便实现 `send_motor_commands()` 函数

---

## 1. 准备工作

### 1.1 安装依赖

```bash
# Python serial 库
pip3 install -i https://pypi.tuna.tsinghua.edu.cn/simple pyserial
```

### 1.2 检查串口设备

```bash
# 查看所有串口设备
ls -l /dev/ttyUSB* /dev/ttyACM*

# 设置权限
sudo chmod 666 /dev/ttyUSB0  # 替换为实际设备号

# 或添加用户到 dialout 组（永久）
sudo usermod -aG dialout $USER
# 需要重新登录
```

---

## 2. 查找控制板文档

### 2.1 检查随板资料

查找以下文件：
- 📄 用户手册 / User Manual
- 📄 通信协议文档 / Communication Protocol
- 💻 示例代码 / Example Code
- 📋 数据手册 / Datasheet

### 2.2 常见文档位置

- 官方网站
- GitHub仓库
- 随板光盘
- 卖家提供的网盘链接

---

## 3. 使用测试工具

### 3.1 运行串口测试脚本

```bash
cd ~/codes/new/scripts
python3 test_serial_port.py /dev/ttyUSB0 115200
```

### 3.2 尝试不同波特率

常见波特率：
- 9600
- 19200
- 38400
- 57600
- **115200** （最常见）
- 230400
- 460800

### 3.3 观察响应

记录：
1. 发送的命令
2. 控制板的响应（如果有）
3. 电机是否有动作

---

## 4. 协议格式分析

### 4.1 ASCII 文本协议（最常见）

**特点**:
- 人类可读
- 使用逗号、空格或冒号分隔
- 通常以换行符结尾 (`\n` 或 `\r\n`)

**常见格式**:

**格式 A**: `M1:速度1,M2:速度2,M3:速度3,M4:速度4\n`
```
示例: M1:100,M2:-50,M3:100,M4:-50\n
解释: Motor1=100, Motor2=-50, Motor3=100, Motor4=-50
```

**格式 B**: `速度1 速度2 速度3 速度4\n`
```
示例: 100 -50 100 -50\n
解释: 用空格分隔的4个电机速度值
```

**格式 C**: `#M1速度1#M2速度2#M3速度3#M4速度4\n`
```
示例: #M1100#M2-50#M3100#M4-50\n
解释: 使用#作为分隔符
```

**格式 D**: JSON
```json
{"motors": [100, -50, 100, -50]}
```

### 4.2 二进制协议

**特点**:
- 高效，数据量小
- 需要查看协议文档或反编译示例代码

**常见格式**:
```
[帧头] [命令字] [数据1] [数据2] [数据3] [数据4] [校验和]
```

示例:
```
0xFF 0x01 0x64 0xCE 0x64 0xCE 0xXX
  ^    ^    ^    ^    ^    ^    ^
  |    |    |    |    |    |    └── 校验和
  |    |    |    |    |    └──────── Motor4 (低字节)
  |    |    |    |    └───────────── Motor4 (高字节)
  |    |    |    └────────────────── Motor2 (低字节)
  |    |    └─────────────────────── Motor1 (高字节)
  |    └──────────────────────────── 命令字 (0x01 = 设置速度)
  └───────────────────────────────── 帧头 (0xFF)
```

---

## 5. 速度值范围

### 5.1 常见速度表示

| 类型 | 范围 | 说明 |
|------|------|------|
| PWM | 0~255 | 8位PWM占空比 |
| PWM | -255~255 | 带符号的PWM（负数=反转） |
| RPM | 0~100 | 转速（转/分钟） |
| RPM | -100~100 | 带符号的转速 |
| rad/s | -10~10 | 角速度（弧度/秒） |
| 百分比 | -100~100 | 速度百分比 |

### 5.2 测试速度值

发送测试命令观察电机响应：

```python
# 假设格式为 M1:速度,M2:速度,M3:速度,M4:速度\n
commands = [
    "M1:0,M2:0,M3:0,M4:0\n",      # 停止
    "M1:50,M2:50,M3:50,M4:50\n",   # 低速前进
    "M1:100,M2:100,M3:100,M4:100\n", # 中速前进
    "M1:255,M2:255,M3:255,M4:255\n", # 高速前进（如果支持）
    "M1:-50,M2:-50,M3:-50,M4:-50\n", # 后退
    "M1:0,M2:0,M3:0,M4:0\n",      # 停止
]
```

---

## 6. 电机编号映射

### 6.1 确认电机顺序

根据你的图片，控制板有 Motor 1~4 接口。需要确认：

| 控制板接口 | 对应轮子位置 | 代码中索引 |
|-----------|-------------|-----------|
| Motor 1   | ? | hw_commands_[0] |
| Motor 2   | ? | hw_commands_[1] |
| Motor 3   | ? | hw_commands_[2] |
| Motor 4   | ? | hw_commands_[3] |

**麦克纳姆轮标准布局**:
```
    前方 ↑
  FL      FR
   ●------●
   |  机器人 |
   |      |
   ●------●
  RL      RR
```

**测试方法**:
1. 发送命令只让 Motor1 转动
2. 观察哪个轮子在转
3. 记录映射关系

### 6.2 确认正反转

- 发送正值 (如 `M1:100`)，观察轮子转向
- 发送负值 (如 `M1:-100`)，观察轮子转向
- 确认哪个方向是"前进"

---

## 7. 实现 send_motor_commands()

### 7.1 模板代码

根据分析结果，在 `mecanum_hardware_interface.cpp` 中实现：

```cpp
void MecanumHardwareInterface::send_motor_commands(
  double wheel_fl, double wheel_fr, double wheel_rl, double wheel_rr)
{
  if (!serial_port_ || !serial_port_->IsOpen()) {
    return;
  }

  // ==========================================
  // 步骤 1: 将 rad/s 转换为控制板需要的单位
  // ==========================================

  // 示例: 假设控制板使用 -255~255 的PWM值
  // 假设最大速度 10 rad/s 对应 255
  const double MAX_WHEEL_SPEED = 10.0;  // rad/s
  const int MAX_PWM = 255;

  auto to_pwm = [](double rad_per_sec) -> int {
    int pwm = static_cast<int>((rad_per_sec / MAX_WHEEL_SPEED) * MAX_PWM);
    return std::clamp(pwm, -MAX_PWM, MAX_PWM);
  };

  int motor1 = to_pwm(wheel_fl);
  int motor2 = to_pwm(wheel_fr);
  int motor3 = to_pwm(wheel_rl);
  int motor4 = to_pwm(wheel_rr);

  // ==========================================
  // 步骤 2: 构建命令字符串（根据实际协议）
  // ==========================================

  // 示例格式 A: "M1:100,M2:-50,M3:100,M4:-50\n"
  std::string command = "M1:" + std::to_string(motor1) +
                        ",M2:" + std::to_string(motor2) +
                        ",M3:" + std::to_string(motor3) +
                        ",M4:" + std::to_string(motor4) + "\n";

  // ==========================================
  // 步骤 3: 发送命令
  // ==========================================

  try {
    serial_port_->Write(command);

    RCLCPP_DEBUG(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Sent: %s", command.c_str());
  } catch (const std::exception& e) {
    RCLCPP_ERROR(
      rclcpp::get_logger("MecanumHardwareInterface"),
      "Serial write error: %s", e.what());
  }
}
```

---

## 8. 调试清单

### 8.1 协议确认清单

- [ ] 查找到控制板文档
- [ ] 确认波特率: ____________
- [ ] 确认数据格式: ASCII / 二进制
- [ ] 确认命令格式: ____________
- [ ] 确认速度值范围: ____________
- [ ] 确认速度单位: PWM / RPM / rad/s / 其他
- [ ] 测试发送命令，电机有响应
- [ ] 确认 Motor 1~4 对应的轮子位置
- [ ] 确认正反转方向

### 8.2 测量清单

- [ ] 轮子半径 `r` = ______ m
- [ ] 前后轮距 `2*lx` = ______ m → `lx` = ______ m
- [ ] 左右轮距 `2*ly` = ______ m → `ly` = ______ m

---

## 9. 下一步

确认协议后：
1. 实现 `send_motor_commands()` 函数
2. 更新配置文件中的参数（轮子半径、轮距）
3. 编译和测试
4. 调试运动控制

---

## 10. 常见问题

### Q: 串口打不开
**A**:
```bash
# 检查设备
ls -l /dev/ttyUSB*

# 修改权限
sudo chmod 666 /dev/ttyUSB0

# 或添加到组
sudo usermod -aG dialout $USER
```

### Q: 发送命令无响应
**A**:
1. 检查波特率是否正确
2. 检查命令格式是否正确
3. 检查电源是否充足
4. 尝试用串口调试助手测试

### Q: 电机转向错误
**A**:
1. 检查电机接线
2. 在代码中取反对应电机的速度值
3. 重新确认 Motor 编号映射

### Q: 没有控制板文档
**A**:
1. 搜索控制板型号
2. 查看板子上的芯片型号
3. 尝试常见协议格式
4. 用示例代码反推协议

---

**准备好后，请告诉我协议信息，我会帮你完成代码实现！**
