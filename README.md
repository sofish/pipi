# pipi - Personal Robot Assistant

**Real-time AI Robot on Jetson Orin Nano Super | ROS 2 Humble | 2025 Optimized**

## 🎯 What it Does

- **Voice Control**: "Hey pipi" wake word → Qwen2.5-0.5B local LLM → 1.1s response
- **Person Following**: 50 FPS detection + tracking, outdoor companion robot
- **Home Automation**: Voice-controlled smart home via Home Assistant
- **Autonomous Nav**: GPU SLAM (250 FPS) + LiDAR odometry + mecanum wheels

## ⚡ Performance (Real Benchmarks)

| Component | Speed | Notes |
|-----------|-------|-------|
| **Detection** | 50 FPS | YOLO11n INT8, 1080p |
| **Tracking** | 35+ FPS | ByteTrack, 77% MOTA |
| **Visual SLAM** | 250 FPS | cuVSLAM GPU, frees CPU |
| **LiDAR Odom** | 40+ Hz | KISS-ICP CPU, KITTI 2nd |
| **Voice Response** | 1.1s | Simple queries, streaming |
| **TTS** | 50ms | Kokoro-82M, 10x faster |
| **Navigation** | 100+ Hz | MPPI 2025, 45% faster |
| **GPU Memory** | 7.7/8GB | All models loaded |

## 🚀 Quick Start

### Hardware Requirements
- **Jetson Orin Nano Super** (8GB) + JetPack 6.x
- **Sensors**: Stereo cameras (IMX219 65mm), LiDAR, IMU, mic, speaker
- **Base**: Mecanum wheels (omnidirectional)
- **Storage**: 64GB+ (NVMe recommended)

### Install (5 Minutes)

```bash
# 1. Clone
git clone https://github.com/your-username/pipi-robot.git && cd pipi-robot

# 2. Configure
cp .env.example .env
# Edit: DEEPSEEK_API_KEY, HA_URL, HA_TOKEN

# 3. Start
docker compose up -d

# 4. Calibrate cameras (first time)
docker compose --profile calibration up stereo-calibration

# 5. Monitor
# Foxglove: ws://jetson-ip:4765
# Grafana: http://jetson-ip:4300
```

## 📁 Structure (100% Flat + Self-Contained)

```
pipi/
├── docker-compose.yml     # 35 services (pp-* prefix)
├── .env.example           # Config template
├── CLAUDE.md              # Project rules for AI agents
├── Dockerfile.template    # Template for new packages
├── pipi_*/                # ROS 2 packages (100% self-contained)
│   ├── src/, launch/      # Package source code
│   ├── config/            # ALL configs (cyclonedds.xml + service-specific)
│   ├── package.xml        # ROS 2 manifest
│   └── Dockerfile         # Docker build per package
├── models/                # ML models (YOLO, LLM, TTS, etc.)
├── maps/                  # SLAM maps
└── docs/
    ├── spec-*.md          # Specs (PRD, tech stack, roadmap)
    └── arch-*.md          # Architecture docs
```

**Key**: No shared config directory - every package is independent!

## 🎯 Core Features

| Category | Technology | Key Specs |
|----------|-----------|-----------|
| **Voice** | Kokoro-82M TTS, WhisperTRT ASR, openWakeWord | 40-70ms TTS, 2-tier LLM (Qwen2.5-0.5B local + DeepSeek remote), streaming |
| **Vision** | YOLO11n INT8, ByteTrack, OSNet-x0.25 | 50 FPS detection, 35+ FPS tracking, on-demand ReID |
| **Depth** | Isaac ROS ESS DNN | 72.5 FPS @ 576p stereo depth |
| **SLAM** | cuVSLAM (visual) + KISS-ICP (LiDAR) | 250 FPS GPU SLAM, 40+ Hz LiDAR odom, dual EKF fusion |
| **Navigation** | Nav2 MPPI 2025, Cyclone DDS | 100+ Hz planning, <120ms emergency stop |
| **Home** | Home Assistant, MQTT-over-WebSocket | Wi-Fi/BLE/Geofence location (>95%), voice control |
| **Behavior** | BehaviorTree.CPP v4 | Priority-based modes: Idle, Voice, Following, Home |
| **Monitoring** | Foxglove, Prometheus, Grafana | ROS topics (4765), metrics (4090), dashboards (4300) |

## 🔧 Configuration

All settings in `.env` (copy from `.env.example`):

