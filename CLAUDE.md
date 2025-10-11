ALWAY REMEMBER:
  - WORKFLOW: PLAN -> TODO-LIST -> IMPLEMENT -> REVIEW -> VERIFY
  - REVIEW THE PLAN BEFORE EXECUTING
  - WRITE DOCS IN docs/ DIR
  - OPTIMIZE FOR TOKENS, NO VERBASE OUTPUTS
  - READ docs/ DIR and README.md FOR BACKGROUND KNOWLEDGE

# Project-Specific Instructions for pipi Robot

## Naming Conventions
- **Docker Service Names**: Always prefix with `pp-` (e.g., `pp-voice-wake`, `pp-perception-detector`)
- **ROS 2 Packages**: Always prefix with `pipi_` (e.g., `pipi_voice_wake`, `pipi_perception_detector`)
  - Format: `pipi_<subsystem>_<function>` or `pipi_<function>`
  - Standard suffixes: `_msgs`, `_description`, `_driver`, `_bringup`
- **Documentation Files**: Use prefixes in `docs/` directory:
  - `spec-*`: Specifications (PRD, tech stack, roadmap)
  - `arch-*`: Architecture docs (orchestration, optimization, migration, structure)
  - `ui-*`: UI/UX related docs
  - `code-*`: Code-specific guides

## Architecture Principles
- 性能优先：Jetson Orin Nano Super 内存和 GPU 资源有限
- 实时性要求：视觉跟踪需要 30+ FPS，语音响应需要 <1s
- 使用 2025 年最新研究和基准测试数据进行优化决策
- **Single Responsibility**: One package = one purpose, one container = one service
- **KISS**: Flat package structure at root level (no `ros2_ws/` or `containers/` nesting), clear dependencies
- **No Circular Dependencies**: Layered dependency graph (msgs → drivers → nodes → bringup)

## Current Tech Stack (2025 Optimized)
- **Vision**: YOLO11n INT8 (50 FPS), ByteTrack (35+ FPS), OSNet-x0.25
- **SLAM**: Isaac ROS cuVSLAM (GPU, 250 FPS) + KISS-ICP (CPU, 40+ Hz)
- **Voice**: Qwen2.5-0.5B (local) + DeepSeek (remote), Kokoro-82M TTS
- **Nav**: Nav2 MPPI 2025 optimized, Cyclone DDS
- **GPU Budget**: 7.7GB / 8GB (all models coexist)

## Project Structure
- **Flat Structure**: All packages at root level (`pipi_*/`), 24 ROS packages total
- **100% Self-Contained**: Each package has code + Dockerfile + config (including cyclonedds.xml)
- **No Shared Config**: Zero shared dependencies - every package is independent
- **Package Configs**: `pipi_*/config/` - All configs including DDS settings
- **Models**: `models/` - ML models (gitignored, downloaded separately)
- **Build Artifacts**: `build/`, `install/`, `log/` at root (gitignored)
- **Dependency Layers**:
  - Layer 0: `pipi_msgs` (no deps)
  - Layer 1: `pipi_*_driver`, `pipi_description` (depend on msgs)
  - Layer 2: Core nodes (depend on msgs + drivers)
  - Layer 3: High-level nodes (depend on lower layers)
  - Layer 4: `pipi_bringup` (depends on all)

## Package Management & Mirrors (China Optimization)
**IMPORTANT**: Always use Tsinghua mirror sources for faster downloads in China

### pip (Python packages)
```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple <package>
# Or configure globally:
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

### apt (Ubuntu/Debian packages)
```bash
# In Dockerfiles, add before apt-get update:
RUN sed -i 's@//.*archive.ubuntu.com@//mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list && \
    sed -i 's@//.*security.ubuntu.com@//mirrors.tuna.tsinghua.edu.cn@g' /etc/apt/sources.list
```

### ROS 2 packages
```bash
# In Dockerfiles, add ROS 2 Tsinghua mirror:
RUN echo "deb https://mirrors.tuna.tsinghua.edu.cn/ros2/ubuntu $(lsb_release -cs) main" > /etc/apt/sources.list.d/ros2.list
```

### rosdep
```bash
# In Dockerfiles or scripts:
RUN echo "yaml https://mirrors.tuna.tsinghua.edu.cn/rosdistro/rosdep/osx-homebrew.yaml osx" > /etc/ros/rosdep/sources.list.d/20-default.list && \
    rosdep init || true && \
    rosdep update --rosdistro=${ROS_DISTRO}
```

## Documentation
If you need help or detailed information about the project:
- View the documentation in `docs/` directory
- `README.md` for project overview and quick start
- `docs/spec-*` for specifications and technical details
- `docs/arch-*` for architecture and implementation guides
- `docs/arch-project-structure.md` for detailed project organization
- `.env.example` for all configuration options
