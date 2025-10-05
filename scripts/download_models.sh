#!/bin/bash
# ============================================================
# Model Download Script for pipi Robot
# Downloads all required ML models
# ============================================================

set -e

MODEL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/models"
echo "Downloading models to: $MODEL_DIR"

# ============================================================
# Wake Word Model (openWakeWord)
# ============================================================
echo "Downloading wake word model..."
mkdir -p "$MODEL_DIR/wake_word"
# TODO: Add download command for hey_pipi.onnx
# wget -O "$MODEL_DIR/wake_word/hey_pipi.onnx" <URL>

# ============================================================
# Whisper ASR Model (WhisperTRT)
# ============================================================
echo "Downloading Whisper ASR model..."
mkdir -p "$MODEL_DIR/whisper_trt"
# TODO: Add download/conversion for WhisperTRT base.en
# Follow: https://github.com/NVIDIA-AI-IOT/whisper_trt

# ============================================================
# Qwen2.5 LLM Model
# ============================================================
echo "Downloading Qwen2.5-0.5B INT4 model..."
mkdir -p "$MODEL_DIR/qwen2.5"
# TODO: Add download command
# huggingface-cli download Qwen/Qwen2.5-0.5B-Instruct-GPTQ-Int4 --local-dir "$MODEL_DIR/qwen2.5/qwen2.5-0.5b-instruct-int4"

# ============================================================
# Kokoro TTS Model
# ============================================================
echo "Downloading Kokoro-82M TTS model..."
mkdir -p "$MODEL_DIR/tts"
# TODO: Add download command
# huggingface-cli download hexgrad/Kokoro-82M --local-dir "$MODEL_DIR/tts/kokoro-82m"

# ============================================================
# YOLO11n Model
# ============================================================
echo "Downloading and converting YOLO11n to TensorRT INT8..."
mkdir -p "$MODEL_DIR/yolo11"
# TODO: Add download and TensorRT conversion
# python3 -c "from ultralytics import YOLO; YOLO('yolo11n.pt').export(format='engine', int8=True)"
# mv yolo11n_int8.engine "$MODEL_DIR/yolo11/yolo11n_int8.engine"

# ============================================================
# OSNet ReID Model
# ============================================================
echo "Downloading OSNet-x0.25 model..."
mkdir -p "$MODEL_DIR/osnet"
# TODO: Add download command
# wget -O "$MODEL_DIR/osnet/osnet_x0_25.pth" <URL>

echo "Model download complete!"
echo "Note: Some models require manual conversion. See comments in this script."