- **LLM**: `DEEPSEEK_API_KEY`, `LOCAL_LLM_MODEL` (0.5b/1.5b/3b), quantization (fp16/int8/int4)
- **Home Assistant**: `HA_URL`, `HA_TOKEN`, `MQTT_BROKER`, `HA_MQTT_MODE` (hybrid/mqtt/websocket)
- **Vision**: `YOLO_MODEL`, `YOLO_PRECISION`, `TRACKER_TYPE`, `REID_MODEL`
- **Navigation**: `FOLLOWING_DISTANCE_MIN/MAX`, `EMERGENCY_STOP_DISTANCE`, `NAV2_CONTROLLER`
- **Performance**: `GPU_MEMORY_LIMIT_MB`, `*_CPU_AFFINITY`, temperature limits

Behavior trees: `behavior_trees/*.xml` | Nav2 params: `config/nav2/nav2_mppi_params.yaml`

## 📊 Monitoring

| Tool | URL | Purpose |
|------|-----|---------|
| **Foxglove** | ws://jetson-ip:4765 | ROS topics visualization, load `config/foxglove/pipi_layout.json` |
| **Grafana** | http://jetson-ip:4300 | System dashboards (CPU/GPU/temp), ROS metrics, robot state |
| **Prometheus** | http://jetson-ip:4090 | Raw metrics endpoint for debugging |

## 🧪 Testing

```bash
# Unit tests
docker compose exec ros2-base colcon test --packages-select behavior_manager

# Integration tests (voice, following, home control)
ros2 launch pipi_tests test_{voice_pipeline,person_following,home_control}.launch.py

# Benchmarks (saves to ./benchmarks/)
./scripts/benchmark.sh
```

## 🚦 Usage

**Voice**: "hey pipi" → "现在有点热" → Robot adjusts AC (if at home)
**Following**: `ros2 service call /behavior/start_following std_srvs/srv/Trigger`
**Home Control**: `ros2 service call /home/control_device pipi_msgs/srv/HomeControl "{device: 'climate.living_room', action: 'set_temperature', value: '24'}"`

## 📈 Performance Tuning

**GPU OOM**: Set `LOCAL_LLM_QUANTIZATION=int4`, `YOLO_MODEL=yolo11n.engine`, lower `depth_resolution` in `config/isaac_ros/ess_config.yaml`
**CPU Affinity**: Assign cores in `.env`: `PERCEPTION_CPU_AFFINITY=0,1,2,3`, `NAVIGATION_CPU_AFFINITY=4,5`, `VOICE_CPU_AFFINITY=6,7`
**DDS**: Cyclone DDS pre-configured, tune QoS in `config/ros2/cyclonedds.xml`, shared memory for images

## 🐛 Troubleshooting

| Issue | Quick Fix |
|-------|-----------|
| **Container fails** | `docker compose logs [name]` → Check GPU runtime (`nvidia-smi`), device permissions (`chmod 666 /dev/video* /dev/snd/*`), port conflicts (`lsof -i :4765`) |
| **Voice issues** | Test mic (`arecord -l`), adjust `WAKE_WORD_THRESHOLD` (lower = sensitive), set `WAKE_WORD_DEVICE=cuda` for mic arrays |
| **Navigation** | Visualize costmap in Foxglove, check TF (`ros2 run tf2_tools view_frames`), verify odometry (`ros2 topic hz /odometry/filtered`) |
| **High temp** | Enable fan (`sudo jetson_clocks --fan`), lower camera FPS, use lighter models (YOLO11n, Qwen 0.5B), disable containers |

## 📚 Documentation

- **Specs**: [PRD](docs/spec-prd.md) | [Tech Stack 2025](docs/spec-tech-stack-2025.md) | [Roadmap](docs/spec-implementation-roadmap.md)
- **Architecture**: [Orchestration](docs/arch-orchestration.md) | [Voice Optimization](docs/arch-voice-optimization.md) | [Migration Guide](docs/arch-migration-guide.md)

## 🤝 Contributing

Fork → Feature branch → Commit → PR. Follow naming conventions (pp-* containers, docs prefixes).

## 📄 License

Components: ROS 2 (Apache 2.0), Isaac ROS (Apache 2.0), YOLO11 (AGPL-3.0), TensorRT-LLM (Apache 2.0), Qwen2.5 (Apache 2.0), BehaviorTree.CPP (MIT)

## 📞 Support

[Issues](https://github.com/your-username/pipi-robot/issues) | [Discussions](https://github.com/your-username/pipi-robot/discussions) | Docs: `docs/`

---

**v2.0.0** | Updated 2025-10-11 | Flat Structure | Jetson Orin Nano Super + JetPack 6.0
