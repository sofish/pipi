# Model Conversion Scripts

This directory contains scripts to convert models to TensorRT format optimized for Jetson Orin Nano Super.

## Overview

| Script | Purpose | Output | Time |
|--------|---------|--------|------|
| `convert_whisper_trt.py` | Convert Whisper ASR to TensorRT | WhisperTRT engine | ~5-10 min |
| `convert_yolo11_trt_int8.py` | Convert YOLO11n to TensorRT INT8 | YOLO engine | ~20-30 min |
| `prepare_calibration_data.py` | Prepare INT8 calibration images | Calibration dataset | Varies |

## Prerequisites

### System Requirements
- **Platform**: NVIDIA Jetson Orin Nano Super (or compatible x86_64 with CUDA)
- **JetPack**: 6.x (includes TensorRT 8.6+)
- **Python**: 3.8+
- **Storage**: ~5GB free space for models and calibration data

### Python Dependencies

Install using Tsinghua mirror (faster in China):

```bash
# Configure pip to use Tsinghua mirror
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# Install dependencies
pip install torch torchvision \
            ultralytics \
            openai-whisper \
            opencv-python \
            numpy \
            tensorrt
```

### Clone WhisperTRT (for Whisper conversion)

```bash
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
pip install -e .
```

---

## 1. WhisperTRT Conversion

Converts OpenAI Whisper models to TensorRT for 3x faster ASR inference.

### Quick Start

```bash
# Full conversion (recommended)
python3 scripts/convert_whisper_trt.py --model base.en --benchmark

# Just convert (skip benchmark)
python3 scripts/convert_whisper_trt.py --model base.en

# Use INT8 for smaller size (experimental)
python3 scripts/convert_whisper_trt.py --model base.en --precision int8
```

### Available Models

| Model | Size | Speed | Quality | Recommended For |
|-------|------|-------|---------|-----------------|
| `tiny.en` | ~40MB | Fastest | Basic | Testing |
| `base.en` | ~140MB | Fast | Good | **Production** ✓ |
| `small.en` | ~480MB | Medium | Better | High accuracy |
| `medium.en` | ~1.5GB | Slow | Best | Offline processing |

**Recommendation**: Use `base.en` for production (meets <500ms latency target).

### Step-by-Step

```bash
# Step 1: Check dependencies
python3 scripts/convert_whisper_trt.py --model base.en
# (will show missing dependencies if any)

# Step 2: Convert model
python3 scripts/convert_whisper_trt.py --model base.en

# Step 3: Benchmark (optional)
python3 scripts/convert_whisper_trt.py --model base.en --benchmark

# Step 4: Force reconversion if needed
python3 scripts/convert_whisper_trt.py --model base.en --force
```

### Output

```
models/whisper_trt/
├── whisper_base_en_fp16.engine    # TensorRT engine (FP16)
├── whisper_base_en.onnx           # Intermediate ONNX (optional)
└── base.en.pt                     # Original PyTorch model
```

### Performance Targets

- **Latency**: <500ms for 5-second audio clips
- **Speedup**: 3x faster than whisper.cpp
- **Memory**: 60% less than standard Whisper

---

## 2. YOLO11n TensorRT INT8 Conversion

Converts YOLO11n object detector to TensorRT INT8 for 5x faster inference.

### Quick Start

```bash
# Full conversion pipeline (recommended)
python3 scripts/convert_yolo11_trt_int8.py --all --benchmark

# Step by step (for debugging)
python3 scripts/convert_yolo11_trt_int8.py --download
python3 scripts/convert_yolo11_trt_int8.py --prepare-calib
python3 scripts/convert_yolo11_trt_int8.py --export-onnx
python3 scripts/convert_yolo11_trt_int8.py --convert-trt
```

### Important: INT8 Calibration

**⚠️ INT8 calibration MUST be performed on the target Jetson device!**

Calibration data depends on device-specific hardware characteristics. Converting on x86_64 will result in suboptimal accuracy on Jetson.

**Workflow**:
1. Prepare calibration data on any machine
2. Transfer to Jetson Orin Nano Super
3. Run conversion on Jetson device

### Step-by-Step Guide

#### Step 1: Download YOLO11n Model

```bash
python3 scripts/convert_yolo11_trt_int8.py --download
```

Output: `models/yolo11/yolo11n.pt` (~6MB)

#### Step 2: Prepare Calibration Data

