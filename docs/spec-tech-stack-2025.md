# pipi Robot - Optimized Technology Stack 2025

## Executive Summary
This document details the optimized technology stack for the pipi personal robot based on Jetson Orin Nano Super, incorporating 2025's latest performance improvements and best practices.

---

## 1. Core Platform Architecture

### 1.1 Base System
- **OS**: Ubuntu 22.04 LTS
- **Compute**: NVIDIA Jetson Orin Nano Super
- **ROS**: ROS 2 Humble Hawksbill
- **JetPack**: 6.x (latest stable)

### 1.2 Containerization
```yaml
# Docker Compose Strategy
version: "3.9"
services:
  base:
    runtime: nvidia
    network_mode: host
    ipc: host
    environment:
      - RMW_IMPLEMENTATION=rmw_cyclonedds_cpp  # Critical: Replace FastDDS
      - DISPLAY=${DISPLAY}
```

**Key Improvements:**
- Cyclone DDS replaces FastDDS (resolves common ROS 2 Humble networking issues)
- NVIDIA Container Runtime for GPU access
- Host networking for optimal ROS 2 performance

---

## 2. Voice Interaction Pipeline

### 2.1 Wake Word Detection
**Technology**: openWakeWord
- **Trigger**: "hey pipi"
- **Performance**: >90% accuracy, <0.5 false accepts/hour
- **Advantages over Porcupine**: Free custom training, 15-20 models on single RPi3 core
- **Deployment**: Dedicated container, **CPU-first with GPU optional**

**CPU vs GPU Decision:**
- **Default: CPU** - Wake word models are tiny (~5MB), run efficiently on CPU with <5% single-core usage
- **Use GPU when**:
  - Running 3+ wake word models simultaneously (owner name, emergency words, etc.)
  - Using microphone array with beamforming preprocessing
  - Implementing advanced noise reduction (RNNoise, etc.)
  - Need <50ms detection latency (GPU can reduce from ~100ms to <50ms)
- **Resource trade-off**: GPU adds ~200MB VRAM overhead but can process 10x faster
- **Recommendation**: Start with CPU, switch to GPU if adding mic array or multiple models

### 2.2 Speech Recognition (ASR)
**Technology**: WhisperTRT (NVIDIA TensorRT-optimized)
- **Model**: base.en
- **Performance**: 3x faster than whisper.cpp, 60% less memory
- **Latency**: <500ms for 5-second clips
- **Why not Faster-Whisper**: CUDA compilation issues on Jetson
- **Deployment**: GPU-accelerated container

### 2.3 Text-to-Speech (TTS)
**Technology**: Kokoro-82M (primary), FastPitch+HiFiGAN (fallback)

#### Kokoro-82M (Recommended)
- **Latency**: 40-70ms on GPU (10x faster than Piper)
- **Quality**: High (trained on 50M tokens, multi-speaker)
- **Size**: 82M parameters (~350MB model)
- **GPU Memory**: Minimal (~200-300MB VRAM)
- **Streaming**: Yes (progressive audio generation)
- **Throughput**: 90-210x real-time on Jetson Orin
- **Why over Piper**: Superior quality + 10x faster while using same GPU resources

#### FastPitch + HiFiGAN (NVIDIA Native Fallback)
- **Latency**: ~230ms TTFA (Time to First Audio)
- **RTFx**: 23x real-time (generates faster than playback)
- **Integration**: jetson-voice library (TensorRT optimized)
- **GPU Memory**: ~400MB VRAM
- **Why over XTTS-v2**: XTTS too heavy (~2GB), Bark unstable on Jetson
- **Deployment**: NVIDIA NeMo + TensorRT container

### 2.4 Natural Language Understanding (NLU/LLM)

**Design Goal**: Siri-like conversational response times (<1s for simple queries, <3s for complex)

**Challenge**: Full LLM inference creates unacceptable latency (Qwen2.5-3B TTFT ~1.5s)

**Solution**: Two-tier streaming architecture with intelligent routing

#### Tier 1: Local LLM (80-90% of queries)
**Technology**: TensorRT-LLM + Qwen2.5-0.5B-Instruct
- **Parameters**: 0.5B (optimized for edge devices)
- **Quantization**: INT4 AWQ (~500MB VRAM)
- **Time-to-First-Token (TTFT)**: ~200-400ms (4-5x faster than 3B)
- **Token Generation Speed**: ~150-200 tokens/sec
- **Streaming**: Enabled (critical for perceived speed)
- **Total Pipeline Latency**: ~1.4s (wake + ASR + LLM + TTS)
- **GPU Memory**: 500MB vs 4GB for 3B (can coexist with perception models)

