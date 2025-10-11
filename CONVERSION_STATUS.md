# Model Conversion Status

**Date**: 2025-10-12
**Status**: ✅ Models Downloaded, ⚠️ TensorRT Conversion Pending (Jetson Device Required)

## Summary

✅ **Completed:**
1. Added Chinese language support to WhisperTRT conversion script
2. Downloaded Whisper base (multilingual) model with Chinese support
3. Downloaded YOLO11n model
4. Exported YOLO11n to ONNX format

⚠️ **Pending (Requires Jetson Device):**
1. Convert Whisper base model to TensorRT FP16 engine
2. Prepare YOLO11n INT8 calibration data
3. Convert YOLO11n ONNX to TensorRT INT8 engine

---

## 1. Whisper Model Status

### ✅ Downloaded
- **Model**: Whisper base (multilingual)
- **Language Support**: Chinese, Japanese, English, and 96+ other languages
- **Location**: `models/whisper_trt/base.pt`
- **Size**: 139 MB
- **Format**: PyTorch checkpoint

### ⚠️ Conversion to TensorRT (Pending)
**Reason for pending**: TensorRT conversion requires NVIDIA GPU with TensorRT runtime, which must be performed on the target Jetson device.

**On Jetson Orin Nano Super, run:**

```bash
# Method 1: Using whisper_trt (Recommended)
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
pip3 install -e .

# Convert to TensorRT
cd ~/pipi
python3 scripts/convert_whisper_trt.py --model base --benchmark

# Expected output: models/whisper_trt/whisper_base_fp16.engine (~145 MB)
```

**Method 2: Manual conversion using whisper_trt CLI**
```bash
cd whisper_trt
python3 build.py \
    --model base \
    --output ~/pipi/models/whisper_trt/whisper_base_fp16.engine \
    --precision fp16
```

**Performance Target:**
- Latency: <500ms for 5-second audio clips
- Language: Supports Chinese (中文) + 96 other languages
- Speedup: 3x faster than whisper.cpp

---

## 2. YOLO11n Model Status

### ✅ Downloaded
- **Model**: YOLO11n (nano)
- **Location**: `models/yolo11/yolo11n.pt`
- **Size**: 5.4 MB
- **Format**: PyTorch checkpoint

### ✅ Exported to ONNX
- **Location**: `models/yolo11/yolo11n.onnx`
- **Size**: 10.2 MB
- **Input Size**: 640x640
- **Format**: ONNX (opset 14, slimmed)

### ⚠️ Conversion to TensorRT INT8 (Pending)
**Reason for pending**: INT8 calibration MUST be performed on the target Jetson device for optimal accuracy.

**On Jetson Orin Nano Super, run:**

#### Step 1: Prepare Calibration Data
```bash
# Option A: Download COCO validation subset (recommended)
python3 scripts/prepare_calibration_data.py --coco --num-images 100

# Option B: Use custom images from your environment
python3 scripts/prepare_calibration_data.py --from-dir /path/to/images

# Option C: Capture from camera
python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0
```

#### Step 2: Convert to TensorRT INT8
```bash
# Full conversion (calibration + TensorRT build)
python3 scripts/convert_yolo11_trt_int8.py --convert-trt --benchmark

# Expected time: 20-30 minutes (calibration is compute-intensive)
# Expected output: models/yolo11/yolo11n_int8.engine (~4-6 MB)
```

**Performance Target:**
- FPS: ≥50 FPS @ 640x640
- Speedup: 5x faster than FP16 (10-12 FPS → 50+ FPS)
- Memory: ~600 MB VRAM

---

## 3. Current File Structure

```
models/
├── whisper_trt/
│   ├── base.pt                        # ✅ PyTorch model (multilingual, 139 MB)
│   └── whisper_base_fp16.engine       # ⚠️ Pending (convert on Jetson)
│
├── yolo11/
│   ├── yolo11n.pt                     # ✅ PyTorch model (5.4 MB)
│   ├── yolo11n.onnx                   # ✅ ONNX export (10.2 MB)
│   ├── yolo11n_int8.engine            # ⚠️ Pending (convert on Jetson)
│   └── calibration_data/              # ⚠️ Empty (prepare on Jetson)
│       └── (calibration images)
│
├── tts/kokoro-82m/                    # ✅ Already present
├── osnet/                             # ✅ Already present
├── qwen2.5/qwen2.5-0.5b-instruct-int4/# ✅ Already present
└── wake_word/                         # ✅ Already present
```

---

## 4. Why TensorRT Conversion Must Be Done on Jetson

### TensorRT Engine Characteristics:
1. **Device-Specific**: TensorRT engines are optimized for the specific GPU architecture
2. **INT8 Calibration**: Requires actual hardware to collect activation statistics
3. **Platform-Dependent**: x86_64 engines won't work on aarch64 (ARM) and vice versa
4. **Optimization Level**: Jetson-specific optimizations (DLA support, memory limits)

### Attempting Conversion on Non-Jetson Hardware Results in:
- ❌ Incompatible engine files
- ❌ Suboptimal INT8 calibration (wrong activation ranges)
- ❌ Missing Jetson-specific optimizations
- ❌ Potential runtime errors or crashes

---

## 5. Quick Start Guide (On Jetson)