**Option A: COCO validation subset (recommended)**
```bash
python3 scripts/prepare_calibration_data.py --coco --num-images 100
```

**Option B: Custom images**
```bash
python3 scripts/prepare_calibration_data.py --from-dir /path/to/images
```

**Option C: Extract from video**
```bash
python3 scripts/prepare_calibration_data.py --from-video video.mp4 --skip-frames 30
```

**Option D: Capture from camera**
```bash
python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0
```

**Calibration Tips**:
- Use 50-100 diverse images
- Cover various lighting conditions, objects, and scenes
- Representative of deployment environment
- More diversity = better INT8 accuracy

#### Step 3: Export to ONNX

```bash
python3 scripts/convert_yolo11_trt_int8.py --export-onnx
```

Output: `models/yolo11/yolo11n.onnx` (~12MB)

#### Step 4: Convert to TensorRT INT8

**On Jetson device:**

```bash
python3 scripts/convert_yolo11_trt_int8.py --convert-trt
```

This step takes **10-30 minutes** for calibration and optimization.

Output: `models/yolo11/yolo11n_int8.engine` (~4-6MB)

#### Step 5: Benchmark

```bash
python3 scripts/convert_yolo11_trt_int8.py --benchmark
```

### Output Structure

```
models/yolo11/
├── yolo11n.pt                     # Original PyTorch model
├── yolo11n.onnx                   # ONNX intermediate
├── yolo11n_int8.engine            # TensorRT INT8 engine ✓
├── yolo11n_calibration.cache      # Calibration cache (reusable)
├── calibration_data/              # Calibration images
│   ├── coco_0000.jpg
│   ├── coco_0001.jpg
│   └── ...
└── val2017/                       # Full COCO val set (if downloaded)
```

### Performance Targets

- **FPS**: ≥50 FPS @ 640x640
- **Speedup**: 5x faster than FP16 (10-12 FPS → 50+ FPS)
- **Memory**: ~600MB VRAM (vs ~800MB FP16)
- **Accuracy**: Slight mAP decrease acceptable for speed gain

---

## 3. Calibration Data Preparation

Standalone tool for preparing INT8 calibration datasets.

### Usage

```bash
# Download COCO samples (recommended)
python3 scripts/prepare_calibration_data.py --coco --num-images 100

# Copy from directory
python3 scripts/prepare_calibration_data.py --from-dir ~/Pictures/robot_test/

# Extract from surveillance footage
python3 scripts/prepare_calibration_data.py --from-video footage.mp4 --skip-frames 30

# Capture from camera (interactive)
python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0

# Validate existing calibration data
python3 scripts/prepare_calibration_data.py --validate

# Clear and start fresh
python3 scripts/prepare_calibration_data.py --clear --coco --num-images 100
```

### Calibration Best Practices

1. **Diversity**: Include various:
   - Indoor/outdoor scenes
   - Lighting conditions (bright, dim, backlit)
   - Object sizes (near, far)
   - Camera angles

2. **Quantity**:
   - Minimum: 10 images (will work but limited accuracy)
   - Recommended: 50-100 images
   - Diminishing returns: >200 images

3. **Quality**:
   - Resolution: ≥640x640
   - Format: JPG or PNG
   - No duplicates
   - No corrupted files

4. **Deployment-Specific**:
   - Use images from actual deployment environment if possible
   - Match expected use cases (person following, indoor navigation, etc.)

---

## Common Issues & Troubleshooting

### Issue: "whisper_trt not found"

**Solution**:
```bash
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
pip install -e .
```

### Issue: "TensorRT conversion failed"

**Causes**:
- TensorRT not installed or wrong version
- Insufficient GPU memory
- CUDA version mismatch

**Solution**:
```bash
# Check TensorRT version
python3 -c "import tensorrt; print(tensorrt.__version__)"

# Should be 8.6+ for JetPack 6.x
# Reinstall if needed:
sudo apt install tensorrt python3-libnvinfer-dev
```

### Issue: "Calibration data insufficient"

**Solution**:
```bash
# Add more calibration images
python3 scripts/prepare_calibration_data.py --coco --num-images 100

# Or combine multiple sources
python3 scripts/prepare_calibration_data.py --from-dir ./custom_images/
python3 scripts/prepare_calibration_data.py --from-video ./test_video.mp4
```

### Issue: "INT8 accuracy too low"

