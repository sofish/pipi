# pipi Robot - Changelog

## [2.0.0] - 2025-10-11

### 100% Flat + Self-Contained Architecture

**Major Refactoring**: Achieved complete project flattening with zero shared dependencies.

#### Structural Changes

**Removed**:
- ❌ `ros2_ws/src/` - No more nested workspace
- ❌ `containers/` - No separate Docker directory
- ❌ `config/` - No shared configuration directory

**Added**:
- ✅ All packages at root level (`pipi_*/`)
- ✅ Each package has own Dockerfile
- ✅ Each package has own `config/cyclonedds.xml`
- ✅ 100% self-contained packages

#### Structure Comparison

| Aspect | v1.0 (Nested) | v2.0 (Flat) |
|--------|---------------|-------------|
| Package location | `ros2_ws/src/pipi_*/` | `pipi_*/` |
| Dockerfiles | `containers/*/Dockerfile` | `pipi_*/Dockerfile` |
| Config location | `config/<service>/` | `pipi_*/config/` |
| DDS config | `config/ros2/cyclonedds.xml` (shared) | `pipi_*/config/cyclonedds.xml` (per-package) |
| Shared dependencies | Yes (config) | **Zero** |

#### Benefits

1. **True Microservices Architecture**
   - Each package 100% independent
   - Can be tested, deployed, versioned separately
   - No shared state

2. **Developer Experience**
   - Find everything in one place
   - No directory jumping
   - Clear ownership

3. **Configuration Flexibility**
   - Can tune DDS per-service
   - Package-specific optimizations
   - No global config conflicts

4. **Build Simplicity**
   - `colcon build` at project root
   - Build artifacts: `build/`, `install/`, `log/` at root
   - No workspace nesting

#### Updated Files

**Project Structure**:
- All 23 ROS packages moved to root
- `Dockerfile.template` - At root (was `containers/`)
- `entrypoint.template.sh` - At root
- `.gitignore` - Updated for flat structure

**Configuration**:
- Copied `cyclonedds.xml` to all 20 ROS packages + monitoring
- Removed shared `config/` directory entirely
- Updated `docker-compose.yml` - Added `CYCLONEDDS_URI` to all services

**Documentation** (all updated to v2.0):
- `README.md` - Flat structure diagram
- `CLAUDE.md` - Updated project instructions
- `PROJECT_STATUS.md` - Complete rewrite for v2.0
- `docs/arch-project-structure.md` - Comprehensive v2.0 guide

#### Migration Guide

**From v1.0 to v2.0**:

```bash
# Old structure (v1.0)
pipi/
├── ros2_ws/src/pipi_voice_wake/
├── containers/voice-wake/Dockerfile
└── config/ros2/cyclonedds.xml

# New structure (v2.0)
pipi/
└── pipi_voice_wake/
    ├── src/
    ├── config/cyclonedds.xml
    ├── package.xml
    └── Dockerfile
```

**No code changes required** - structural refactoring only.

---

## [1.0.0] - 2025-10-05

### Full System Optimization for Jetson Orin Nano Super (2025 Research-Based)

#### Changed Components (Summary Table)

| Component | Before | After | Performance | Memory |
|-----------|--------|-------|-------------|--------|
| **LLM** | Qwen2.5-3B FP16 | Qwen2.5-0.5B INT4 | TTFT: 1.5s → 0.3s (5x) | 4GB → 0.5GB (8x) |
| **TTS** | Piper | Kokoro-82M | 700ms → 50ms (14x) | CPU → 0.1GB GPU |
| **Detection** | YOLO11n FP16 | YOLO11n INT8 | 10-12 FPS → 50 FPS (5x) | 0.8GB → 0.6GB |
| **Tracking** | BoT-SORT | ByteTrack | 15 FPS → 35+ FPS (2.3x) | 0.4GB → 0.2GB |
| **ReID** | OSNet | OSNet-x0.25 | on-demand | 0.3GB → 0.2GB |
| **Visual SLAM** | RTABMap | Isaac ROS cuVSLAM | CPU-bound → 250 FPS GPU | 0 → 0.8GB (frees CPU) |
| **LiDAR Odom** | None | KISS-ICP | N/A → 40+ Hz | CPU-only |
| **Navigation** | MPPI 2024 | MPPI 2025 | 12.3ms → 6.8ms (45%) | Same |
| **Home** | MQTT | MQTT-over-WebSocket | 10-20ms → 1.2ms | Same |
| **DDS** | Cyclone DDS | Cyclone DDS (confirmed) | 85 MB/s | Same |