**Why Qwen2.5-0.5B over 3B:**
- **Speed**: 4-5x faster inference (critical for conversational AI)
- **Memory**: 8x less VRAM (500MB vs 4GB) - enables simultaneous vision processing
- **Quality**: "Well-suited for edge-side applications" (Alibaba), handles simple/medium complexity well
- **Research**: User expectation for simple queries is <1s; 0.5B meets this, 3B does not (>2s)
- **Use Case**: 80-90% of voice commands are simple (climate control, navigation, status queries)

#### Tier 2: Remote LLM (10-20% of queries)
**Technology**: DeepSeek API (streaming)
- **Use Case**: Complex reasoning, planning, latest knowledge
- **Streaming**: Enabled for progressive response
- **Total Latency**: ~2-3s (acceptable for complex queries)
- **Examples**:
  - "帮我规划下周的健身计划，要结合天气和我的日程安排"
  - Multi-turn conversations requiring context
  - Questions requiring recent information beyond training data

#### Intelligent Routing Strategy

**Method 1: LLM Self-Awareness (Recommended)**
```python
# Teach Qwen2.5-0.5B to detect its own limitations via system prompt
SYSTEM_PROMPT = """
对于简单问题（设备控制、问候、状态查询），直接回答。
对于复杂问题（规划、深度推理、最新知识），回复：
"这个问题比较复杂，让我调用云端助手为您详细解答。"
"""

# Qwen decides: "这个问题比较复杂..." → route to DeepSeek
```

**Method 2: Confidence-Based Routing**
- Local LLM confidence score >0.85 → use local response
- Confidence score <0.85 → route to DeepSeek API
- No intermediate response needed, seamless handoff

#### Streaming Implementation

**Critical for User Experience:**
```
Traditional (Poor UX):
  [2 second silence] → "好的，我已经把空调温度调低了"

Streaming (Good UX):
  [300ms] "好的" ← User hears response start!
  [+200ms] "我已经"
  [+200ms] "把空调温度调低了"

  Perceived latency: 50-70% reduction
```

**Benefits:**
- TTS starts playing as soon as first tokens arrive
- User receives immediate feedback (no awkward silence)
- Total latency unchanged, but feels 2x faster
- Works for both local (Qwen) and remote (DeepSeek)

#### Performance Metrics

| Scenario | TTFT | Total Latency | User Experience |
|----------|------|---------------|-----------------|
| Simple query (local) | ~300ms | ~1.4s | ✓ Good |
| Medium query (local) | ~300ms | ~1.6s | ✓ Acceptable |
| Complex query (remote) | ~1.5s | ~3.0s | ✓ Expected for complexity |
| Streaming benefit | - | -50% perceived | ✓ Feels instant |

**Research Benchmarks:**
- Human conversation response: 208ms average
- Ideal conversational AI: 200-500ms
- Acceptable latency: <1 second
- Poor UX: >1 second (40% increase in user drop-off)
- Qwen2.5-0.5B meets acceptable threshold; Qwen2.5-3B does not

---

## 3. Vision & Perception Stack

### 3.1 Object Detection
**Technology**: YOLO11n + TensorRT INT8
- **Model**: YOLO11n (nano)
- **Precision**: INT8 quantization (optimized for Jetson edge)
- **Performance**: ~50 FPS @ 1920x1080 on Orin Nano 8GB (vs 10-12 FPS FP16)
- **Input Size**: 640x640
- **Accuracy**: Slight mAP decrease acceptable for 5x speed gain
- **Why INT8**: TensorRT INT8 fastest on Jetson, real-time performance critical
- **Why YOLO11n**: Latest architecture, better mAP/params ratio than YOLOv8n
- **Calibration**: Must calibrate on deployment device for optimal INT8 accuracy

**Performance Metrics**:
- FP16: 10-12 FPS (unacceptable for real-time)
- INT8: ~50 FPS (real-time capable)
- Memory: ~600MB VRAM (vs 800MB FP16)

