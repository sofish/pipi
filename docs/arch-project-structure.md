# pipi Robot - Project Structure & Organization

**Last Updated**: 2025-10-05
**Principles**: Single Responsibility, KISS, ROS 2 Best Practices, Docker Multi-Stage Builds

---

## Table of Contents
1. [Design Principles](#design-principles)
2. [Project Hierarchy](#project-hierarchy)
3. [ROS 2 Workspace Structure](#ros-2-workspace-structure)
4. [Docker Container Organization](#docker-container-organization)
5. [Package Naming Conventions](#package-naming-conventions)
6. [Dependency Graph](#dependency-graph)

---

## Design Principles

### 1. Single Responsibility Principle (SRP)
**Definition**: "A module should be responsible to one, and only one, actor."

**Applied to pipi**:
- Each ROS 2 package has ONE clear purpose
- Each Docker container runs ONE primary service
- Changes in one package don't break others
- No circular dependencies

### 2. Separation of Concerns (SoC)
**Benefits**:
- **Substitution**: Replace camera driver without touching perception
- **Reuse**: Same perception code works on different robots
- **Independent Development**: Teams work on separate modules

### 3. KISS (Keep It Simple, Stupid)
**Applied**:
- Flat package structure in `ros2_ws/src/` (no nesting)
- One Dockerfile per service (not mega-Dockerfile)
- Clear naming: `pipi_<function>` for all packages
- Config files co-located with containers

### 4. Docker Best Practices 2025
- Multi-stage builds for smaller images
- Build args for flexibility (`ARG ROS_DISTRO=humble`)
- Layer caching optimization (frequently changed files at end)
- Host network mode for ROS 2 DDS discovery

---

## Project Hierarchy

```
pipi-robot/
├── docker-compose.yml              # Orchestration: 35 services
├── .env.example                    # Configuration template
├── CLAUDE.md                       # AI agent project rules
├── CHANGELOG.md                    # Version history
├── README.md                       # User documentation
│
├── docs/                           # Documentation (organized by prefix)
│   ├── spec-*.md                   # Specifications (PRD, tech stack, roadmap)
│   ├── arch-*.md                   # Architecture (orchestration, optimization, structure)
│   ├── ui-*.md                     # UI/UX documentation (future)
│   └── code-*.md                   # Code-specific guides (future)
│
├── ros2_ws/                        # ROS 2 Workspace (colcon build root)
│   ├── src/                        # Source packages (FLAT structure, no nesting)
│   │   ├── pipi_msgs/              # [MSGS] Custom messages/services/actions (NO deps)
│   │   ├── pipi_description/       # [DESCRIPTION] URDF, meshes, TF (deps: pipi_msgs)
│   │   │
│   │   ├── pipi_voice_wake/        # [NODE] Wake word detection
│   │   ├── pipi_voice_asr/         # [NODE] ASR (WhisperTRT)
│   │   ├── pipi_voice_tts/         # [NODE] TTS (Kokoro-82M)
│   │   ├── pipi_llm_local/         # [NODE] Local LLM (Qwen2.5-0.5B)
│   │   ├── pipi_llm_router/        # [NODE] NLU routing (local/remote)
│   │   │
│   │   ├── pipi_perception_detector/    # [NODE] YOLO11n INT8 detection
│   │   ├── pipi_perception_tracker/     # [NODE] ByteTrack tracking
│   │   ├── pipi_perception_reid/        # [NODE] OSNet-x0.25 ReID
│   │   ├── pipi_depth/                  # [NODE] Isaac ROS ESS depth
│   │   │
│   │   ├── pipi_slam_visual/       # [NODE] Isaac ROS cuVSLAM
│   │   ├── pipi_slam_lidar/        # [NODE] KISS-ICP LiDAR odometry
│   │   ├── pipi_localization/      # [NODE] robot_localization EKF fusion
│   │   │
│   │   ├── pipi_navigation/        # [NODE] Nav2 integration + MPPI
│   │   ├── pipi_control/           # [HARDWARE_INTERFACE] Mecanum drive controller
│   │   │
│   │   ├── pipi_behavior/          # [NODE] BehaviorTree.CPP orchestrator
│   │   │
│   │   ├── pipi_home_bridge/       # [NODE] Home Assistant MQTT bridge
│   │   ├── pipi_location/          # [NODE] Wi-Fi/BLE/Geofence detector
│   │   │
│   │   ├── pipi_camera_driver/     # [DRIVER] IMX219 stereo cameras
│   │   ├── pipi_lidar_driver/      # [DRIVER] LiDAR interface
│   │   ├── pipi_imu_driver/        # [DRIVER] IMU sensor
│   │   │
│   │   └── pipi_bringup/           # [BRINGUP] Launch files (depends on ALL)
│   │
│   ├── build/                      # Build artifacts (gitignored)
│   ├── install/                    # Install space (gitignored)
│   └── log/                        # Build logs (gitignored)
│
├── containers/                     # Docker multi-stage builds (1 per service)
│   ├── voice-wake/
│   │   ├── Dockerfile              # Multi-stage: base → deps → overlay
│   │   └── entrypoint.sh           # ROS 2 setup script
│   ├── voice-asr/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh
│   ├── llm-local/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh
│   ├── perception-detector/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh
│   ├── slam-visual/                # Isaac ROS image (pre-built)
│   ├── slam-lidar/
│   │   ├── Dockerfile
│   │   └── entrypoint.sh
│   └── ...                         # (15+ custom containers)
│
├── config/                         # Configuration files (per-service)
│   ├── ros2/
│   │   └── cyclonedds.xml          # DDS QoS settings
│   ├── nav2/
│   │   └── nav2_mppi_params.yaml   # Navigation parameters
│   ├── camera/
│   │   ├── stereo_camera.yaml      # Camera driver config
│   │   └── calibration/            # Calibration results
│   ├── behavior_trees/
│   │   ├── voice_interaction.xml
│   │   ├── person_following.xml
│   │   └── home_control.xml
│   ├── prometheus/
│   │   └── prometheus.yml
│   ├── grafana/
│   │   └── dashboards/
│   └── ...
│
├── models/                         # ML models (downloaded, not in git)
│   ├── wake_word/
│   │   └── hey_pipi.onnx           # openWakeWord model (ONNX or TFLite supported)
│   ├── qwen2.5/
│   │   └── qwen2.5-0.5b-instruct-int4/
│   ├── yolo11/
│   │   └── yolo11n_int8.engine
│   ├── tts/
│   │   └── kokoro-82m/
│   ├── whisper_trt/
│   │   └── base.en/
│   ├── osnet/
│   │   └── osnet_x0_25.pth
│   └── tracking/                   # ByteTrack models (if any)
│
├── maps/                           # SLAM maps (saved during runtime)
│   └── my_home_map.db
│
├── bags/                           # ROS 2 bag recordings
│   └── pipi_YYYYMMDD_HHMMSS/
│
└── scripts/                        # Utility scripts
    ├── benchmark.sh
    ├── download_models.sh
    └── setup_jetson.sh
```

---

## ROS 2 Workspace Structure

### Package Types & Responsibilities

| Type | Example | Purpose | Dependencies |
|------|---------|---------|--------------|
| **MSGS** | `pipi_msgs` | Custom messages/services/actions | NONE (base layer) |
| **DESCRIPTION** | `pipi_description` | URDF, meshes, TF | `pipi_msgs` |
| **DRIVER** | `pipi_camera_driver` | Hardware abstraction | `pipi_msgs` |
| **HARDWARE_INTERFACE** | `pipi_control` | ros2_control integration | `pipi_msgs`, `hardware_interface` |
| **NODE** | `pipi_perception_detector` | Core functionality | `pipi_msgs`, maybe `pipi_*_driver` |
| **BRINGUP** | `pipi_bringup` | Launch files | ALL packages |

### Naming Convention

**Format**: `pipi_<subsystem>_<function>` or `pipi_<function>`

**Examples**:
- `pipi_msgs` - Messages (no subsystem, shared by all)
- `pipi_voice_wake` - Voice subsystem, wake word function
- `pipi_perception_detector` - Perception subsystem, detection function
- `pipi_bringup` - Bringup (no subsystem, orchestration)

**Benefits**:
- Clear namespace separation (`pipi::` prefix in all code)
- Easy to identify robot-specific vs third-party packages
- Alphabetically groups related packages

### Flat Structure (No Nesting)

**✅ CORRECT**:
```
ros2_ws/src/
├── pipi_msgs/
├── pipi_voice_wake/
└── pipi_perception_detector/
```

**❌ WRONG** (ROS 2 doesn't support nesting):
```
ros2_ws/src/
└── pipi_robot/
    ├── pipi_msgs/
    └── pipi_voice_wake/
```

### Dependency Rules

1. **pipi_msgs** depends on NOTHING (only std_msgs, sensor_msgs, etc.)
2. **pipi_description** depends ONLY on `pipi_msgs`
3. **pipi_*_driver** depends ONLY on `pipi_msgs`
4. **pipi_*_node** can depend on `pipi_msgs` and drivers
5. **pipi_bringup** depends on EVERYTHING

**No Circular Dependencies**:
```
pipi_msgs (base)
  ↓
pipi_camera_driver
  ↓
pipi_perception_detector
  ↓
pipi_bringup (depends on all)
```

---

## Docker Container Organization

### Multi-Stage Build Pattern

**Dockerfile Structure** (3 stages):

```dockerfile
# ============================================================
# Stage 1: Base - ROS 2 + common dependencies
# ============================================================
ARG ROS_DISTRO=humble
FROM dustynv/ros:${ROS_DISTRO}-desktop-l4t-r36.2.0 AS base

ENV ROS_DISTRO=${ROS_DISTRO}
WORKDIR /workspace

# Install common dependencies
RUN apt-get update && apt-get install -y \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# ============================================================
# Stage 2: Dependencies - Underlay workspace
# ============================================================
FROM base AS dependencies

# Copy dependency files (changes infrequently)
COPY requirements.txt /tmp/
RUN pip3 install -r /tmp/requirements.txt

# Optional: Build underlay workspace from vcstool repos file
# COPY deps.repos /workspace/
# RUN vcs import src < deps.repos && \
#     rosdep install --from-paths src -y && \
#     colcon build

# ============================================================
# Stage 3: Overlay - Application code
# ============================================================
FROM dependencies AS overlay

# Copy source code (changes frequently - put at END for cache)
COPY ros2_ws/src/pipi_voice_wake /workspace/src/pipi_voice_wake

# Install package-specific dependencies
RUN apt-get update && \
    rosdep install --from-paths src --ignore-src -y && \
    rm -rf /var/lib/apt/lists/*

# Build the workspace
RUN . /opt/ros/${ROS_DISTRO}/setup.sh && \
    colcon build --packages-select pipi_voice_wake

# Setup entrypoint
COPY containers/voice-wake/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]

CMD ["ros2", "run", "pipi_voice_wake", "wake_word_node"]
```

### Container-to-Package Mapping

| Docker Service | ROS 2 Package | Container Dir |
|----------------|---------------|---------------|
| `pp-voice-wake` | `pipi_voice_wake` | `containers/voice-wake/` |
| `pp-voice-asr` | `pipi_voice_asr` | `containers/voice-asr/` |
| `pp-llm-local` | `pipi_llm_local` | `containers/llm-local/` |
| `pp-perception-detector` | `pipi_perception_detector` | `containers/perception-detector/` |
| `pp-camera-driver` | `pipi_camera_driver` | `containers/camera/` |
| ... | ... | ... |

**Note**: Some containers use pre-built images (Isaac ROS, Nav2) without custom Dockerfiles.

### Docker Compose Service Template

```yaml
service-name:
  build:
    context: .
    dockerfile: containers/service-name/Dockerfile
    args:
      ROS_DISTRO: humble
  container_name: pp-service-name
  runtime: nvidia  # GPU access
  network_mode: host  # ROS 2 DDS discovery
  ipc: host  # Shared memory transport
  restart: unless-stopped
  environment:
    - RMW_IMPLEMENTATION=rmw_cyclonedds_cpp
    - ROS_DOMAIN_ID=42
    - NVIDIA_VISIBLE_DEVICES=all
  volumes:
    - ./ros2_ws:/workspace:rw  # Dev mode: live code reload
    - ./config/service-name:/config:ro  # Config files
    - ./models:/models:ro  # ML models
  devices:
    - /dev/video0:/dev/video0  # Hardware access (if needed)
  command: ros2 run package_name node_name
```

---

## Package Naming Conventions

### Standard Suffixes

| Suffix | Purpose | Example |
|--------|---------|---------|
| `_msgs` | Messages/services/actions | `pipi_msgs` |
| `_description` | URDF, meshes | `pipi_description` |
| `_driver` | Hardware drivers | `pipi_camera_driver` |
| `_bringup` | Launch files | `pipi_bringup` |
| (none) | Functional nodes | `pipi_voice_wake`, `pipi_perception_detector` |

### Subsystem Prefixes

| Prefix | Subsystem | Packages |
|--------|-----------|----------|
| `pipi_voice_*` | Voice pipeline | `wake`, `asr`, `tts` |
| `pipi_llm_*` | LLM & NLU | `local`, `router` |
| `pipi_perception_*` | Vision | `detector`, `tracker`, `reid` |
| `pipi_slam_*` | SLAM | `visual`, `lidar` |
| `pipi_home_*` | Home automation | `bridge` |

---

## Dependency Graph

### Layer 0: Messages (No Dependencies)
```
pipi_msgs
```

### Layer 1: Description & Drivers (Depend on msgs only)
```
pipi_description → pipi_msgs
pipi_camera_driver → pipi_msgs
pipi_lidar_driver → pipi_msgs
pipi_imu_driver → pipi_msgs
```

### Layer 2: Core Nodes (Depend on msgs + drivers)
```
pipi_voice_wake → pipi_msgs
pipi_voice_asr → pipi_msgs
pipi_perception_detector → pipi_msgs, pipi_camera_driver
pipi_slam_visual → pipi_msgs, pipi_camera_driver
pipi_slam_lidar → pipi_msgs, pipi_lidar_driver
```

### Layer 3: High-Level Nodes (Depend on lower layers)
```
pipi_perception_tracker → pipi_msgs, pipi_perception_detector
pipi_localization → pipi_msgs, pipi_slam_visual, pipi_slam_lidar
pipi_navigation → pipi_msgs, pipi_localization
pipi_behavior → pipi_msgs, (all subsystems)
```

### Layer 4: Bringup (Depends on everything)
```
pipi_bringup → ALL packages
```

**Visualization**:
```
              pipi_bringup (Layer 4)
                    ↑
        ┌───────────┼───────────┐
        │           │           │
  pipi_behavior  pipi_navigation  ...  (Layer 3)
        ↑           ↑           ↑
        │           │           │
  pipi_tracker  pipi_localization  ...  (Layer 2)
        ↑           ↑           ↑
        │           │           │
  pipi_detector  pipi_slam_*  pipi_*_driver  (Layer 1)
        ↑           ↑           ↑
        └───────────┴───────────┘
              pipi_msgs (Layer 0)
```

---

## Best Practices Summary

### ROS 2 Packages
1. ✅ One package = one purpose
2. ✅ Flat structure in `src/` (no nesting)
3. ✅ Prefix all packages with `pipi_`
4. ✅ Separate msgs package (no deps)
5. ✅ Bringup package depends on all
6. ✅ No circular dependencies
7. ✅ Use standard suffixes (`_msgs`, `_driver`, `_bringup`)

### Docker Containers
1. ✅ Multi-stage builds (base → deps → overlay)
2. ✅ One container = one service
3. ✅ Build args for flexibility (`ARG ROS_DISTRO`)
4. ✅ Frequently changed files at end (cache optimization)
5. ✅ Host network mode for ROS 2 DDS
6. ✅ Config files as read-only volumes
7. ✅ All containers prefixed with `pp-`

### File Organization
1. ✅ Config files in `config/<service>/`
2. ✅ ML models in `models/` (gitignored)
3. ✅ Documentation with prefixes (`spec-`, `arch-`)
4. ✅ Scripts in `scripts/`
5. ✅ One Dockerfile per service in `containers/<service>/`

---

## Migration from Current State

### Current Issues
- `ros2_ws/` directory doesn't exist yet
- Only one sample container (`containers/voice-asr/`)
- No package structure defined

### Next Steps
1. Create `ros2_ws/src/` directory structure
2. Create package skeletons for all 24 packages
3. Create Dockerfiles for all 15 custom containers
4. Set up multi-stage build templates
5. Update `docker-compose.yml` to reference new packages

---

## References

- [ROS 2 Package Organization Best Practices](https://roboticsbackend.com/package-organization-for-a-ros-stack-best-practices/)
- [Docker and ROS 2 Updated Guide](https://roboticseabass.com/2023/07/09/updated-guide-docker-and-ros2/)
- [ROS 2 Design Patterns](https://osrf.github.io/ros2multirobotbook/ros2_design_patterns.html)
- [Docker Best Practices 2025](https://thinksys.com/devops/docker-best-practices/)
- [ROS 2 Developer Guide](https://docs.ros.org/en/rolling/The-ROS2-Project/Contributing/Developer-Guide.html)

---

**Version**: 1.0.0
**Last Updated**: 2025-10-05
**Status**: Design Complete - Ready for Implementation
