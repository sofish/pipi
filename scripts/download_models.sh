#!/bin/bash
# ============================================================
# Model Download Script for pipi Robot
# Downloads all required ML models
# Uses Tsinghua mirrors for faster downloads in China
# ============================================================

set -e

MODEL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/models"
echo "Downloading models to: $MODEL_DIR"
echo "================================================"

# Check for required tools
command -v wget >/dev/null 2>&1 || { echo "Error: wget not found. Install with: sudo apt install wget"; exit 1; }
command -v huggingface-cli >/dev/null 2>&1 || { echo "Warning: huggingface-cli not found. Install with: pip install -U huggingface_hub"; }
command -v python3 >/dev/null 2>&1 || { echo "Error: python3 not found."; exit 1; }

# ============================================================
# Wake Word Model (openWakeWord)
# Custom model from HikingCtrl/pipi_wakeword
# ============================================================
echo ""
echo "[1/6] Downloading wake word model..."
mkdir -p "$MODEL_DIR/wake_word"
if [ ! -f "$MODEL_DIR/wake_word/hey_pipi.onnx" ]; then
    echo "Downloading custom hey_pipi wake word model..."
    wget -O "$MODEL_DIR/wake_word/hey_pipi.onnx" \
        "https://huggingface.co/HikingCtrl/pipi_wakeword/resolve/main/hey_pipi.onnx" || \
        echo "Warning: Failed to download hey_pipi.onnx. You may need to train a custom model."
else
    echo "hey_pipi.onnx already exists, skipping."
fi

# ============================================================
# Whisper ASR Model (WhisperTRT)
# TensorRT-optimized Whisper base.en
# ============================================================
echo ""
echo "[2/6] Setting up Whisper ASR model directory..."
mkdir -p "$MODEL_DIR/whisper_trt"
echo "WhisperTRT models require TensorRT conversion in container."
echo "Follow: https://github.com/NVIDIA-AI-IOT/whisper_trt"
echo "Run conversion after container is built:"
echo "  docker exec pp-voice-asr bash -c 'cd /workspace && python3 convert_whisper.py --model base.en'"

# ============================================================
# Qwen2.5 LLM Model
# 0.5B INT4 quantized for local inference
# ============================================================
echo ""
echo "[3/6] Downloading Qwen2.5-0.5B INT4 model..."
mkdir -p "$MODEL_DIR/qwen2.5"
if [ ! -d "$MODEL_DIR/qwen2.5/qwen2.5-0.5b-instruct-int4" ]; then
    if command -v huggingface-cli >/dev/null 2>&1; then
        echo "Downloading from Hugging Face..."
        export HF_ENDPOINT=https://hf-mirror.com  # Use mirror for faster downloads in China
        huggingface-cli download Qwen/Qwen2.5-0.5B-Instruct-GPTQ-Int4 \
            --local-dir "$MODEL_DIR/qwen2.5/qwen2.5-0.5b-instruct-int4" \
            --local-dir-use-symlinks False
    else
        echo "Warning: huggingface-cli not found. Install with:"
        echo "  pip install -U huggingface_hub"
        echo "Then run this script again."
    fi
else
    echo "Qwen2.5-0.5B INT4 already exists, skipping."
fi

# ============================================================
# Kokoro TTS Model
# 82M parameter TTS model (primary TTS)
# ============================================================
echo ""
echo "[4/6] Downloading Kokoro-82M TTS model..."
mkdir -p "$MODEL_DIR/tts/kokoro-82m"
if [ ! -d "$MODEL_DIR/tts/kokoro-82m/voices" ]; then
    if command -v huggingface-cli >/dev/null 2>&1; then
        echo "Downloading from Hugging Face..."
        export HF_ENDPOINT=https://hf-mirror.com
        huggingface-cli download hexgrad/Kokoro-82M \
            --local-dir "$MODEL_DIR/tts/kokoro-82m" \
            --local-dir-use-symlinks False
    else
        echo "Warning: huggingface-cli not found."
    fi
else
    echo "Kokoro-82M already exists, skipping."
fi

# ============================================================
# YOLO11n Model
# Detection model - will be converted to TensorRT INT8
# ============================================================
echo ""
echo "[5/6] Downloading YOLO11n model..."
mkdir -p "$MODEL_DIR/yolo11"
if [ ! -f "$MODEL_DIR/yolo11/yolo11n.pt" ]; then
    echo "Downloading YOLO11n PyTorch model..."
    python3 -c "from ultralytics import YOLO; YOLO('yolo11n.pt')" || \
        echo "Warning: Failed to download YOLO11n. Install ultralytics: pip install ultralytics"
    if [ -f "yolo11n.pt" ]; then
        mv yolo11n.pt "$MODEL_DIR/yolo11/yolo11n.pt"
        echo "YOLO11n downloaded successfully."
    fi
else
    echo "yolo11n.pt already exists."
fi

# TensorRT conversion (requires Jetson with TensorRT)
if [ ! -f "$MODEL_DIR/yolo11/yolo11n_int8.engine" ]; then
    echo ""
    echo "TensorRT INT8 conversion must be done on Jetson device:"
    echo "  cd $MODEL_DIR/yolo11"
    echo "  python3 -c \"from ultralytics import YOLO; YOLO('yolo11n.pt').export(format='engine', int8=True, data='coco128.yaml')\""
    echo "  # Calibration dataset (coco128.yaml) required for INT8 quantization"
else
    echo "yolo11n_int8.engine already exists."
fi

# ============================================================
# OSNet ReID Model
# Person re-identification (lightweight x0.25 variant)
# ============================================================
echo ""
echo "[6/6] Downloading OSNet-x0.25 ReID model..."
mkdir -p "$MODEL_DIR/osnet"
if [ ! -f "$MODEL_DIR/osnet/osnet_x0_25_msmt17.pth" ]; then
    echo "Downloading from OSNet pretrained models..."
    # Using torchreid pretrained models
    wget -O "$MODEL_DIR/osnet/osnet_x0_25_msmt17.pth" \
        "https://drive.google.com/uc?export=download&id=1vduhq5DpN2q1g4fYEZfPI17MJeh9qyrA" || \
        echo "Warning: Failed to download OSNet. Alternative: https://github.com/KaiyangZhou/deep-person-reid"
else
    echo "osnet_x0_25_msmt17.pth already exists, skipping."
fi

# ============================================================
# Summary
# ============================================================
echo ""
echo "================================================"
echo "Model Download Summary:"
echo "================================================"
echo "✓ Wake Word:  $MODEL_DIR/wake_word/"
echo "✓ Whisper:    $MODEL_DIR/whisper_trt/ (requires TensorRT conversion)"
echo "✓ Qwen2.5:    $MODEL_DIR/qwen2.5/"
echo "✓ Kokoro TTS: $MODEL_DIR/tts/kokoro-82m/"
echo "✓ YOLO11n:    $MODEL_DIR/yolo11/ (requires TensorRT conversion)"
echo "✓ OSNet ReID: $MODEL_DIR/osnet/"
echo ""
echo "Next Steps:"
echo "1. Convert WhisperTRT: See docs/arch-voice-optimization.md"
echo "2. Convert YOLO11n to TensorRT INT8 on Jetson (requires calibration)"
echo "3. Update model paths in package configs (pipi_*/config/)"
echo ""
echo "Note: Total model size ~3-4GB. Ensure sufficient disk space."
