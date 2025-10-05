# PRD — pipi 个人机器人

## 1. 概述
pipi 是一款基于 Jetson Orin Nano Super 的语音/视觉交互机器人。  
目标：通过语音唤醒，理解用户意图，完成家居控制、陪伴运动、问候互动、问答对话等功能。  
运行环境：Ubuntu + Docker (docker compose + jetson-containers)，所有模块容器化，ROS 2 Humble 作为核心总线。

---

## 2. 用户需求
1. **语音交互**
   - 通过“hey pipi”唤醒。
   - 执行指令，如“现在有点热”→空调调节；“陪我运动”→跟随并计时。
   - 支持问答，本地小模型快速响应，复杂问题远程调用 DeepSeek。

2. **移动与跟随**
   - 安装麦克纳姆轮底盘，可全向移动。
   - 在户外公园识别并跟随用户，时长可设定（如 45 分钟）。
   - 能动态避障，避免碰撞。

3. **视觉识别**
   - 双目摄像头获取深度信息。
   - 激光雷达用于定位与安全避障。
   - 能识别用户本人，支持问候与身份确认。

4. **家居联动**
   - 与 Home Assistant 集成，控制空调等设备。
   - 仅在“在家中”判定为真时执行家居相关命令。

5. **安全与可用性**
   - 急停策略：0.5 m 前方障碍即停。
   - 电量、温度等运行状态需实时监控。
   - 容器化部署，支持日志与监控。

---

## 3. 功能拆分（Feature Breakdown）
### 基础
- [F0] **基础环境**：ROS 2 + Docker + NVIDIA runtime 架构
- [F1] **语音唤醒**：openWakeWord 本地触发
- [F2] **语音识别 (ASR)**：whisper.cpp (CUDA 加速)
- [F3] **意图解析 (NLU)**：Ollama 本地模型 + 远程 DeepSeek 兜底
- [F4] **语音合成 (TTS)**：Piper

### 家居
- [F5] **“是否在家”判定**：Wi-Fi、BLE、Geofence 融合
- [F6] **Home Assistant 集成**：控制空调，获取状态

### 感知
- [F7] **双目标定与深度**：stereo_image_proc，校准与深度估计
- [F8] **LiDAR 驱动与外参**：点云/scan 输入
- [F9] **人体检测与跟踪**：YOLOv8 + ByteTrack + ReID
- [F10] **视觉里程计/SLAM 融合**：ORB-SLAM3 + robot_localization

### 导航与运动
- [F11] **局部避障**：LiDAR + 立体深度联合 costmap
- [F12] **麦克纳姆运动学**：ros2_control 控制器
- [F13] **跟随策略**：锁定目标 ID，保持 1.5–2.0 m
- [F14] **Nav2 集成**：局部规划，安全层

### 交互
- [F15] **问候检测**：识别主人并主动问候
- [F16] **任务计时器**：运动/任务倒计时与中断恢复
- [F17] **行为树编排**：统一串联语音→NLU→技能执行
- [F18] **本地/远程 LLM 路由**：意图分流，本地快答 + 远程兜底

### 场景闭环
- [F19] **家居闭环用例**：语音→空调控制→状态播报
- [F20] **户外闭环用例**：语音→运动跟随→计时→结束
- [F21] **监控与日志**：rosbag2 录制 + Grafana 监控

---

## 4. 技术栈
- **平台**：Ubuntu 22.04, JetPack 6.x, ROS 2 Humble
- **容器**：docker + docker compose, jetson-containers
- **语音**：openWakeWord, whisper.cpp, Ollama(Qwen2.5), Piper
- **视觉**：IMX219 stereo, YOLOv8, ByteTrack, OSNet ReID
- **定位/避障**：ORB-SLAM3, LiDAR 驱动, Nav2, robot_localization
- **家居**：Home Assistant, MQTT/REST
- **编排**：BehaviorTree.CPP
- **监控**：Prometheus/Grafana, rosbag2, Loki

---

## 5. 验收标准
- **语音**：唤醒正确率 ≥ 90%，ASR 准确率 ≥ 90%
- **家居**：指令到设备响应 < 5 s
- **跟随**：1.5–2.0 m 距离保持，丢失恢复 < 3 s
- **避障**：急停延迟 < 120 ms
- **问候**：正确识别主人 ≥ 95%
- **任务计时**：误差 ≤ ±5 s
- **整体**：所有模块可容器化启动/停止；日志可追溯

---

## 6. 非功能需求
- **安全性**：容器隔离，HA token 加密存储
- **扩展性**：支持后续增加传感器或新技能
- **可维护性**：所有配置文件项目内本地化，不改 host 全局
- **可移植性**：从 Jetson Orin Nano 迁移到 Orin NX 最小代价