### 3.2 Multi-Object Tracking
**Technology**: ByteTrack
- **Performance**: Near real-time, 35+ FPS on Orin Nano (YOLO+ByteTrack)
- **Features**: Simple yet effective, handles occlusions well
- **MOTA**: 77.3% on standard benchmarks
- **Why over BoT-SORT**: BoT-SORT slower and resource-heavy; ByteTrack "default for real-time"
- **Why over DeepSORT**: ByteTrack faster with minimal accuracy compromise
- **Integration**: Native with Ultralytics YOLO11
- **Identity Preservation**: Combined with OSNet ReID for person following

**Trade-off Analysis**:
- BoT-SORT: Highest accuracy but "slow, uses more resources"
- ByteTrack: "Near real-time inference", optimized for speed
- Use case: Speed > perfect identity for person following

### 3.3 Person Re-Identification (ReID)
**Technology**: OSNet-x0.25 (lightweight variant)
- **Purpose**: Identify and track owner across frames
- **Model Size**: ~200MB (vs 300MB full OSNet)
- **Accuracy**: 85.6% mAP (2025 edge deployment research)
- **Strategy**: On-demand feature extraction (not every frame)
- **Integration**: With ByteTrack for identity preservation
- **Architecture**: Hybrid edge approach - detection/tracking on device, ReID when needed
- **Why lightweight**: Balance accuracy vs real-time performance on Jetson

### 3.4 Stereo Depth Estimation
**Technology**: Isaac ROS ESS (Efficient Stereo Segmentation) DNN
- **Performance**: 72.5 fps @ 576p on AGX Orin (42.1 fps on Orin NX)
- **Latency**: 17-26ms
- **Advantage**: 3-5x faster than traditional stereo_image_proc
- **Alternative**: Isaac ROS GPU-accelerated stereo_image_proc (classical CV)
- **Cameras**: Dual IMX219 with calibration

**Why Isaac ROS ESS:**
- DNN-based, pre-trained on robotics datasets
- TensorRT optimization
- Continuous depth perception vs binary classification (Bi3D)

### 3.5 LiDAR
**Technology**: Standard ROS 2 LiDAR driver (model-specific)
- **Use Case**: Localization, safety, obstacle avoidance
- **Fusion**: With stereo depth in costmap

---

## 4. SLAM & Localization

### 4.1 Visual SLAM (GPU-Accelerated)
**Technology**: Isaac ROS cuVSLAM
- **Sensors**: Stereo cameras + IMU
- **Performance**: 250 FPS on Jetson (GPU-accelerated)
- **Accuracy**: Lower translation/rotation error vs ORB-SLAM2 on KITTI dataset
- **GPU Memory**: ~800MB VRAM
- **Why over RTABMap**:
  - RTABMap ICP odometry uses 100% CPU core at 60Hz
  - cuVSLAM GPU-accelerated, frees CPU for other tasks
  - "Best-in-class" low latency for real-time robotics
- **Why over ORB-SLAM3**: GPU acceleration + TensorRT optimization for Jetson
- **Limitation**: No built-in LiDAR fusion (solved with separate LiDAR odometry)

**Design Decision**: GPU-accelerated VSLAM critical for Jetson performance

### 4.2 LiDAR Odometry
**Technology**: KISS-ICP
- **Sensor**: LiDAR only
- **Performance**: 40+ Hz, CPU-efficient
- **Accuracy**: KITTI 2nd place among open-source (0.51% avg relative error)
- **Why KISS-ICP**:
  - "Just works" with minimal tuning (7 standard parameters)
  - Lightweight, runs on CPU while cuVSLAM uses GPU
  - Simple point-to-point ICP, robust across environments
- **Why over FAST-LIO2**: Better accuracy but needs more resources (ARM support exists)
- **Why separate from VSLAM**: Complementary - visual degrades in textureless, LiDAR degrades in vegetation

**Parameters**: Standard set works across most environments without tuning

### 4.3 Sensor Fusion
**Technology**: robot_localization (Dual EKF)
- **Inputs**:
  - cuVSLAM visual odometry (GPU)
  - KISS-ICP LiDAR odometry (CPU)
  - IMU
  - Wheel odometry
- **Configuration**: Dual EKF (local + global frames)
- **Why over GTSAM**: Simpler integration, real-time performance, proven ROS 2 support
- **Benefit**: Multi-modal fusion - visual + LiDAR compensate each other's weaknesses

---

## 5. Navigation & Motion Control

