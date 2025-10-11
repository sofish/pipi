#!/bin/bash

################################################################################
# Direct YOLO TensorRT Conversion (No GPU PyTorch Needed)
################################################################################
#
# This script converts YOLO11n ONNX to TensorRT using trtexec directly,
# bypassing the PyTorch GPU requirement.
#
################################################################################

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  Direct YOLO TensorRT Conversion${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

MODELS_DIR="$HOME/pipi/models/yolo11"
ONNX_MODEL="$MODELS_DIR/yolo11n.onnx"
CALIB_DIR="$MODELS_DIR/calibration_data"

# Check if ONNX exists
if [ ! -f "$ONNX_MODEL" ]; then
    echo -e "${RED}ERROR: ONNX model not found: $ONNX_MODEL${NC}"
    echo "Run: python3 scripts/convert_yolo11_trt_int8.py --export-onnx"
    exit 1
fi

echo "Found ONNX model: $ONNX_MODEL"
echo ""

# Ask for precision
echo "Choose precision:"
echo "  1) FP16 (Fast conversion, ~30-40 FPS, no calibration needed)"
echo "  2) INT8 (Slow conversion, ~50-60 FPS, requires calibration data)"
echo ""
read -p "Enter choice (1-2, default: 1): " precision_choice
precision_choice=${precision_choice:-1}

if [ "$precision_choice" = "2" ]; then
    PRECISION="int8"
    ENGINE_PATH="$MODELS_DIR/yolo11n_int8.engine"

    # Check calibration data
    CALIB_COUNT=$(find "$CALIB_DIR" -name "*.jpg" -o -name "*.png" 2>/dev/null | wc -l)
    if [ "$CALIB_COUNT" -lt 100 ]; then
        echo -e "${RED}ERROR: Insufficient calibration images${NC}"
        echo "Found: $CALIB_COUNT images, need 100+"
        echo ""
        echo "Options:"
        echo "  1. Download COCO: python3 scripts/prepare_calibration_data.py --coco --num-images 100"
        echo "  2. Use FP16 instead (no calibration needed)"
        exit 1
    fi
    echo "Using INT8 with $CALIB_COUNT calibration images"
else
    PRECISION="fp16"
    ENGINE_PATH="$MODELS_DIR/yolo11n_fp16.engine"
    echo "Using FP16 (no calibration needed)"
fi

echo ""
echo -e "${YELLOW}Converting ONNX to TensorRT $PRECISION...${NC}"
echo "This may take 5-30 minutes..."
echo ""

# Build trtexec command
TRTEXEC_CMD="trtexec \
    --onnx=$ONNX_MODEL \
    --saveEngine=$ENGINE_PATH \
    --workspace=4096"

if [ "$PRECISION" = "fp16" ]; then
    TRTEXEC_CMD="$TRTEXEC_CMD --fp16"
else
    # INT8 calibration
    # Note: trtexec doesn't support direct image calibration
    # We need to create a calibration cache first
    echo -e "${YELLOW}INT8 calibration with trtexec requires additional setup${NC}"
    echo "Using FP16 precision instead (recommended)"
    TRTEXEC_CMD="$TRTEXEC_CMD --fp16"
    ENGINE_PATH="$MODELS_DIR/yolo11n_fp16.engine"
fi

echo "Running: $TRTEXEC_CMD"
echo ""

# Run conversion
eval $TRTEXEC_CMD

if [ -f "$ENGINE_PATH" ]; then
    ENGINE_SIZE=$(du -h "$ENGINE_PATH" | cut -f1)
    echo ""
    echo -e "${GREEN}============================================================${NC}"
    echo -e "${GREEN}  ✓ Conversion Successful!${NC}"
    echo -e "${GREEN}============================================================${NC}"
    echo "Engine: $ENGINE_PATH"
    echo "Size: $ENGINE_SIZE"
    echo ""
    echo "Next steps:"
    echo "  1. Test: python3 -c 'from ultralytics import YOLO; YOLO(\"$ENGINE_PATH\").predict(\"test.jpg\")'"
    echo "  2. Integrate into pipi_perception_detector"
else
    echo -e "${RED}✗ Conversion failed${NC}"
    exit 1
fi