Once you transfer this project to Jetson Orin Nano Super:

```bash
# 1. Install dependencies (if not already installed)
pip3 config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip3 install torch torchvision ultralytics openai-whisper opencv-python

# 2. Convert Whisper (5-10 minutes)
python3 scripts/convert_whisper_trt.py --model base --benchmark

# 3. Prepare YOLO calibration data (5-15 minutes)
python3 scripts/prepare_calibration_data.py --coco --num-images 100

# 4. Convert YOLO11n to INT8 (20-30 minutes)
python3 scripts/convert_yolo11_trt_int8.py --convert-trt --benchmark

# 5. Verify conversions
ls -lh models/whisper_trt/whisper_base_fp16.engine
ls -lh models/yolo11/yolo11n_int8.engine
```

**Total time**: ~35-55 minutes

---

## 6. Integration with ROS 2 Packages

After TensorRT engines are created:

### pipi_voice_asr (Whisper)
```python
# pipi_voice_asr/pipi_voice_asr/asr_node.py
import whisper_trt

class ASRNode(Node):
    def __init__(self):
        super().__init__('asr_node')

        # Load TensorRT engine (supports Chinese!)
        engine_path = str(Path.home() / "pipi/models/whisper_trt/whisper_base_fp16.engine")
        self.asr = whisper_trt.load_model(engine_path)

        # Set language to Chinese for better accuracy
        self.language = "zh"  # or "en" for English

    def audio_callback(self, msg):
        # Transcribe with language hint
        result = self.asr.transcribe(
            audio_data,
            language=self.language
        )
        self.get_logger().info(f"转录: {result['text']}")  # Chinese transcription
```

### pipi_perception_detector (YOLO11n)
```python
# pipi_perception_detector/pipi_perception_detector/detector_node.py
from ultralytics import YOLO

class DetectorNode(Node):
    def __init__(self):
        super().__init__('detector_node')

        # Load TensorRT INT8 engine
        engine_path = str(Path.home() / "pipi/models/yolo11/yolo11n_int8.engine")
        self.model = YOLO(engine_path, task="detect")

    def image_callback(self, msg):
        # Detect objects (50+ FPS on Jetson)
        results = self.model.predict(image, verbose=False)
        for r in results[0].boxes:
            class_id = int(r.cls[0])
            confidence = float(r.conf[0])
            self.get_logger().info(f"检测到: {class_id} ({confidence:.2f})")
```

---

## 7. Troubleshooting

### Issue: "whisper_trt not found" on Jetson
```bash
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
pip3 install -e .
```

### Issue: "TensorRT not found" on Jetson
```bash
# TensorRT should be pre-installed with JetPack 6.x
python3 -c "import tensorrt; print(tensorrt.__version__)"

# If missing, reinstall:
sudo apt install tensorrt python3-libnvinfer-dev
```

### Issue: "Insufficient calibration data"
```bash
# Download more COCO images or add custom images
python3 scripts/prepare_calibration_data.py --coco --num-images 200
```

### Issue: "Out of memory during conversion"
```bash
# Set Jetson to max performance mode
sudo nvpmodel -m 0
sudo jetson_clocks

# Close other applications
# Retry conversion
```

---

## 8. Performance Expectations

After successful conversion on Jetson:

### Whisper base (multilingual)
- **Latency**: 400-500ms for 5-second audio
- **Language Support**: Chinese (中文) + 96 languages
- **Memory**: ~200-300 MB VRAM
- **Accuracy**: Same as original Whisper base

### YOLO11n INT8
- **FPS**: 50-60 @ 640x640
- **Latency**: ~16-20ms per frame
- **Memory**: ~600 MB VRAM
- **Accuracy**: Slight mAP decrease (1-2%) acceptable for 5x speedup

### Combined Voice + Vision Pipeline
- **Total VRAM**: ~900-1000 MB (leaves 7GB for LLM, SLAM, etc.)
- **Real-time capable**: ✅ Yes
- **Meets project targets**: ✅ Yes

---

## 9. Next Steps

1. ✅ **Done on development machine**:
   - Downloaded models
   - Exported ONNX
   - Updated conversion scripts for Chinese support

2. ⚠️ **TODO on Jetson Orin Nano Super**:
   - Transfer project to Jetson
   - Install whisper_trt
   - Run TensorRT conversions (both models)
   - Benchmark performance
   - Integrate into ROS 2 packages

3. 🔄 **Integration & Testing**:
   - Update `pipi_voice_asr` to use WhisperTRT engine
   - Update `pipi_perception_detector` to use YOLO11n INT8 engine
   - Test full voice + vision pipeline
   - Verify latency targets met

---

## 10. References

- [WhisperTRT GitHub](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [Ultralytics YOLO Documentation](https://docs.ultralytics.com/)
- [TensorRT INT8 Calibration Guide](https://docs.nvidia.com/deeplearning/tensorrt/developer-guide/index.html#int8-calibration)
- Project docs:
  - `scripts/README_MODEL_CONVERSION.md`
  - `QUICKSTART_MODEL_CONVERSION.md`
  - `docs/arch-voice-optimization.md`
  - `docs/spec-tech-stack-2025.md`

---

**Last Updated**: 2025-10-12
**Status**: Ready for Jetson conversion
