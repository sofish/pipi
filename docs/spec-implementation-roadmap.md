# pipi Robot - Detailed Implementation Roadmap

## Overview
This roadmap breaks down the 12-week implementation plan into actionable tasks with specific deliverables, validation criteria, and dependencies.

---

## Phase 1: Foundation (Weeks 1-2)

### Week 1: Jetson Setup & Base Infrastructure

#### Tasks
1. **Jetson Orin Nano Super Initial Setup**
   - Flash JetPack 6.x SDK to Jetson
   - Configure Ubuntu 22.04 with latest updates
   - Install NVIDIA Container Runtime
   - Verify GPU access: `sudo docker run --rm --runtime nvidia dustynv/l4t-base:r36.2.0 nvidia-smi`

   **Deliverable**: Working Jetson with verified GPU docker access
   **Validation**: nvidia-smi shows Orin GPU info inside container

2. **Docker & Docker Compose Setup**
   - Install Docker Engine (latest stable)
   - Install Docker Compose v2
   - Configure user permissions (add to docker group)
   - Set up docker daemon.json with runtime defaults

   **Deliverable**: `docker compose version` shows v2.x
   **Validation**: Can run compose files without sudo

3. **Base ROS 2 Environment**
   - Pull dustynv/ros:humble-desktop-l4t-r36.2.0 image
   - Install Cyclone DDS: `sudo apt install ros-humble-rmw-cyclonedds-cpp`
   - Create base workspace structure: `/workspace/src`
   - Configure .bashrc with ROS 2 environment

   **Deliverable**: Working ROS 2 Humble container
   **Validation**: `ros2 topic list` works in container

4. **Project Structure Setup**
   ```bash
   pipi-robot/
   ├── docker-compose.yml
   ├── .env.example
   ├── containers/           # Custom Dockerfiles
   ├── ros2_ws/src/          # ROS 2 packages
   ├── config/               # Configuration files
   ├── models/               # ML models
   ├── behavior_trees/       # BT XML files
   ├── maps/                 # SLAM maps
   ├── bags/                 # rosbag recordings
   └── docs/                 # Documentation
   ```

   **Deliverable**: Complete directory structure with READMEs
   **Validation**: Git repo initialized with .gitignore

### Week 2: Isaac ROS & Development Tools

5. **Isaac ROS Setup**
   - Clone Isaac ROS repos: isaac_ros_common, isaac_ros_image_pipeline
   - Build Isaac ROS base image
   - Install Isaac ROS ESS (depth estimation)
   - Install Isaac ROS stereo_image_proc

   **Deliverable**: Isaac ROS containers built and tagged
   **Validation**: `docker images | grep isaac_ros` shows images

6. **Foxglove Studio Setup**
   - Install Foxglove Studio on development machine
   - Deploy foxglove-bridge container
   - Configure default layout for robot development
   - Test connection with dummy ROS 2 nodes

   **Deliverable**: Foxglove connected to ROS 2 via WebSocket
   **Validation**: Can visualize /tf, /diagnostics in Foxglove

7. **Monitoring Stack Setup**
   - Deploy Prometheus container
   - Deploy Grafana with default dashboards
   - Create ROS 2 metrics exporter node
   - Configure basic system metrics (CPU, GPU, temp)

   **Deliverable**: Grafana dashboard showing Jetson metrics
   **Validation**: Can view GPU temperature, utilization in Grafana