### 5.1 Local Planning
**Technology**: Nav2 MPPI Controller (2025 Optimized)
- **Performance**: 100+ Hz on modest Intel i5, 45% speedup (6.8ms from 12.3ms)
- **Update**: Jan 2025 MPPI + Smac Planner optimizations
- **Advantages**:
  - Modern predictive control (vs reactive DWB)
  - Handles dynamic obstacles intelligently
  - Native omnidirectional support for mecanum wheels
  - Optimization-based trajectory planning
- **Why over DWB**: DWB faster but less intelligent path planning
- **Why over TEB**: TEB good but high compute burden, not native ROS2 Iron+
- **Configuration**: Tuned for 1.5-2.0m person following distance
- **Version**: Nav2 latest (includes 2025 performance improvements)

### 5.2 Motion Control
**Technology**: ros2_control
- **Controller Type**: Mecanum drive controller
- **Kinematics**: Omnidirectional (X, Y, θ)
- **Hardware Interface**: Custom for mecanum base

### 5.3 Costmap Configuration
**Layers**:
1. Static map (optional for indoor)
2. Obstacle layer (LiDAR + stereo depth fusion)
3. Inflation layer
4. Voxel layer (3D obstacles)

**Safety**: Emergency stop at 0.5m obstacle distance (<120ms latency)

### 5.4 DDS Middleware
**Technology**: Cyclone DDS (RMW)
- **Why Cyclone DDS**:
  - Better performance on embedded platforms (Raspberry Pi/Jetson tests, 2024)
  - More stable in containers vs FastDDS
  - Lower memory usage with large data
- **Why not FastDDS**: Higher peak throughput but more memory, less stable on embedded
- **Configuration**: Shared memory transport enabled (host networking + IPC host)
- **Tuning**: Custom cyclonedds.xml for image transport optimization

**2024 Benchmarks**: Cyclone DDS 85 MB/s vs FastDDS 78 MB/s on embedded, better latency (1.4ms vs 1.2ms negligible for robotics)

---

## 6. Home Automation Integration

### 6.1 Home Assistant
**Protocol**: MQTT-over-WebSocket (primary), MQTT (fallback), REST API (rare)
- **Why MQTT-over-WebSocket**:
  - Combines WebSocket low latency (1.2ms) with MQTT reliability/QoS
  - Bi-directional real-time communication
  - Better for edge devices than pure WebSocket
- **Why not pure MQTT**: WebSocket slightly lower latency for commands
- **Why not pure WebSocket**: MQTT better reliability, QoS, lightweight
- **Use Cases**:
  - WebSocket path: Real-time commands (climate control, urgent actions)
  - MQTT: State updates, sensor data, non-urgent messages
- **Security**: TLS encryption, token authentication

### 6.2 Location Detection
**Methods** (fusion):
1. Wi-Fi network presence
2. Bluetooth LE beacons
3. Geofencing (GPS-based)
- **Logic**: 2/3 methods must agree for "at home" state

### 6.3 Device Control
- Air conditioner control via MQTT
- State feedback and confirmation
- Conditional execution (only if "at home")

---

## 7. Behavior Orchestration

### 7.1 Behavior Trees
**Technology**: BehaviorTree.CPP v4
- **Version**: 4.6.2+ (ROS 2 Humble native)
- **Features**:
  - Asynchronous actions (non-blocking)
  - Reactive behaviors
  - Concurrent action execution
- **Why over FlexBE**: Faster execution, C++ performance, simpler for autonomous tasks

### 7.2 Main Behaviors
1. **Voice Interaction Loop**: Wake → ASR → NLU → Action → TTS
2. **Person Following**: Detect → Track → Navigate → Maintain distance
3. **Home Control**: Intent → Validate location → Execute → Confirm
4. **Greeting**: Face detection → ReID → Greeting protocol

---

## 8. Monitoring & DevOps

### 8.1 ROS-Specific Visualization
**Technology**: Foxglove Studio
- **Purpose**: ROS debugging, robot state visualization, bag file playback
- **Features**:
  - Native ROS 2 support (Foxglove Bridge - C++ high performance)
  - Multi-modal visualization (3D scenes, robot model, images, logs, plots)
  - Low overhead WebSocket connection
  - MCAP format support
- **Why over RViz**: Better performance, web-based, richer visualization
- **Use Case**: Development, debugging, real-time robot state inspection
- **Performance**: C++ bridge designed for high performance, low overhead

### 8.2 System-Level Metrics
**Technology**: Prometheus + Grafana + Isaac ROS Jetson Stats
- **Metrics Collected**:
  - CPU/GPU utilization, frequency
  - Memory usage (RAM, VRAM)
  - Temperature (CPU, GPU, thermal zones)
  - Power consumption
  - Battery level