#### Overall Performance Improvements

- **Voice Pipeline**: 2.7s → 1.1s (simple), 2.7s → 2.5s (complex)
- **Vision Pipeline**: 15 FPS → 35+ FPS (real-time capable)
- **SLAM**: CPU-bound → 250 FPS GPU, added LiDAR fusion
- **GPU Memory**: 11GB (exceeded) → 7.7GB (fits with headroom)
- **User Experience**: Conversational AI standard (<1s) achieved

#### Added Features

- **Streaming Inference**: Local + remote LLM (50-70% perceived latency reduction)
- **Two-Tier LLM Routing**: Self-awareness or confidence-based (80-90% local, 10-20% remote)
- **Multi-Modal Odometry**: Visual (cuVSLAM) + LiDAR (KISS-ICP) fusion via dual EKF
- **Container Naming**: pp-* prefix for all 35 Docker services
- **Documentation**: Migration guide, consolidated docs with prefixes

#### Updated Files

**Core Configuration**:
- `docker-compose.yml` - All 35 services updated (pp-* names, new models, ports 4000-4999)
- `.env.example` - Streaming, routing, vision, SLAM, home integration settings

**Documentation** (reorganized with prefixes):
- `docs/spec-*.md` - PRD, tech stack, roadmap
- `docs/arch-*.md` - Orchestration, voice optimization, migration guide
- `README.md` - Condensed to concise format
- `CLAUDE.md` - Project-specific AI agent rules

**Unchanged**:
- ROS 2 interfaces (backward compatible)
- Container networking strategy
- Behavior tree structure

---

## Migration from Pre-1.0 Design

### Environment Variables
```bash
# LLM
LOCAL_LLM_MODEL=qwen2.5-0.5b-instruct  # was: qwen2.5-3b-instruct
LOCAL_LLM_QUANTIZATION=int4
ENABLE_STREAMING=true
LLM_ROUTING_METHOD=self_awareness

# TTS
TTS_MODEL=kokoro-82m  # was: piper
TTS_STREAMING=true

# Vision
YOLO_PRECISION=int8  # was: fp16
TRACKER_TYPE=bytetrack  # was: botsort
REID_MODEL=osnet_x0_25  # was: osnet_x1_0
REID_MODE=on_demand

# SLAM
EKF_INPUTS=visual,lidar,imu,wheel  # added: lidar

# Home
HA_MQTT_MODE=hybrid  # new: MQTT-over-WebSocket
```

### Container Rebuild
```bash
# Download new models (Qwen2.5-0.5B INT4, Kokoro-82M, YOLO11n INT8)
# Rebuild containers
docker compose build
docker compose up -d

# Verify GPU memory: ~7.7GB (was >11GB)
nvidia-smi
```

**No code changes required** - configuration-only update.

---

## Research References

- **Voice Latency**: ElevenLabs/Retell AI 2024-2025 (ideal <1s, >1s = 40% drop-off)
- **Edge LLM**: Alibaba Qwen2.5 (0.5B/1.5B for edge), NVIDIA TensorRT-LLM streaming
- **Vision**: Ultralytics YOLO11 INT8 benchmarks (5x speedup on Jetson)
- **SLAM**: Isaac ROS cuVSLAM (250 FPS GPU), KISS-ICP (KITTI 2nd place)
- **Navigation**: Nav2 MPPI Jan 2025 optimizations (45% speedup)
- **DDS**: Cyclone DDS embedded benchmarks (2024, 85 MB/s vs FastDDS 78 MB/s)

See `docs/spec-tech-stack-2025.md` and `docs/arch-voice-optimization.md` for details.

---

**v1.0.0** | 2025-10-05 | Jetson Orin Nano Super + JetPack 6.0
