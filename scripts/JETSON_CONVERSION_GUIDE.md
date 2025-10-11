# Jetson Model Conversion Guide

This guide explains how to convert models to TensorRT format on your Jetson Orin Nano Super.

## Quick Start (One-Click)

```bash
./scripts/convert_all_models_jetson.sh
```

This interactive script will:
1. ✅ Check all dependencies
2. 🔄 Convert Whisper base (multilingual) to TensorRT FP16
3. 📊 Prepare YOLO11n calibration data (with multiple options)
4. ⚡ Convert YOLO11n to TensorRT INT8 or FP16
5. 📈 Optionally benchmark both models

**Estimated time**: 35-70 minutes (mostly waiting for downloads/calibration)

---

## What The Script Does

### Step 0: Pre-flight Checks
- Verifies you're on Jetson device
- Checks Python packages (torch, whisper, ultralytics, tensorrt)
- Ensures all dependencies are installed

### Step 1: Whisper Conversion
- **Model**: Whisper base (multilingual, supports Chinese 中文)
- **Input**: `models/whisper_trt/base.pt` (139 MB)
- **Output**: `models/whisper_trt/whisper_base_fp16.engine` (~145 MB)
- **Time**: 5-10 minutes
- **Target**: <500ms latency for 5-second audio

**Note**: If whisper_trt is not installed, the script provides manual instructions.

### Step 2: Calibration Data (for INT8)

You have 5 options:

#### Option 1: COCO Validation Subset (Recommended)
```bash
# Automatic download ~1GB, 5000 diverse images
# Select 100 representative images
```
- **Pros**: Very diverse, well-tested dataset
- **Cons**: Large download (~1GB), takes 10-30 minutes
- **Best for**: Maximum accuracy

#### Option 2: Custom Images Directory
```bash
# Use your own images
cp /path/to/images/*.jpg models/yolo11/calibration_data/
```
- **Pros**: Fast if you have images, deployment-specific
- **Cons**: Needs 100+ diverse images
- **Best for**: When you have representative data from your environment

#### Option 3: Extract from Video
```bash
# Extract frames from video file
ffmpeg -i video.mp4 -vf "fps=1" calibration_data/frame_%04d.jpg
```
- **Pros**: Easy if you have test footage
- **Cons**: May lack diversity
- **Best for**: Indoor navigation videos, robot test runs

#### Option 4: Capture from Camera
```bash
# Interactive camera capture
python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0
```
- **Pros**: Perfectly matched to your cameras
- **Cons**: Requires manual movement, time-consuming
- **Best for**: Final optimization after initial testing

#### Option 5: Skip INT8, Use FP16 Instead
```bash
# No calibration needed!
```
- **Pros**: Fast conversion (5-10 min), no calibration data needed
- **Cons**: ~30-40 FPS instead of 50-60 FPS
- **Best for**: Quick testing, when speed is not critical

### Step 3: YOLO Conversion

**FP16 Mode** (if you chose Option 5):
- **Time**: 5-10 minutes
- **Performance**: ~30-40 FPS @ 640x640
- **VRAM**: ~800 MB
- **Accuracy**: Same as PyTorch

**INT8 Mode** (with calibration):
- **Time**: 20-30 minutes (calibration is slow)
- **Performance**: ~50-60 FPS @ 640x640
- **VRAM**: ~600 MB
- **Accuracy**: 1-2% mAP decrease (acceptable)

### Step 4: Benchmarking (Optional)
- Runs 100 inference iterations
- Measures average FPS and latency
- Compares against targets

---

## Manual Step-by-Step

If you prefer to run steps individually:

### 1. Install WhisperTRT (Optional)

```bash
cd /tmp
export CUDA_HOME=/usr/local/cuda

# Install torch2trt
git clone https://github.com/NVIDIA-AI-IOT/torch2trt.git
cd torch2trt
python3 setup.py install --user

# Install whisper_trt
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
python3 setup.py install --user

# Return to project
cd ~/pipi
```

### 2. Convert Whisper

**With whisper_trt**:
```bash
python3 scripts/convert_whisper_trt.py --model base --benchmark
```

**Without whisper_trt** (use PyTorch model):
```bash
# Just use models/whisper_trt/base.pt directly
# Slower, but functional
```

### 3. Prepare YOLO Calibration Data

