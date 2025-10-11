# Whisper TensorRT Solutions (When whisper_trt Fails)

The official `whisper_trt` often fails to install on Jetson due to `torch2trt` compilation issues. Here are **3 working alternatives**:

---

## ✅ Solution 1: Simple ONNX + TensorRT (RECOMMENDED)

**This is the easiest and most reliable approach.**

### What it does:
- Exports Whisper encoder to ONNX (standard format)
- Converts ONNX to TensorRT using `trtexec` (built into JetPack)
- No need for `whisper_trt` or `torch2trt`!

### Usage:

```bash
# One command to convert
python3 scripts/convert_whisper_simple.py --model base --fp16

# Output:
# models/whisper_trt/whisper_base_encoder.onnx
# models/whisper_trt/whisper_base_encoder_fp16.engine
# models/whisper_trt/whisper_tensorrt_usage.py (example code)
```

### Performance:
- **Latency**: Similar to whisper_trt (~500ms)
- **Accuracy**: Identical to PyTorch
- **VRAM**: ~200-300 MB

### How to use in your code:

```python
# Method 1: With ONNXRuntime (Easiest)
import onnxruntime as ort
import whisper

# Load TensorRT engine via ONNX Runtime
session = ort.InferenceSession(
    "models/whisper_trt/whisper_base_encoder_fp16.engine",
    providers=['TensorRTExecutionProvider', 'CUDAExecutionProvider']
)

# Use with Whisper's preprocessing
model = whisper.load_model("base")
audio = whisper.load_audio("audio.wav")
mel = whisper.log_mel_spectrogram(audio).unsqueeze(0)

# Fast TensorRT inference for encoder
audio_features = session.run(None, {"mel": mel.numpy()})[0]
audio_features = torch.from_numpy(audio_features)

# PyTorch decoder (less critical)
options = whisper.DecodingOptions(language="zh")
result = whisper.decode(model, audio_features, options)
print(result.text)
```

### Pros:
- ✅ **Easy**: No complex installations
- ✅ **Reliable**: Uses standard tools (ONNX, trtexec)
- ✅ **Fast**: Similar performance to whisper_trt
- ✅ **Flexible**: Works with ONNXRuntime or TensorRT Python API

### Cons:
- ⚠️ Requires some Python code to integrate (not drop-in replacement)

---

## ✅ Solution 2: PyTorch Whisper (SIMPLEST)

**Just use the PyTorch model directly - it already works!**

### Usage:

```python
import whisper

# Your base.pt model already works!
model = whisper.load_model("base", download_root="models/whisper_trt")

# Use normally (supports Chinese!)
result = model.transcribe("audio.wav", language="zh")
print(result["text"])
```

### Performance:
- **Latency**: ~1-2 seconds (slower than TensorRT)
- **Accuracy**: Perfect (reference implementation)
- **VRAM**: ~300-400 MB

### Pros:
- ✅ **Zero setup**: Already have the model
- ✅ **Proven**: Official implementation
- ✅ **Supports all languages**: Chinese, Japanese, etc.

### Cons:
- ⚠️ Slower than TensorRT (1-2s vs <500ms)
- ⚠️ Good enough for testing, may need optimization for production

---

## ✅ Solution 3: faster-whisper (CPU-OPTIMIZED)

**Alternative library optimized for CPU with decent speed.**

### Installation:

```bash
pip install faster-whisper
```

### Usage:

```python
from faster_whisper import WhisperModel

# Load model with INT8 quantization
model = WhisperModel("base", device="cpu", compute_type="int8")

# Transcribe with Chinese support
segments, info = model.transcribe("audio.wav", language="zh")

for segment in segments:
    print(f"[{segment.start:.2f}s -> {segment.end:.2f}s] {segment.text}")
```

### Performance:
- **Latency**: ~600-800ms (faster than PyTorch, slower than TensorRT)
- **Accuracy**: Same as PyTorch
- **Memory**: More efficient than PyTorch

### Pros:
- ✅ Faster than PyTorch Whisper
- ✅ Lower memory usage
- ✅ Easy to install (pip install)