8. **Git & Version Control**
   - Set up Git LFS for model files
   - Create .gitignore for logs, bags, build artifacts
   - Set up branching strategy (main, develop, feature/*)
   - Document commit message conventions

   **Deliverable**: Git repo with LFS configured
   **Validation**: Large files tracked by LFS, not git

---

## Phase 2: Voice Stack (Weeks 3-4)

### Week 3: Wake Word & ASR

9. **openWakeWord Container**
   - Create Dockerfile with openWakeWord dependencies
   - Train/download "hey pipi" wake word model
   - Create ROS 2 wrapper node (wake_word_node)
   - Implement audio input from microphone array

   **Deliverable**: Wake word detection publishing to `/wake_word/detected`
   **Validation**: >90% detection rate with <0.5 false positives/hour

10. **WhisperTRT Setup**
    - Pull NVIDIA WhisperTRT container
    - Download base.en model and convert to TensorRT
    - Create ROS 2 ASR node subscribing to audio after wake
    - Benchmark latency and accuracy

    **Deliverable**: ASR node publishing transcripts to `/voice/transcription`
    **Validation**: <500ms latency, >90% accuracy on test phrases

11. **Audio Pipeline Integration**
    - Set up audio routing: mic → wake word → ASR
    - Implement voice activity detection (VAD)
    - Create audio buffer for continuous listening
    - Add noise cancellation/echo cancellation

    **Deliverable**: End-to-end audio capture to text pipeline
    **Validation**: Can transcribe commands in noisy environment

12. **Voice Pipeline Testing**
    - Create test dataset of 100 commands
    - Measure end-to-end latency (wake to transcript)
    - Test in various acoustic environments
    - Tune wake word sensitivity

    **Deliverable**: Test report with performance metrics
    **Validation**: Meets acceptance criteria (≥90% accuracy)

### Week 4: TTS & LLM

13. **Piper TTS Container**
    - Create Piper Dockerfile with dependencies
    - Download high-quality voice model (e.g., en_US-lessac-medium)
    - Create ROS 2 TTS node
    - Implement audio playback via speaker

    **Deliverable**: TTS node converting text to speech
    **Validation**: <700ms latency, natural-sounding voice

14. **TensorRT-LLM Setup**
    - Build TensorRT-LLM from source for Jetson
    - Download Qwen2.5-3B-Instruct model
    - Quantize to INT4 AWQ (~3GB)
    - Create ROS 2 LLM inference node

    **Deliverable**: Local LLM inference with 4GB VRAM usage
    **Validation**: <2s response time for simple queries

15. **NLU Router Implementation**
    - Create intent classification logic
    - Implement local/remote routing (confidence threshold)
    - Integrate DeepSeek API client
    - Add fallback handling

    **Deliverable**: NLU router node with dual LLM support
    **Validation**: Routes correctly based on query complexity

16. **Voice Interaction Behavior Tree**
    - Create BehaviorTree XML for voice loop
    - Nodes: WakeWord → ASR → NLU → Action → TTS
    - Implement retry logic and error handling
    - Add conversation state management

    **Deliverable**: Complete voice interaction behavior tree
    **Validation**: Can execute voice commands end-to-end

---

## Phase 3: Vision & Depth (Weeks 5-6)

### Week 5: Stereo Cameras & Depth

17. **Camera Hardware Setup**
    - Mount IMX219 stereo cameras with 65mm baseline
    - Connect to Jetson CSI ports
    - Create camera driver launch file
    - Verify image capture at 30fps

    **Deliverable**: Stereo image stream at 640x480@30fps
    **Validation**: `ros2 topic hz /camera/left/image_raw` shows ~30Hz

18. **Stereo Calibration**
    - Print calibration checkerboard (7x9, 25mm squares)
    - Run Isaac ROS camera calibration
    - Collect 30+ image pairs from various angles
    - Generate calibration YAML files

    **Deliverable**: Calibrated stereo cameras (reproj error <0.5px)
    **Validation**: Rectified images show aligned epipolar lines

19. **Isaac ROS ESS Depth Estimation**
    - Configure ESS DNN model (light or standard)
    - Launch ESS disparity node
    - Subscribe to stereo images, publish disparity
    - Benchmark FPS and latency

    **Deliverable**: Depth estimation at ≥40fps @ 576p
    **Validation**: Clean depth maps in indoor/outdoor scenes

20. **Depth Visualization & Validation**
    - Create point cloud from disparity
    - Visualize in Foxglove 3D panel
    - Measure depth accuracy (ground truth comparison)
    - Tune ESS parameters for quality/speed

    **Deliverable**: Point cloud published to `/depth/points`
    **Validation**: <5% error at 1-5m range

### Week 6: Object Detection & Tracking

21. **YOLO11 TensorRT Conversion**
    - Train/download YOLO11n or YOLO11s model
    - Export to ONNX, convert to TensorRT engine
    - Optimize for FP16 precision
    - Benchmark on Jetson (640x640 input)

    **Deliverable**: YOLO11 TensorRT engine achieving ≥30fps
    **Validation**: Detection latency <35ms per frame

22. **YOLO Detection Node**
    - Create ROS 2 wrapper for YOLO inference
    - Subscribe to camera images
    - Publish detections as vision_msgs/Detection2DArray
    - Filter for "person" class

    **Deliverable**: Person detection node at ≥30fps
    **Validation**: Detects persons with >80% confidence

23. **BoT-SORT Tracking Integration**
    - Integrate BoT-SORT with YOLO detections
    - Implement Camera Motion Compensation (CMC)
    - Assign unique IDs to tracked persons
    - Publish tracks as vision_msgs/TrackedObjects

    **Deliverable**: Multi-person tracking with stable IDs
    **Validation**: MOTA >75%, ID switches <10 per minute

24. **Person ReID with OSNet**
    - Set up OSNet ReID model
    - Extract appearance features for each detection
    - Create owner identity database (20+ samples)
    - Implement owner recognition logic

    **Deliverable**: Owner identification with ≥95% accuracy
    **Validation**: Correctly identifies owner vs strangers

---

## Phase 4: SLAM & Navigation (Weeks 7-8)

### Week 7: SLAM & Localization

25. **LiDAR Integration**
    - Connect LiDAR sensor (e.g., RPLiDAR A1/A2)
    - Install and configure ROS 2 driver
    - Publish LaserScan to `/scan`
    - Verify 360° coverage

    **Deliverable**: LiDAR scan data at ≥10Hz
    **Validation**: Clean scans in Foxglove, range ≥6m

26. **RTABMap SLAM Setup**
    - Configure RTABMap for stereo + LiDAR fusion
    - Set up loop closure detection parameters
    - Create map of test environment (indoor)
    - Tune mapping parameters (resolution, features)

    **Deliverable**: RTABMap generating 3D occupancy grid
    **Validation**: Consistent map after 10-minute session

27. **robot_localization EKF**
    - Configure dual EKF (local + global)
    - Fuse wheel odometry + IMU + visual odometry
    - Publish to `/odometry/filtered`
    - Tune process/measurement noise covariances

    **Deliverable**: Fused odometry with <2% drift over 10m
    **Validation**: Smooth trajectory, no jumps or divergence

28. **SLAM Testing & Validation**
    - Create indoor test loop (20m path)
    - Run SLAM multiple times, measure consistency
    - Test loop closure performance
    - Benchmark CPU/GPU usage

    **Deliverable**: Repeatable SLAM with loop closure
    **Validation**: <5cm mapping error after loop closure

### Week 8: Navigation & Motion Control

29. **Nav2 Stack Setup**
    - Install Nav2 packages for ROS 2 Humble
    - Configure MPPI controller for mecanum drive
    - Set up costmap layers (static, obstacle, inflation)
    - Configure recovery behaviors

    **Deliverable**: Nav2 stack with MPPI controller
    **Validation**: Can plan paths in known map

30. **Mecanum Drive Controller**
    - Implement ros2_control hardware interface
    - Configure mecanum kinematics (X, Y, θ)
    - Set velocity/acceleration limits
    - Create controller launch file

    **Deliverable**: Mecanum control via /cmd_vel
    **Validation**: Omnidirectional motion (strafe, rotate)

31. **Costmap Configuration**
    - Fuse LiDAR scans + stereo depth in costmap
    - Tune inflation radius (0.3m for safety)
    - Configure voxel layer for 3D obstacles
    - Set costmap update frequency (5Hz)

    **Deliverable**: Multi-sensor costmap
    **Validation**: Obstacles from both sensors in costmap

32. **Person Following Behavior**
    - Subscribe to tracked person positions
    - Implement target selection (owner preference)
    - Create Nav2 goal from person position (1.5m behind)
    - Handle person loss (search behavior)

    **Deliverable**: Person following maintaining 1.5-2.0m
    **Validation**: Stable following, recovery <3s after loss

---

## Phase 5: Home Integration (Week 9)

33. **Home Assistant MQTT Setup**
    - Install Mosquitto MQTT broker
    - Configure Home Assistant MQTT integration
    - Set up TLS encryption for MQTT
    - Create device discovery topics

    **Deliverable**: MQTT broker with HA connected
    **Validation**: Can publish/subscribe via MQTT

34. **Location Detection System**
    - Implement Wi-Fi network scanner (iwlist/nmcli)
    - Set up BLE beacon scanning (hcitool)
    - Configure geofencing via GPS (optional)
    - Create fusion logic (2/3 methods = "at home")

    **Deliverable**: Location state publisher to /robot/location
    **Validation**: ≥95% accuracy in home/away detection

35. **Home Automation Bridge**
    - Create ROS 2 ↔ MQTT bridge node
    - Implement device control (A/C, lights, etc.)
    - Add state feedback and confirmation
    - Store HA token securely (environment variable)

    **Deliverable**: HA control via ROS 2 services
    **Validation**: Can control A/C from ROS 2 command

36. **Home Control Behavior Tree**
    - Create home control BT (voice → intent → location check → HA action → TTS confirm)
    - Implement conditional execution (only if "at home")
    - Add error handling (device unavailable, etc.)
    - Log all home control actions

    **Deliverable**: Voice-controlled home automation
    **Validation**: "现在有点热" → adjusts A/C if at home

---

## Phase 6: Integration & Testing (Weeks 10-11)

### Week 10: System Integration

37. **Main Behavior Tree Orchestration**
    - Create master BT coordinating all sub-behaviors
    - Implement mode switching (idle, voice, following, home control)
    - Add priority handling (safety > interaction > following)
    - Create state machine for robot states

    **Deliverable**: Unified behavior orchestration
    **Validation**: Seamless transitions between modes

38. **Safety Systems**
    - Implement emergency stop (obstacle <0.5m → stop)
    - Add cliff detection (if depth available)
    - Create watchdog for critical nodes
    - Implement battery low warning

    **Deliverable**: Safety layer with <120ms e-stop
    **Validation**: Stops within 0.5m of sudden obstacle

39. **Resource Optimization**
    - Profile CPU/GPU usage for all containers
    - Adjust container CPU affinity
    - Optimize memory allocation (shared mem for images)
    - Implement dynamic model switching (YOLO11n ↔ 11s)

    **Deliverable**: Optimized resource usage
    **Validation**: <80% GPU, <60% CPU during operation

40. **Integration Testing**
    - Test all feature combinations
    - Run 1-hour continuous operation test
    - Check for memory leaks (valgrind/heaptrack)
    - Measure container startup time

    **Deliverable**: Stable 1-hour operation
    **Validation**: No crashes, memory stable

### Week 11: Scenario Testing

41. **Indoor Home Scenario**
    - Test: Wake word → "现在有点热" → A/C adjustment
    - Validate location detection (Wi-Fi + BLE)
    - Test person greeting when owner enters
    - Measure end-to-end latency

    **Deliverable**: Home automation loop <5s
    **Validation**: Successful control 95% of attempts

42. **Outdoor Following Scenario**
    - Test: "陪我运动" → person following for 45 minutes
    - Navigate outdoor park with dynamic obstacles
    - Handle person occlusion/temporary loss
    - Test in various lighting (morning/afternoon)

    **Deliverable**: 45-min outdoor following
    **Validation**: Maintains 1.5-2.0m, <3s recovery

43. **Mixed Scenario Testing**
    - Test transitions: home → outdoor → home
    - Voice commands during navigation
    - Battery management (return home at 20%)
    - Network handoff (Wi-Fi → LTE → Wi-Fi)

    **Deliverable**: Multi-scenario operation
    **Validation**: Graceful handling of transitions

44. **Stress & Edge Case Testing**
    - Test with multiple people (crowd)
    - Test in low light, bright sunlight
    - Test with network loss (offline mode)
    - Test rapid command sequences

    **Deliverable**: Edge case handling report
    **Validation**: Degrades gracefully, no crashes

---

## Phase 7: Validation (Week 12)

45. **Performance Benchmarking**
    - Measure all acceptance criteria metrics
    - Voice: wake word accuracy, ASR accuracy, latency
    - Vision: detection FPS, tracking MOTA, ReID accuracy
    - Navigation: following distance, recovery time
    - Home: command response time

    **Deliverable**: Full performance report
    **Validation**: All metrics meet/exceed targets

46. **Long-Duration Testing**
    - 8-hour continuous operation test
    - Monitor thermal throttling
    - Check for performance degradation
    - Measure battery life under load

    **Deliverable**: Long-duration stability report
    **Validation**: <75°C sustained, no degradation

47. **Documentation Completion**
    - User manual (setup, operation, troubleshooting)
    - Developer guide (architecture, extending)
    - API documentation (ROS 2 topics, services, actions)
    - Deployment guide (docker-compose, config)

    **Deliverable**: Complete documentation set
    **Validation**: New user can deploy in <2 hours

48. **Final Tuning & Optimization**
    - Fine-tune all parameter files based on testing
    - Create default configs for common scenarios
    - Optimize container images (multi-stage builds)
    - Prepare release artifacts (Docker images, configs)

    **Deliverable**: Production-ready release v1.0
    **Validation**: Tag and push to registry

---

## Acceptance Criteria Summary

### Voice (F0-F4)
- ✅ Wake word accuracy: ≥90% (target: 95%)
- ✅ ASR accuracy: ≥90%
- ✅ ASR latency: <500ms
- ✅ TTS latency: <700ms
- ✅ Local LLM response: <2s (simple queries)

### Home Automation (F5-F6)
- ✅ Location detection: ≥95% accuracy
- ✅ Device control latency: <5s
- ✅ At-home condition enforced

### Vision & Tracking (F7-F10)
- ✅ Depth estimation: ≥40fps @ 576p
- ✅ Person detection: ≥30fps @ 640x640
- ✅ Tracking MOTA: ≥75%
- ✅ Owner ReID: ≥95% accuracy

### Navigation (F11-F14)
- ✅ Person following: 1.5-2.0m ± 0.2m
- ✅ Person loss recovery: <3s
- ✅ Emergency stop: <120ms
- ✅ Obstacle avoidance: 0.5m safety margin

### System (F19-F21)
- ✅ All containers start in <30s
- ✅ 1-hour continuous operation (no crashes)
- ✅ rosbag recording (MCAP format)
- ✅ Grafana monitoring dashboards

---

## Risk Register

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| GPU memory overflow | Medium | High | INT4 quantization, dynamic model loading |
| Real-time deadline misses | Medium | High | CPU affinity, priority scheduling |
| Camera calibration drift | Low | Medium | Periodic re-calibration, validation checks |
| Network latency (HA control) | Medium | Medium | Local MQTT broker, QoS=1 |
| Person tracking loss in crowd | Medium | Medium | Multi-hypothesis tracking, ReID fallback |
| Thermal throttling | Medium | High | Active cooling, thermal monitoring, load shedding |
| Container orchestration failures | Low | High | Health checks, auto-restart, watchdog |
| LLM hallucination/errors | Medium | Low | Confidence thresholding, user confirmation for critical actions |

---

## Tools & Resources

### Development Tools
- **IDE**: VSCode with ROS 2 extension
- **Visualization**: Foxglove Studio, RViz2
- **Monitoring**: Grafana, Prometheus, Foxglove
- **Debugging**: GDB, rqt_console, rosbag2
- **Testing**: pytest (Python), gtest (C++), robot framework

### Key Repositories
- [jetson-containers](https://github.com/dusty-nv/jetson-containers) - Pre-built containers
- [Isaac ROS](https://github.com/NVIDIA-ISAAC-ROS) - NVIDIA ROS 2 packages
- [Nav2](https://github.com/ros-planning/navigation2) - Navigation stack
- [BehaviorTree.CPP](https://github.com/BehaviorTree/BehaviorTree.CPP) - Behavior trees

### Documentation
- [Jetson AI Lab](https://www.jetson-ai-lab.com/) - Tutorials and benchmarks
- [ROS 2 Humble Docs](https://docs.ros.org/en/humble/) - Official docs
- [Nav2 Docs](https://docs.nav2.org/) - Navigation documentation
- [Isaac ROS Docs](https://nvidia-isaac-ros.github.io/) - Isaac ROS guides

---

## Success Metrics

### Technical Metrics
- All acceptance criteria met or exceeded
- System uptime >99% over 8-hour test
- <5% resource headroom for future features
- All containers <2GB image size

### User Experience Metrics
- Voice command success rate >90%
- Person following: smooth, no jerky motion
- Home control: reliable and fast (<5s)
- Setup time: <2 hours for new deployment

### Operational Metrics
- Mean time between failures (MTBF): >4 hours
- Mean time to recovery (MTTR): <30s (auto-restart)
- Log coverage: 100% of critical paths
- Monitoring coverage: All key metrics

---

**Next Steps After Week 12:**
1. User acceptance testing with real users
2. Outdoor extended testing (multiple sessions)
3. Feature additions based on feedback
4. Migration to Jetson Orin NX (if needed)
5. Production deployment and monitoring