**Option A: COCO (recommended)**:
```bash
python3 scripts/prepare_calibration_data.py --coco --num-images 100
```

**Option B: Custom directory**:
```bash
python3 scripts/prepare_calibration_data.py --from-dir /path/to/images
```

**Option C: Video extraction**:
```bash
python3 scripts/prepare_calibration_data.py --from-video video.mp4 --skip-frames 30
```

**Option D: Camera capture**:
```bash
python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0
```

### 4. Convert YOLO

**INT8 with calibration**:
```python
from ultralytics import YOLO

model = YOLO('models/yolo11/yolo11n.pt')
model.export(
    format='engine',
    imgsz=640,
    int8=True,
    data='models/yolo11/calibration_data',
    batch=1,
    workspace=4,
    verbose=True
)
```

**FP16 without calibration**:
```python
from ultralytics import YOLO

model = YOLO('models/yolo11/yolo11n.pt')
model.export(
    format='engine',
    imgsz=640,
    half=True,
    batch=1,
    workspace=4,
    verbose=True
)
```

### 5. Benchmark

```bash
# YOLO benchmark
python3 << EOF
from ultralytics import YOLO
import time, numpy as np

model = YOLO('models/yolo11/yolo11n_int8.engine')
img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)

# Warmup
for _ in range(10):
    model.predict(img, verbose=False)

# Benchmark
times = []
for _ in range(100):
    start = time.perf_counter()
    model.predict(img, verbose=False)
    times.append(time.perf_counter() - start)

print(f"FPS: {1.0/np.mean(times):.1f}")
EOF
```

---

## Troubleshooting

### Issue: "CUDA_HOME not set"

```bash
export CUDA_HOME=/usr/local/cuda
# Add to ~/.bashrc for persistence:
echo 'export CUDA_HOME=/usr/local/cuda' >> ~/.bashrc
```

### Issue: "Out of memory during conversion"

```bash
# Set Jetson to max performance mode
sudo nvpmodel -m 0
sudo jetson_clocks

# Close other applications
# Free up GPU memory
```

### Issue: "Calibration data insufficient"

```bash
# Check calibration images
ls -l models/yolo11/calibration_data/*.jpg | wc -l

# Should have 100+ images
# Add more if needed
python3 scripts/prepare_calibration_data.py --coco --num-images 100
```

### Issue: "TensorRT conversion fails"

```bash
# Check TensorRT version
python3 -c "import tensorrt; print(tensorrt.__version__)"

# Should be 10.x for JetPack 6.x
# Reinstall if needed:
sudo apt install tensorrt python3-libnvinfer-dev
```

### Issue: "whisper_trt installation fails"

**Solution**: Skip whisper_trt, use PyTorch model instead:
- Whisper will still work with `models/whisper_trt/base.pt`
- Slower (~1-2s vs <500ms), but functional
- TensorRT conversion can be done later

### Issue: "YOLO INT8 accuracy too low"

**Solutions**:
1. Add more diverse calibration images (200+ instead of 100)
2. Use deployment-specific calibration images
3. Fall back to FP16 (no accuracy loss)

```bash
# Reconvert with more calibration data
python3 scripts/prepare_calibration_data.py --coco --num-images 200
python3 scripts/convert_all_models_jetson.sh
```

---

## Performance Expectations

### Whisper Base (Multilingual)
- **Latency**: 400-500ms for 5-second audio
- **Languages**: Chinese (中文), Japanese, English, 96+ others
- **VRAM**: ~200-300 MB
- **Accuracy**: Same as PyTorch

### YOLO11n INT8
- **FPS**: 50-60 @ 640x640
- **Latency**: 16-20ms per frame
- **VRAM**: ~600 MB
- **Accuracy**: 1-2% mAP decrease vs FP32

### YOLO11n FP16
- **FPS**: 30-40 @ 640x640
- **Latency**: 25-30ms per frame
- **VRAM**: ~800 MB
- **Accuracy**: Same as PyTorch

### Combined Pipeline (Voice + Vision)
- **Total VRAM**: ~1GB (INT8) or ~1.2GB (FP16)
- **Remaining for LLM/SLAM**: 7GB / 8GB
- **Real-time capable**: ✅ Yes

---

## Integration with ROS 2

After conversion, integrate into your ROS 2 packages:

### pipi_voice_asr