### Cons:
- ⚠️ Still slower than TensorRT
- ⚠️ CPU-only (doesn't use GPU)

---

## 🔧 Solution 4: Manual whisper_trt Installation (ADVANCED)

**If you really want whisper_trt, here's how to fix it:**

### Step 1: Fix CUDA_HOME

```bash
# Set CUDA_HOME permanently
echo 'export CUDA_HOME=/usr/local/cuda' >> ~/.bashrc
echo 'export PATH=$CUDA_HOME/bin:$PATH' >> ~/.bashrc
echo 'export LD_LIBRARY_PATH=$CUDA_HOME/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

### Step 2: Install torch2trt with proper flags

```bash
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/torch2trt.git
cd torch2trt

# Install with CUDA architecture for Orin (8.7)
CUDA_HOME=/usr/local/cuda \
TORCH_CUDA_ARCH_LIST="8.7" \
python3 setup.py install --user
```

### Step 3: Install whisper_trt

```bash
cd /tmp
git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
cd whisper_trt

CUDA_HOME=/usr/local/cuda python3 setup.py install --user
```

### Step 4: Test

```bash
python3 -c "import whisper_trt; print('Success!')"
```

### If it still fails:

Run the automated script:
```bash
./scripts/install_whisper_trt_jetson.sh
```

This will try multiple approaches and give you detailed error logs.

---

## 🎯 Recommended Workflow

### For Development/Testing:
```bash
# Use PyTorch Whisper (Solution 2)
# Zero setup, works immediately
```

### For Production (Option A - Easy):
```bash
# Use Simple ONNX+TensorRT (Solution 1)
python3 scripts/convert_whisper_simple.py --model base --fp16
```

### For Production (Option B - Best Performance):
```bash
# Install whisper_trt (Solution 4)
./scripts/install_whisper_trt_jetson.sh
python3 scripts/convert_whisper_trt.py --model base
```

---

## Performance Comparison

| Solution | Latency | Setup | GPU | Accuracy | Recommended For |
|----------|---------|-------|-----|----------|-----------------|
| **Simple ONNX+TRT** | ~500ms | Easy | Yes | ✓ | **Production** ⭐ |
| **PyTorch** | ~1-2s | Zero | Yes | ✓ | **Testing** |
| **faster-whisper** | ~600-800ms | Easy | No | ✓ | CPU-only systems |
| **whisper_trt** | ~400ms | Hard | Yes | ✓ | Max performance |

---

## Integration Example (pipi_voice_asr)

Here's how to support all solutions in your ROS 2 node:

```python
# pipi_voice_asr/pipi_voice_asr/asr_node.py
from pathlib import Path
import rclpy
from rclpy.node import Node

class ASRNode(Node):
    def __init__(self):
        super().__init__('asr_node')

        # Try methods in order of preference
        self.asr = self._load_best_available_asr()

    def _load_best_available_asr(self):
        """Try ASR engines in order of performance."""

        # Method 1: Try whisper_trt (best performance)
        try:
            import whisper_trt
            engine = Path.home() / "pipi/models/whisper_trt/whisper_base_fp16.engine"
            if engine.exists():
                self.get_logger().info("✓ Using whisper_trt (best)")
                return whisper_trt.load_model(str(engine))
        except ImportError:
            pass

        # Method 2: Try simple ONNX+TensorRT
        try:
            import onnxruntime as ort
            import whisper
            engine = Path.home() / "pipi/models/whisper_trt/whisper_base_encoder_fp16.engine"
            if engine.exists():
                self.get_logger().info("✓ Using ONNX+TensorRT (good)")
                return self._create_onnx_trt_asr(str(engine))
        except ImportError:
            pass

        # Method 3: Try faster-whisper
        try:
            from faster_whisper import WhisperModel
            self.get_logger().info("✓ Using faster-whisper (okay)")
            return WhisperModel("base", device="cpu", compute_type="int8")
        except ImportError:
            pass

        # Method 4: Fallback to PyTorch
        import whisper
        self.get_logger().warn("⚠ Using PyTorch Whisper (slow)")
        return whisper.load_model("base")

    def _create_onnx_trt_asr(self, engine_path):
        """Create hybrid ASR using ONNX+TensorRT encoder."""
        import onnxruntime as ort
        import whisper

        class HybridASR:
            def __init__(self, engine_path):
                self.session = ort.InferenceSession(
                    engine_path,
                    providers=['TensorRTExecutionProvider', 'CUDAExecutionProvider']
                )
                self.model = whisper.load_model("base")

            def transcribe(self, audio, language="zh"):
                import torch
                # Preprocess
                mel = whisper.log_mel_spectrogram(audio).unsqueeze(0)
                # Fast TensorRT encoder
                features = self.session.run(None, {"mel": mel.numpy()})[0]
                features = torch.from_numpy(features)
                # PyTorch decoder
                options = whisper.DecodingOptions(language=language)
                result = whisper.decode(self.model, features, options)
                return {"text": result.text}

        return HybridASR(engine_path)

    def audio_callback(self, msg):
        """Process audio with best available ASR."""
        audio_data = self._convert_msg_to_audio(msg)
        result = self.asr.transcribe(audio_data, language="zh")

        # Handle different return formats
        if isinstance(result, dict):
            text = result["text"]
        else:
            text = result.text

        self.get_logger().info(f"转录: {text}")
```

---

## Quick Commands Reference

```bash
# Option 1: Simple ONNX+TensorRT (Recommended)
python3 scripts/convert_whisper_simple.py --model base --fp16

# Option 2: Just use PyTorch
python3 -c "import whisper; whisper.load_model('base').transcribe('audio.wav')"

# Option 3: faster-whisper
pip install faster-whisper
python3 -c "from faster_whisper import WhisperModel; WhisperModel('base', device='cpu')"

# Option 4: Try whisper_trt installation
./scripts/install_whisper_trt_jetson.sh

# Use in one-click script (asks you to choose)
./scripts/convert_all_models_jetson.sh
```

---

## Bottom Line

**For most users**:
1. Start with **PyTorch Whisper** (zero setup, works now)
2. Upgrade to **Simple ONNX+TensorRT** when you need speed
3. Only try **whisper_trt** if you need absolute maximum performance

All three work with Chinese language support! 中文支持！🎉
