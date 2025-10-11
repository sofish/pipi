# Quick Start: Model Conversion for pipi Robot

This guide helps you quickly convert WhisperTRT and YOLO11n models to TensorRT format.

## 📋 Prerequisites Checklist

- [ ] Jetson Orin Nano Super with JetPack 6.x installed
- [ ] Python 3.8+ with pip
- [ ] 5GB+ free storage space
- [ ] Internet connection (for downloading models)

## 🚀 Quick Start (5 minutes to start conversion)

### Step 1: Install Dependencies

```bash
# Configure pip to use Tsinghua mirror (faster in China)
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# Install required packages
pip install torch torchvision ultralytics openai-whisper opencv-python numpy tensorrt

# Install WhisperTRT
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt
pip install -e .
cd ~/pipi
```

### Step 2: Convert WhisperTRT (5-10 minutes)

```bash
# Single command - download, convert, and benchmark
python3 scripts/convert_whisper_trt.py --model base.en --benchmark
```

**Expected output:**
```
✓ Model base.en downloaded successfully
✓ TensorRT engine created: models/whisper_trt/whisper_base_en_fp16.engine
Average latency: 450ms ± 50ms
Target: <500ms (✓)
✓ Performance target met!
```

### Step 3: Convert YOLO11n INT8 (20-30 minutes)

```bash
# Full pipeline - download, calibrate, convert, benchmark
python3 scripts/convert_yolo11_trt_int8.py --all --benchmark
```

**What happens:**
1. Downloads YOLO11n model (~6MB)
2. Downloads COCO validation images for calibration (~1GB, one-time)
3. Exports to ONNX (~12MB)
4. Calibrates INT8 quantization (10-20 min) ⏳
5. Builds TensorRT engine (~5MB)
6. Runs benchmark

**Expected output:**
```
✓ YOLO11n model downloaded
✓ 100 COCO images copied for calibration
✓ ONNX export complete
✓ TensorRT INT8 engine created: models/yolo11/yolo11n_int8.engine
Average inference time: 18.5ms ± 2.1ms
FPS: 54.1
Target: ≥50 FPS (✓)
✓ Performance target met!
```

## ✅ Verification

After conversion, verify models exist:

```bash
# Check WhisperTRT engine
ls -lh models/whisper_trt/whisper_base_en_fp16.engine

# Check YOLO11n engine
ls -lh models/yolo11/yolo11n_int8.engine

# Expected output:
# -rw-rw-r-- 1 sofish sofish 145M ... whisper_base_en_fp16.engine
# -rw-rw-r-- 1 sofish sofish 5.2M ... yolo11n_int8.engine
```

## 🎯 Next Steps

1. **Test models independently:**
   ```bash
   # Test WhisperTRT
   python3 -c "
   import whisper_trt
   asr = whisper_trt.load_model('models/whisper_trt/whisper_base_en_fp16.engine')
   print('✓ WhisperTRT loaded successfully')
   "

   # Test YOLO11n
   python3 -c "
   from ultralytics import YOLO
   model = YOLO('models/yolo11/yolo11n_int8.engine')
   print('✓ YOLO11n loaded successfully')
   "
   ```

2. **Integrate into ROS 2 packages:**
   - Update `pipi_voice_asr` to use WhisperTRT engine
   - Update `pipi_perception_detector` to use YOLO11n engine
   - See `scripts/README_MODEL_CONVERSION.md` for integration code

3. **Test in ROS 2 pipeline:**
   ```bash
   # Build ROS 2 packages
   colcon build --packages-select pipi_voice_asr pipi_perception_detector

   # Test ASR node
   ros2 run pipi_voice_asr asr_node

   # Test detector node
   ros2 run pipi_perception_detector detector_node
   ```

## 🔧 Troubleshooting

### Issue: "pip install fails"
**Solution:** Check internet connection, try without mirror:
```bash
pip install --no-cache-dir torch ultralytics
```

### Issue: "whisper_trt not found"
**Solution:** Reinstall whisper_trt:
```bash
cd /tmp && git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt && pip install -e .
```

### Issue: "TensorRT conversion fails"
**Solution:** Check TensorRT installation:
```bash
python3 -c "import tensorrt; print(tensorrt.__version__)"
# Should print: 8.6.x or higher

# If missing:
sudo apt install tensorrt python3-libnvinfer-dev
```

### Issue: "INT8 accuracy too low"
**Solution:** Use more diverse calibration images:
```bash
# Add custom images from your deployment environment
python3 scripts/prepare_calibration_data.py --from-dir /path/to/your/images

# Reconvert
python3 scripts/convert_yolo11_trt_int8.py --convert-trt --force
```

### Issue: "Out of memory during conversion"
**Solution:** Close other applications and try again:
```bash
# Set Jetson to max performance mode
sudo nvpmodel -m 0
sudo jetson_clocks

# Retry conversion
python3 scripts/convert_yolo11_trt_int8.py --convert-trt --force
```

## 📚 Detailed Documentation

For more details, see:
- `scripts/README_MODEL_CONVERSION.md` - Complete conversion guide
- `docs/arch-voice-optimization.md` - Voice pipeline optimization
- `docs/spec-tech-stack-2025.md` - Technology stack details

## ⏱️ Time Estimates

| Task | Time | Network | Computation |
|------|------|---------|-------------|
| Install dependencies | 5-10 min | Required | Light |
| Convert WhisperTRT | 5-10 min | Required | Medium |
| Download calibration data | 5-15 min | Required | Light |
| Convert YOLO11n INT8 | 20-30 min | Optional | Heavy |
| **Total** | **35-65 min** | ~1.2GB download | GPU intensive |

## 💡 Tips

1. **Run overnight**: INT8 calibration is slow, consider running overnight
2. **Use cached data**: Calibration images are reused, only download once
3. **Test on device**: Always run INT8 calibration on target Jetson device
4. **Monitor resources**: Use `jtop` to monitor GPU/CPU usage during conversion
5. **Save engines**: TensorRT engines are device-specific, back them up after conversion

## 📝 Summary

**You've successfully converted:**
- ✅ WhisperTRT base.en (FP16) → 3x faster ASR
- ✅ YOLO11n (INT8) → 5x faster object detection

**Performance achieved:**
- ASR latency: <500ms ✓
- Detection FPS: ≥50 FPS ✓

**Ready for integration into pipi robot! 🤖**
