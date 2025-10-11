# pipi Robot - Project Structure & Organization

**Last Updated**: 2025-10-11
**Principles**: Single Responsibility, KISS, ROS 2 Best Practices, Flat Structure

---

## Table of Contents
1. [Design Principles](#design-principles)
2. [Project Hierarchy](#project-hierarchy)
3. [Package Structure](#package-structure)
4. [Package Naming Conventions](#package-naming-conventions)
5. [Dependency Graph](#dependency-graph)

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
- Flat package structure at root level (no `ros2_ws/` or `containers/` nesting)
- Each package contains its own Dockerfile
- Clear naming: `pipi_<function>` for all packages
- Single source of truth: package directory contains code + Docker + config

### 4. Docker Best Practices 2025
- Multi-stage builds for smaller images
- Build args for flexibility (`ARG ROS_DISTRO=humble`)
- Layer caching optimization (frequently changed files at end)
- Host network mode for ROS 2 DDS discovery

---

## Project Hierarchy

```
pipi/
├── docker-compose.yml              # Orchestration: 35 services
├── .env.example                    # Configuration template
├── Dockerfile.template             # Multi-stage template for new packages
├── CLAUDE.md                       # AI agent project rules
├── CHANGELOG.md                    # Version history
├── README.md                       # User documentation
│
├── docs/                           # Documentation (organized by prefix)
│   ├── spec-*.md                   # Specifications (PRD, tech stack, roadmap)
│   ├── arch-*.md                   # Architecture (orchestration, optimization, structure)
│   └── features/                   # Feature-specific docs
│
├── pipi_msgs/                      # [MSGS] Custom messages/services/actions (NO deps)
│   ├── msg/, srv/, action/
│   ├── package.xml
│   └── CMakeLists.txt
│
├── pipi_description/               # [DESCRIPTION] URDF, meshes, TF
│   ├── urdf/, meshes/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_voice_wake/                # [NODE] Wake word detection
│   ├── src/, launch/
│   ├── config/
│   │   ├── cyclonedds.xml          # Each package has DDS config
│   │   └── wake_word/              # Package-specific config
│   ├── package.xml
│   ├── Dockerfile
│   └── entrypoint.sh*
│
├── pipi_voice_asr/                 # [NODE] ASR (WhisperTRT)
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_voice_tts/                 # [NODE] TTS (Kokoro-82M)
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_llm_local/                 # [NODE] Local LLM (Qwen2.5-0.5B)
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_llm_router/                # [NODE] NLU routing (local/remote)
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_perception_detector/       # [NODE] YOLO11n INT8 detection
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_perception_tracker/        # [NODE] ByteTrack tracking
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_perception_reid/           # [NODE] OSNet-x0.25 ReID
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_depth/                     # [NODE] Isaac ROS ESS depth
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_slam_visual/               # [NODE] Isaac ROS cuVSLAM
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_slam_lidar/                # [NODE] KISS-ICP LiDAR odometry
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_localization/              # [NODE] robot_localization EKF fusion
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_navigation/                # [NODE] Nav2 integration + MPPI
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_control/                   # [HARDWARE_INTERFACE] Mecanum drive controller
│   ├── src/, include/, launch/, config/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_behavior/                  # [NODE] BehaviorTree.CPP orchestrator
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_home_bridge/               # [NODE] Home Assistant MQTT bridge
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_location/                  # [NODE] Wi-Fi/BLE/Geofence detector
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_camera_driver/             # [DRIVER] IMX219 stereo cameras
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_lidar_driver/              # [DRIVER] LiDAR interface
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_imu_driver/                # [DRIVER] IMU sensor
│   ├── src/, launch/
│   ├── package.xml
│   └── Dockerfile
│
├── pipi_bringup/                   # [BRINGUP] Launch files (depends on ALL)
│   ├── launch/
│   ├── package.xml
│   ├── config/
│   │   ├── cyclonedds.xml
│   │   └── rosbag/
│   └── Dockerfile
│
├── monitoring/                     # Monitoring stack (ROS metrics + Prometheus + Grafana)
│   ├── src/
│   ├── Dockerfile
│   └── config/
│       ├── cyclonedds.xml          # Each package has its own DDS config
│       ├── prometheus/
│       │   └── prometheus.yml
│       └── grafana/
│           └── dashboards/
│
├── models/                         # ML models (downloaded, not in git)
│   ├── wake_word/
│   │   └── hey_pipi.onnx           # openWakeWord model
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
│   └── .gitkeep
│
├── bags/                           # ROS 2 bag recordings
│   └── .gitkeep
│
├── scripts/                        # Utility scripts
│   ├── benchmark.sh
│   ├── download_models.sh
│   └── setup_jetson.sh
│
├── build/                          # colcon build artifacts (gitignored)
├── install/                        # colcon install space (gitignored)
└── log/                            # colcon logs (gitignored)
```

---

## Package Structure

### Flat Structure Benefits

**Single Source of Truth**: Everything related to a package lives in one directory
```
pipi_voice_wake/
├── src/                    # Source code
├── launch/                 # Launch files
├── config/                 # All package configs
│   ├── cyclonedds.xml      # DDS configuration
│   └── wake_word/          # Service-specific config
├── package.xml             # ROS 2 package manifest
├── CMakeLists.txt          # Build configuration
├── Dockerfile              # Docker build for this service
└── entrypoint.sh          # Docker entrypoint (optional)
```

### Package Types & Responsibilities

| Type | Example | Purpose | Dependencies |
|------|---------|---------|--------------|
| **MSGS** | `pipi_msgs` | Custom messages/services/actions | NONE (base layer) |
| **DESCRIPTION** | `pipi_description` | URDF, meshes, TF | `pipi_msgs` |
| **DRIVER** | `pipi_camera_driver` | Hardware abstraction | `pipi_msgs` |
| **HARDWARE_INTERFACE** | `pipi_control` | ros2_control integration | `pipi_msgs`, `hardware_interface` |
| **NODE** | `pipi_perception_detector` | Core functionality | `pipi_msgs`, maybe `pipi_*_driver` |
| **BRINGUP** | `pipi_bringup` | Launch files | ALL packages |

### Flat Structure vs Nested

**✅ CORRECT** (Current flat + self-contained structure):
```
pipi/
├── pipi_msgs/
├── pipi_voice_wake/
│   ├── src/, launch/
│   ├── config/cyclonedds.xml
│   ├── package.xml
│   └── Dockerfile
└── docker-compose.yml
```

**❌ OLD** (Nested with shared config):
```
pipi/
├── ros2_ws/src/
│   └── pipi_voice_wake/
├── containers/voice-wake/Dockerfile
└── config/ros2/cyclonedds.xml    # Shared dependency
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

## Package Naming Conventions

### Standard Format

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

### Docker Service Names

**Format**: `pp-<service-name>` (note: hyphen-separated, NOT underscore)

**Mapping**:
- Package: `pipi_voice_wake` → Service: `pp-voice-wake`
- Package: `pipi_perception_detector` → Service: `pp-perception-detector`
- Package: `pipi_llm_local` → Service: `pp-llm-local`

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

## Dockerfile Template

Each package can use the multi-stage template at root:

```dockerfile
# Stage 1: Base
ARG ROS_DISTRO=humble
FROM dustynv/ros:${ROS_DISTRO}-desktop-l4t-r36.2.0 AS base

# Configure Tsinghua mirrors (China optimization)
RUN sed -i 's@//.*archive.ubuntu.com@//mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list

# Stage 2: Dependencies
FROM base AS dependencies
COPY requirements.txt* /tmp/
RUN if [ -f /tmp/requirements.txt ]; then pip3 install -r /tmp/requirements.txt; fi

# Stage 3: Build
FROM dependencies AS builder
RUN mkdir -p /workspace/src
COPY pipi_msgs /workspace/src/pipi_msgs
COPY . /workspace/src/PACKAGE_NAME

# Build
RUN . /opt/ros/${ROS_DISTRO}/setup.sh && \
    colcon build --packages-select PACKAGE_NAME

# Stage 4: Runtime
FROM base AS runtime
COPY --from=builder /workspace/install /workspace/install
RUN echo "source /workspace/install/setup.bash" >> ~/.bashrc

CMD ["ros2", "launch", "PACKAGE_NAME", "PACKAGE_NAME.launch.py"]
```

---

## Docker Compose Integration

Services reference package directories directly:

```yaml
voice-wake:
  build: ./pipi_voice_wake        # Build from package directory
  container_name: pp-voice-wake    # Container naming: pp-<service>
  volumes:
    - .:/workspace:rw              # Entire project as workspace
    - ./pipi_voice_wake/config/wake_word:/config:ro  # Package-specific config
```

---

## Building and Running

### Build all packages (ROS 2)
```bash
cd /path/to/pipi
colcon build
```

### Build specific package
```bash
colcon build --packages-select pipi_voice_wake
```

### Build all Docker containers
```bash
docker-compose build
```

### Run all services
```bash
docker-compose up -d
```

### Run specific service
```bash
docker-compose up -d voice-wake
```

---

## Best Practices Summary

### ROS 2 Packages
1. ✅ One package = one purpose
2. ✅ Flat structure at root (no nesting)
3. ✅ Prefix all packages with `pipi_`
4. ✅ Separate msgs package (no deps)
5. ✅ Bringup package depends on all
6. ✅ No circular dependencies
7. ✅ Use standard suffixes (`_msgs`, `_driver`, `_bringup`)

### Docker Containers
1. ✅ Multi-stage builds (base → deps → builder → runtime)
2. ✅ One Dockerfile per package
3. ✅ Build args for flexibility (`ARG ROS_DISTRO`)
4. ✅ Frequently changed files at end (cache optimization)
5. ✅ Host network mode for ROS 2 DDS
6. ✅ Config files as read-only volumes
7. ✅ All containers prefixed with `pp-`

### File Organization
1. ✅ Each package is **100% self-contained** (code + config + Docker)
2. ✅ **No shared config directory** - everything in packages
3. ✅ Every package has its own `cyclonedds.xml` (can tune per-service)
4. ✅ ML models in `models/` (gitignored)
5. ✅ Documentation with prefixes (`spec-`, `arch-`)
6. ✅ Scripts in `scripts/`
7. ✅ Build artifacts (`build/`, `install/`, `log/`) gitignored

---

## References

- [ROS 2 Package Organization Best Practices](https://roboticsbackend.com/package-organization-for-a-ros-stack-best-practices/)
- [Docker and ROS 2 Updated Guide](https://roboticseabass.com/2023/07/09/updated-guide-docker-and-ros2/)
- [ROS 2 Design Patterns](https://osrf.github.io/ros2multirobotbook/ros2_design_patterns.html)
- [Docker Best Practices 2025](https://thinksys.com/devops/docker-best-practices/)
- [ROS 2 Developer Guide](https://docs.ros.org/en/rolling/The-ROS2-Project/Contributing/Developer-Guide.html)

---

**Version**: 2.0.0
**Last Updated**: 2025-10-11
**Status**: Flat Structure Implemented ✅
