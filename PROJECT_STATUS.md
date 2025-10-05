# pipi Robot - Project Status

**Last Updated**: 2025-10-05
**Status**: ✅ Project Structure Organized - Ready for Implementation

---

## ✅ Completed

### 1. Research & Design
- ✅ Researched ROS 2 + Docker best practices (2025)
- ✅ Analyzed Single Responsibility and KISS principles for robotics
- ✅ Designed optimized project hierarchy (24 packages, layered dependencies)
- ✅ Documented structure rationale in `docs/arch-project-structure.md`

### 2. Directory Structure
```
pipi-robot/
├── ros2_ws/src/          # 23 ROS 2 packages (flat structure)
├── containers/           # Docker multi-stage build templates
├── config/               # Per-service configuration files
├── models/               # ML models (gitignored, with .gitkeep)
├── maps/                 # SLAM maps
├── bags/                 # ROS 2 bag recordings
├── scripts/              # Utility scripts
└── docs/                 # Documentation with prefixes
```

### 3. ROS 2 Packages Created (23 total)

**Layer 0 - Messages (No Dependencies)**:
- `pipi_msgs` - Custom messages/services/actions ✅ package.xml, CMakeLists.txt created

**Layer 1 - Description & Drivers**:
- `pipi_description` - URDF, meshes, TF
- `pipi_camera_driver` - IMX219 stereo cameras
- `pipi_lidar_driver` - LiDAR interface
- `pipi_imu_driver` - IMU sensor

**Layer 2 - Core Nodes**:
- `pipi_voice_wake` - Wake word detection
- `pipi_voice_asr` - ASR (WhisperTRT)
- `pipi_voice_tts` - TTS (Kokoro-82M)
- `pipi_llm_local` - Local LLM (Qwen2.5-0.5B)
- `pipi_llm_router` - NLU routing
- `pipi_perception_detector` - YOLO11n INT8
- `pipi_perception_tracker` - ByteTrack
- `pipi_perception_reid` - OSNet-x0.25
- `pipi_depth` - Isaac ROS ESS
- `pipi_slam_visual` - Isaac ROS cuVSLAM
- `pipi_slam_lidar` - KISS-ICP

**Layer 3 - High-Level Nodes**:
- `pipi_localization` - robot_localization EKF fusion
- `pipi_navigation` - Nav2 MPPI integration
- `pipi_behavior` - BehaviorTree.CPP orchestrator
- `pipi_home_bridge` - Home Assistant MQTT bridge
- `pipi_location` - Wi-Fi/BLE/Geofence detector

**Layer 4 - Bringup**:
- `pipi_bringup` - Launch files (depends on all)

**Special**:
- `pipi_control` - Mecanum drive ros2_control hardware_interface

### 4. Docker Templates
- ✅ `containers/Dockerfile.template` - Multi-stage build (base → deps → overlay)
- ✅ `containers/entrypoint.template.sh` - ROS 2 entrypoint script
- ✅ Tsinghua mirrors configured for pip, apt, ROS 2, rosdep

### 5. Configuration Files
- ✅ `config/ros2/cyclonedds.xml` - DDS QoS settings
- ✅ Configuration directories for: nav2, camera, behavior_trees, prometheus, grafana

### 6. Scripts
- ✅ `scripts/download_models.sh` - Model download automation (template)
- ✅ `scripts/setup_jetson.sh` - Jetson system setup

### 7. Project Files
- ✅ `.gitignore` - Ignores build artifacts, models, maps, bags
- ✅ `.gitkeep` - Placeholder files for empty directories
- ✅ `CLAUDE.md` - Updated with structure, mirrors, naming conventions
- ✅ `README.md` - Consolidated user documentation
- ✅ `CHANGELOG.md` - Streamlined version history
- ✅ `docker-compose.yml` - 35 services defined (from previous work)
- ✅ `.env.example` - Configuration template

### 8. Documentation
- ✅ `docs/spec-prd.md` - Product requirements
- ✅ `docs/spec-tech-stack-2025.md` - Technical stack details
- ✅ `docs/spec-implementation-roadmap.md` - Development roadmap
- ✅ `docs/arch-orchestration.md` - Architecture & orchestration
- ✅ `docs/arch-voice-optimization.md` - Voice pipeline optimization
- ✅ `docs/arch-migration-guide.md` - Migration guide
- ✅ `docs/arch-project-structure.md` - **NEW** Project structure & organization

---

## 🚧 Next Steps (Implementation Phase)

### Phase 1: Core Infrastructure (Week 1-2)
1. **pipi_msgs** - Define all custom messages, services, actions
   - VoiceCommand.msg, DetectionResult.msg, PersonTracking.msg
   - HomeControl.srv, StartFollowing.srv
   - FollowPerson.action

2. **pipi_description** - Robot URDF and TF
   - Base robot model
   - Camera frames, LiDAR frame, IMU frame
   - TF tree configuration

