# WhisperTRT ASR Container

This container uses NVIDIA's WhisperTRT for TensorRT-optimized speech recognition on Jetson.

## Performance

WhisperTRT provides ~3x speedup and 60% less memory usage compared to standard whisper.cpp on Jetson Orin Nano:

- **Model**: base.en
- **Latency**: <500ms for 5-second audio clips
- **Memory**: ~1.2GB vs ~3GB for PyTorch Whisper
- **Throughput**: 3x faster inference

## Build Options

### Option 1: Custom Build (Recommended)

Build from source using the provided Dockerfile:

```bash
docker compose build voice-asr
```

This gives you full control over the ROS 2 integration.

### Option 2: Use Pre-built Container (Quick Start)

Alternatively, use dustynv's pre-built container. Edit `docker-compose.yml`:

```yaml
voice-asr:
  image: dustynv/whisper:trt-r36.2.0  # Use TensorRT variant
  container_name: pipi-voice-asr
  runtime: nvidia
  # ... rest of config
```

**Note**: The pre-built container may require adapting to the ROS 2 interface.

## Model Conversion

WhisperTRT requires converting Whisper models to TensorRT engines:

```bash
# Inside the container
cd /opt/whisper_trt
python3 export_trt.py \
  --model base.en \
  --output /models/whisper_trt/base_en.engine \
  --fp16  # Use FP16 precision for speed

# For smaller models (faster but less accurate):
# --model tiny.en

# For better accuracy (slower):
# --model small.en
```

## Supported Models

| Model | Size | Speed | Accuracy | VRAM |
|-------|------|-------|----------|------|
| tiny.en | 75M | Fastest | Good | ~500MB |
| base.en | 125M | **Recommended** | Better | ~1.2GB |
| small.en | 244M | Slower | Best | ~2GB |

## ROS 2 Interface

### Published Topics

- `/voice/transcription` (std_msgs/String) - Transcribed text
- `/voice/asr/status` (std_msgs/String) - ASR status (idle, listening, processing)

### Subscribed Topics

- `/audio/raw` (audio_common_msgs/AudioData) - Raw audio input
- `/wake_word/detected` (std_msgs/Bool) - Trigger from wake word

### Parameters

- `model_path`: Path to TensorRT engine file
- `language`: Language code (default: "en")
- `vad_enabled`: Voice activity detection (default: true)
- `max_duration`: Maximum audio duration in seconds (default: 30)

## Configuration

Edit `config/whisper/whisper_trt_params.yaml`:

```yaml
whisper_trt_node:
  ros__parameters:
    model_path: "/models/whisper_trt/base_en.engine"
    language: "en"
    vad_enabled: true
    vad_threshold: 0.5
    beam_size: 5
    best_of: 5
    temperature: 0.0
```

## Benchmarking

Run benchmark inside container:

```bash
# Benchmark with test audio
python3 /opt/whisper_trt/benchmark.py \
  --model /models/whisper_trt/base_en.engine \
  --audio /workspace/test_audio.wav

# Expected output (Jetson Orin Nano):
# RTF (Real-Time Factor): ~0.15 (6.6x faster than real-time)
# Latency: ~450ms for 5s audio
# Memory: ~1.2GB VRAM
```

## Troubleshooting

### Issue: TensorRT engine build fails

```bash
# Ensure TensorRT version matches
dpkg -l | grep tensorrt

# Should show TensorRT 8.6.x for JetPack 6.0
```

### Issue: Audio quality poor

```bash
# Check sample rate
ros2 topic echo /audio/raw --once

# WhisperTRT expects 16kHz mono
# Adjust in config/whisper/audio_config.yaml:
sample_rate: 16000
channels: 1
```

### Issue: High latency

```bash
# Use smaller model
WHISPER_MODEL=tiny.en

# Or reduce beam search
beam_size: 1
best_of: 1
```

## References

- [whisper_trt GitHub](https://github.com/NVIDIA-AI-IOT/whisper_trt)
- [Jetson AI Lab Whisper Tutorial](https://www.jetson-ai-lab.com/tutorial_whisper.html)
- [OpenAI Whisper](https://github.com/openai/whisper)