**Causes**:
- Insufficient calibration diversity
- Calibration on wrong device (x86 vs Jetson)

**Solution**:
1. Recalibrate on target Jetson device
2. Use more diverse calibration images (100+)
3. Consider FP16 instead if accuracy critical

### Issue: "Conversion takes too long"

**Expected times**:
- WhisperTRT: 5-10 minutes
- YOLO11n INT8: 20-30 minutes (calibration is slow)

**Tips**:
- Use fewer calibration images for testing (10-20)
- Run with `--skip-deps-check` if already verified
- Ensure Jetson in high-performance mode:
  ```bash
  sudo nvpmodel -m 0  # Max performance mode
  sudo jetson_clocks   # Lock clocks to max
  ```

---

## Integration with ROS 2 Packages

After conversion, integrate models into ROS 2 packages:

### WhisperTRT → pipi_voice_asr

```python
# pipi_voice_asr/pipi_voice_asr/asr_node.py
import whisper_trt

class ASRNode(Node):
    def __init__(self):
        super().__init__('asr_node')

        # Load TensorRT engine
        engine_path = "/path/to/models/whisper_trt/whisper_base_en_fp16.engine"
        self.asr = whisper_trt.load_model(engine_path)

    def audio_callback(self, msg):
        # Transcribe audio
        result = self.asr.transcribe(audio_data)
        self.get_logger().info(f"Transcription: {result['text']}")
```

### YOLO11n INT8 → pipi_perception_detector

```python
# pipi_perception_detector/pipi_perception_detector/detector_node.py
from ultralytics import YOLO

class DetectorNode(Node):
    def __init__(self):
        super().__init__('detector_node')

        # Load TensorRT engine
        engine_path = "/path/to/models/yolo11/yolo11n_int8.engine"
        self.model = YOLO(engine_path, task="detect")

    def image_callback(self, msg):
        # Detect objects
        results = self.model.predict(image, verbose=False)
        self.get_logger().info(f"Detected {len(results[0].boxes)} objects")
```

---

## Performance Verification

After conversion, verify performance targets:

### WhisperTRT

```python
import whisper_trt
import time
import numpy as np

# Load engine
asr = whisper_trt.load_model("models/whisper_trt/whisper_base_en_fp16.engine")

# Test with 5-second audio
audio = np.random.randn(16000 * 5).astype(np.float32)

# Benchmark
times = []
for _ in range(10):
    start = time.perf_counter()
    result = asr.transcribe(audio)
    elapsed = time.perf_counter() - start
    times.append(elapsed)

avg = np.mean(times)
print(f"Average latency: {avg*1000:.1f}ms")
print(f"Target: <500ms - {'✓ PASS' if avg < 0.5 else '✗ FAIL'}")
```

### YOLO11n INT8

```python
from ultralytics import YOLO
import time
import numpy as np

# Load engine
model = YOLO("models/yolo11/yolo11n_int8.engine")

# Test with 640x640 image
img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)

# Benchmark
times = []
for _ in range(100):
    start = time.perf_counter()
    results = model.predict(img, verbose=False)
    elapsed = time.perf_counter() - start
    times.append(elapsed)

avg = np.mean(times)
fps = 1.0 / avg
print(f"Average FPS: {fps:.1f}")
print(f"Target: ≥50 FPS - {'✓ PASS' if fps >= 50 else '✗ FAIL'}")
```

---

## References

### Documentation
- [NVIDIA TensorRT Documentation](https://docs.nvidia.com/deeplearning/tensorrt/)
- [WhisperTRT GitHub](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [Ultralytics YOLO Documentation](https://docs.ultralytics.com/)
- [Jetson AI Lab](https://www.jetson-ai-lab.com/)

### Performance Benchmarks
- [Jetson Benchmarks](https://developer.nvidia.com/embedded/jetson-benchmarks)
- [TensorRT Performance Guide](https://docs.nvidia.com/deeplearning/tensorrt/developer-guide/)

### Related Docs
- `docs/arch-voice-optimization.md` - Voice pipeline optimization
- `docs/spec-tech-stack-2025.md` - Complete technology stack
- `CLAUDE.md` - Project conventions and naming

---

## License

See project root LICENSE file.

## Support

For issues or questions:
1. Check this README first
2. Review error messages and troubleshooting section
3. Check project GitHub issues
4. Consult NVIDIA developer forums for TensorRT-specific issues