3. **Hardware Drivers**
   - pipi_camera_driver (IMX219 stereo)
   - pipi_lidar_driver
   - pipi_imu_driver

### Phase 2: Voice Pipeline (Week 2-3)
4. **pipi_voice_wake** - openWakeWord integration
5. **pipi_voice_asr** - WhisperTRT integration
6. **pipi_llm_local** - Qwen2.5-0.5B TensorRT-LLM
7. **pipi_llm_router** - Intent routing logic
8. **pipi_voice_tts** - Kokoro-82M integration

### Phase 3: Vision & Perception (Week 3-4)
9. **pipi_perception_detector** - YOLO11n INT8 + TensorRT
10. **pipi_perception_tracker** - ByteTrack integration
11. **pipi_perception_reid** - OSNet-x0.25
12. **pipi_depth** - Isaac ROS ESS wrapper

### Phase 4: SLAM & Navigation (Week 4-5)
13. **pipi_slam_visual** - Isaac ROS cuVSLAM wrapper
14. **pipi_slam_lidar** - KISS-ICP integration
15. **pipi_localization** - robot_localization dual EKF
16. **pipi_navigation** - Nav2 MPPI configuration
17. **pipi_control** - Mecanum drive hardware_interface

### Phase 5: Behavior & Integration (Week 5-6)
18. **pipi_behavior** - BehaviorTree.CPP orchestrator
19. **pipi_home_bridge** - Home Assistant integration
20. **pipi_location** - Location detection
21. **pipi_bringup** - Launch file creation

### Phase 6: Testing & Optimization (Week 6-7)
22. Integration testing
23. Performance benchmarking
24. GPU memory optimization
25. Documentation updates

---

## 📋 Package Implementation Checklist

For each package, create:
- [ ] `package.xml` - ROS 2 package manifest
- [ ] `CMakeLists.txt` - Build configuration
- [ ] `src/` or `scripts/` - Source code
- [ ] `launch/` - Launch files (if applicable)
- [ ] `config/` - Configuration files (if applicable)
- [ ] `test/` - Unit tests
- [ ] `README.md` - Package documentation
- [ ] Dockerfile in `containers/<service>/`
- [ ] entrypoint.sh in `containers/<service>/`

---

## 🔧 Development Workflow

1. **Start with Layer 0** (`pipi_msgs`)
   - Define all interfaces first
   - Build and source

2. **Implement Layer by Layer**
   - Layer 1 (drivers) depends on msgs
   - Layer 2 (nodes) depends on msgs + drivers
   - Layer 3 (high-level) depends on lower layers
   - Layer 4 (bringup) depends on all

3. **Test Each Package**
   - Unit tests: `colcon test --packages-select <package>`
   - Integration tests: Launch files
   - Benchmarks: Performance validation

4. **Dockerize Each Service**
   - Copy template Dockerfile
   - Customize for package
   - Build: `docker compose build <service>`
   - Test: `docker compose up <service>`

---

## 📚 Quick Reference

### Build Commands
```bash
# Build all packages
cd ros2_ws
colcon build

# Build specific package
colcon build --packages-select pipi_msgs

# Build with debug symbols
colcon build --cmake-args -DCMAKE_BUILD_TYPE=Debug

# Clean build
rm -rf build/ install/ log/
colcon build
```

### Docker Commands
```bash
# Build all services
docker compose build

# Build specific service
docker compose build pp-voice-wake

# Start all services
docker compose up -d

# View logs
docker compose logs -f pp-voice-wake

# Stop all services
docker compose down
```

### Development Tips
- Source workspace: `source ros2_ws/install/setup.bash`
- Check dependencies: `rosdep install --from-paths src --ignore-src -y`
- List topics: `ros2 topic list`
- Monitor with Foxglove: `ws://jetson-ip:4765`

---

## 🎯 最新进展 (2025-10-05)

### Feature 001: 麦克纳姆轮控制

**状态**: ✅ 代码框架完成，⏰ 等待用户确认协议

**已完成**:
1. ✅ 创建 `pipi_control` 包（Hardware Interface）
2. ✅ 实现麦克纳姆轮逆运动学
3. ✅ 串口通信框架（libserial）
4. ✅ ros2_control 插件实现
5. ✅ 控制器配置文件
6. ✅ 测试启动文件
7. ✅ 串口测试工具
8. ✅ 协议分析指南文档

**等待用户操作**:
- ⏰ 接上控制板
- ⏰ 运行 `scripts/test_serial_port.py` 确认通信协议
- ⏰ 测量机器人参数（轮子半径、轮距）
- ⏰ 确认 Motor 1-4 对应的轮子位置

**详细文档**: `docs/features/001-mecanum-wheel-control.md`

---

**Status**: ✅ Structure complete, Feature 001 framework ready, awaiting protocol confirmation