- **Jetson-Specific**: Isaac ROS Jetson Stats wraps jetson_stats, publishes diagnostics
- **Alerts**: Overheating (>80°C), low battery (<20%), high CPU (>90%)
- **Integration**: Prometheus scrapes ROS 2 metrics + Jetson Stats
- **Dashboards**: Pre-configured Grafana dashboards for robot monitoring

**Tool Responsibilities**:
- **Foxglove**: ROS topics, robot state, debugging
- **Prometheus/Grafana**: Hardware metrics, alerts, long-term trends
- **Isaac Jetson Stats**: Jetson hardware-specific monitoring

**Rationale**: Complementary tools, each optimized for different monitoring aspects

### 8.3 Data Logging
**Technology**: rosbag2 (MCAP format)
- **Topics**: Critical sensors, detections, behaviors
- **Playback**: Compatible with Foxglove
- **Storage**: Circular buffer for last N hours

### 8.4 Log Aggregation
**Technology**: Loki (optional)
- **Integration**: With Grafana
- **Use Case**: Centralized container logs

---

## 9. Docker Architecture

### 9.1 Container Strategy
```
pipi-robot/
├── docker-compose.yml
├── containers/
│   ├── base-ros2/          # ROS 2 Humble + Cyclone DDS
│   ├── isaac-ros/          # Isaac ROS packages
│   ├── voice-wake/         # openWakeWord
│   ├── voice-asr/          # WhisperTRT
│   ├── voice-tts/          # Piper
│   ├── llm-local/          # TensorRT-LLM + Qwen2.5
│   ├── perception/         # YOLO11 + BoT-SORT
│   ├── depth/              # Isaac ROS ESS
│   ├── slam/               # RTABMap
│   ├── navigation/         # Nav2 + MPPI
│   ├── behavior/           # BehaviorTree.CPP
│   ├── home-assistant/     # HA integration
│   └── monitoring/         # Foxglove + Prometheus
```

### 9.2 Resource Allocation
- **GPU**: Shared among perception, depth, LLM (managed by NVIDIA runtime)
- **CPU**: Voice (wake/TTS), SLAM, navigation
- **DLA**: Reserved for future Bi3D depth segmentation
- **Memory**: 8GB total, ~2GB for system, 6GB for containers

---

## 10. Performance Targets & Benchmarks

### 10.1 Voice Pipeline
- Wake word accuracy: ≥90% (target: 95%)
- ASR latency: <500ms
- TTS latency: <700ms
- Local LLM response: <2s (simple queries)

### 10.2 Vision & Perception
- Detection FPS: ≥30 @ 640x640
- Depth FPS: ≥40 @ 576p
- Tracking MOTA: ≥75%
- Person following distance: 1.5-2.0m ± 0.2m

### 10.3 Navigation
- Emergency stop latency: <120ms
- Path planning: <100ms
- Lost person recovery: <3s

### 10.4 Home Automation
- Command to device response: <5s
- Location detection accuracy: ≥95%

### 10.5 System
- Container startup: <30s (all services)
- CPU usage (idle): <30%
- GPU usage (active): <80%
- Temperature: <75°C sustained

---

## 11. Implementation Phases

### Phase 1: Foundation (Weeks 1-2)
- Jetson setup with JetPack 6.x
- Docker Compose environment with Cyclone DDS
- Base ROS 2 Humble + Isaac ROS containers
- Foxglove Studio development environment

### Phase 2: Voice Stack (Weeks 3-4)
- openWakeWord with "hey pipi" model
- WhisperTRT ASR integration
- Piper TTS deployment
- TensorRT-LLM + Qwen2.5-3B setup
- Voice behavior tree

### Phase 3: Vision & Depth (Weeks 5-6)
- IMX219 stereo calibration
- Isaac ROS ESS depth estimation
- YOLO11 + TensorRT detection
- BoT-SORT + OSNet tracking
- LiDAR driver integration

### Phase 4: SLAM & Navigation (Weeks 7-8)
- RTABMap stereo + LiDAR SLAM
- robot_localization EKF fusion
- Nav2 + MPPI controller for mecanum
- Costmap tuning (LiDAR + depth)
- Person-following behavior