```python
# pipi_voice_asr/pipi_voice_asr/asr_node.py
from pathlib import Path

class ASRNode(Node):
    def __init__(self):
        super().__init__('asr_node')

        # Try TensorRT engine first
        engine_path = Path.home() / "pipi/models/whisper_trt/whisper_base_fp16.engine"

        if engine_path.exists():
            try:
                import whisper_trt
                self.asr = whisper_trt.load_model(str(engine_path))
                self.get_logger().info("✓ Using WhisperTRT engine")
            except ImportError:
                import whisper
                self.asr = whisper.load_model("base", download_root=str(engine_path.parent))
                self.get_logger().warn("⚠ Using PyTorch Whisper (slower)")
        else:
            import whisper
            self.asr = whisper.load_model("base")
            self.get_logger().warn("⚠ Using PyTorch Whisper (slower)")

    def audio_callback(self, msg):
        # Transcribe with Chinese language hint
        result = self.asr.transcribe(audio_data, language="zh")
        self.get_logger().info(f"转录: {result['text']}")
```

### pipi_perception_detector

```python
# pipi_perception_detector/pipi_perception_detector/detector_node.py
from ultralytics import YOLO
from pathlib import Path

class DetectorNode(Node):
    def __init__(self):
        super().__init__('detector_node')

        # Try TensorRT engines in order of preference
        engines = [
            Path.home() / "pipi/models/yolo11/yolo11n_int8.engine",
            Path.home() / "pipi/models/yolo11/yolo11n_fp16.engine",
            Path.home() / "pipi/models/yolo11/yolo11n.pt",
        ]

        for engine_path in engines:
            if engine_path.exists():
                self.model = YOLO(str(engine_path), task="detect")
                self.get_logger().info(f"✓ Loaded: {engine_path.name}")
                break

    def image_callback(self, msg):
        results = self.model.predict(image, verbose=False)
        for r in results[0].boxes:
            self.get_logger().info(f"检测到: {int(r.cls[0])}")
```

---

## FAQ

**Q: Do I need both Whisper and YOLO converted?**
A: No, you can convert just one or both. The script handles each independently.

**Q: Can I use FP16 for both models?**
A: Yes! FP16 is faster to convert, still gives good speedup, and doesn't need calibration.

**Q: How long does the full conversion take?**
A: 35-70 minutes total:
- Whisper: 5-10 min
- COCO download: 10-30 min (one-time)
- YOLO INT8: 20-30 min

**Q: Can I interrupt and resume?**
A: Yes, the script checks for existing files and lets you skip completed steps.

**Q: What if whisper_trt fails to install?**
A: Use the PyTorch model instead. It's slower but functional for testing.

**Q: Is INT8 worth the extra time?**
A: For production: Yes (5x faster, real-time 50+ FPS)
For testing: FP16 is fine (30-40 FPS still usable)

**Q: Can I recalibrate later?**
A: Yes, just add new images to `models/yolo11/calibration_data/` and reconvert.

---

## Next Steps

After successful conversion:

1. ✅ **Verify models exist**:
   ```bash
   ls -lh models/whisper_trt/whisper_base_fp16.engine
   ls -lh models/yolo11/yolo11n_int8.engine
   ```

2. ✅ **Test models standalone**:
   ```bash
   # Test Whisper
   python3 scripts/convert_whisper_trt.py --model base --benchmark

   # Test YOLO
   python3 -c "from ultralytics import YOLO; YOLO('models/yolo11/yolo11n_int8.engine').predict('test.jpg')"
   ```

3. ✅ **Integrate into ROS 2 packages** (see examples above)

4. ✅ **Test full pipeline**:
   ```bash
   ros2 launch pipi_bringup robot.launch.py
   ```

5. ✅ **Monitor performance**:
   ```bash
   # Watch GPU usage
   tegrastats

   # Or use jtop
   jtop
   ```

---

## References

- [WhisperTRT GitHub](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [Ultralytics TensorRT Export](https://docs.ultralytics.com/integrations/tensorrt/)
- [TensorRT Developer Guide](https://docs.nvidia.com/deeplearning/tensorrt/developer-guide/)
- [Jetson Orin Optimization Tips](https://developer.nvidia.com/embedded/jetson-orin)

---

**Last Updated**: 2025-10-12
**Tested on**: Jetson Orin Nano Super, JetPack 6.x