### Phase 5: Home Integration (Week 9)
- Home Assistant + MQTT broker
- "At home" detection (Wi-Fi/BLE/Geofence)
- Device control behaviors
- Home automation loop testing

### Phase 6: Integration & Testing (Weeks 10-11)
- Full BehaviorTree.CPP orchestration
- Prometheus + Grafana dashboards
- Safety features (emergency stop)
- Indoor/outdoor scenario testing
- Resource optimization

### Phase 7: Validation (Week 12)
- Acceptance criteria validation
- Performance benchmarking
- Stress testing (extended operation)
- Documentation completion

---

## 12. Risk Mitigation

### 12.1 Technical Risks
1. **GPU Memory Constraints**
   - Mitigation: Aggressive quantization (INT4), model size selection
   - Fallback: Reduce depth resolution, disable non-critical vision features

2. **Real-time Performance**
   - Mitigation: Container CPU/GPU affinity, priority scheduling
   - Monitoring: Continuous latency tracking via Prometheus

3. **Sensor Calibration**
   - Mitigation: Automated calibration tools, validation datasets
   - Testing: Multi-environment calibration verification

4. **Network Reliability (MQTT)**
   - Mitigation: QoS levels, message persistence, local buffering
   - Fallback: Graceful degradation without home control

### 12.2 Integration Risks
1. **Container Communication Overhead**
   - Mitigation: Host networking, shared memory, NITROS acceleration
   - Benchmark: Measure inter-container latency

2. **Behavior Tree Complexity**
   - Mitigation: Modular design, extensive unit tests
   - Tools: Groot2 for visual debugging

---

## 13. Future Scalability

### 13.1 Hardware Migration
- **Jetson Orin NX**: Drop-in upgrade for 2x performance
- **Jetson AGX Orin**: For advanced features (multiple cameras, higher resolution)

### 13.2 Feature Extensions
1. Depth segmentation (Isaac ROS Bi3D on DLA)
2. Multiple person tracking
3. Gesture recognition
4. Advanced NLP with larger models (7B+)
5. Outdoor GPS navigation

### 13.3 Model Updates
- TensorRT model zoo for quick swaps
- OTA updates via Docker Compose pull
- A/B testing framework for model comparison

---

## 14. References & Resources

### Documentation
- [NVIDIA Jetson AI Lab](https://www.jetson-ai-lab.com/)
- [Isaac ROS Documentation](https://nvidia-isaac-ros.github.io/)
- [Nav2 Documentation](https://docs.nav2.org/)
- [BehaviorTree.CPP](https://www.behaviortree.dev/)

### Key Repositories
- [jetson-containers](https://github.com/dusty-nv/jetson-containers)
- [WhisperTRT](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [Isaac ROS](https://github.com/NVIDIA-ISAAC-ROS)
- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics)

### Benchmarks
- [Jetson Benchmarks](https://developer.nvidia.com/embedded/jetson-benchmarks)
- [TensorRT-LLM Performance](https://nvidia.github.io/TensorRT-LLM/performance/)
- [MOT Challenge](https://motchallenge.net/) (BoT-SORT validation)

---

## Appendix A: Hardware Bill of Materials

### Compute
- NVIDIA Jetson Orin Nano Super Developer Kit

### Sensors
- 2x IMX219 Camera Modules (stereo pair)
- 1x LiDAR (model TBD based on range requirements)
- 1x IMU (6-9 DOF)
- 1x Microphone array (for wake word + ASR)
- 1x Speaker (for TTS output)

### Actuators
- Mecanum wheel base (4-wheel omnidirectional)
- Motor controllers (compatible with ros2_control)

### Connectivity
- Wi-Fi module (for Home Assistant + internet)
- Bluetooth LE (for proximity detection)
- Optional: GPS module (for outdoor navigation)

### Power
- Battery pack (capacity TBD based on runtime requirements)
- Power management board (with monitoring)

---

## Appendix B: Software Licenses

All selected technologies use permissive open-source licenses:
- ROS 2 Humble: Apache 2.0
- Isaac ROS: Apache 2.0
- YOLO11: AGPL-3.0 (commercial license available)
- TensorRT-LLM: Apache 2.0
- Qwen2.5: Apache 2.0
- BehaviorTree.CPP: MIT
- openWakeWord: Apache 2.0
- Piper: MIT

**Note**: Review Ultralytics YOLO11 licensing for commercial use.

---

**Document Version**: 1.0
**Last Updated**: 2025-10-05
**Author**: pipi Development Team
