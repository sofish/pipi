#!/bin/bash

################################################################################
# WhisperTRT Installation Script for Jetson
################################################################################
#
# This script tries multiple approaches to get Whisper working with TensorRT
# on Jetson Orin Nano Super.
#
################################################################################

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  WhisperTRT Installation for Jetson${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

# Check CUDA installation
echo "Checking CUDA installation..."
if [ ! -d "/usr/local/cuda" ]; then
    echo -e "${RED}ERROR: CUDA not found at /usr/local/cuda${NC}"
    echo "Please install JetPack with CUDA support"
    exit 1
fi

export CUDA_HOME=/usr/local/cuda
export PATH=$CUDA_HOME/bin:$PATH
export LD_LIBRARY_PATH=$CUDA_HOME/lib64:$LD_LIBRARY_PATH

echo -e "${GREEN}✓ CUDA found at: $CUDA_HOME${NC}"
nvcc --version || echo -e "${YELLOW}⚠ nvcc not in PATH${NC}"
echo ""

################################################################################
# APPROACH 1: Install torch2trt with proper flags
################################################################################

echo -e "${YELLOW}[Approach 1] Installing torch2trt...${NC}"

cd /tmp
rm -rf torch2trt

git clone https://github.com/NVIDIA-AI-IOT/torch2trt.git
cd torch2trt

echo "Attempting torch2trt installation with build flags..."

# Try with proper CUDA flags
CUDA_HOME=/usr/local/cuda \
TORCH_CUDA_ARCH_LIST="8.7" \
python3 setup.py install --user 2>&1 | tee /tmp/torch2trt_install.log

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ torch2trt installed successfully${NC}"
    TORCH2TRT_OK=true
else
    echo -e "${RED}✗ torch2trt installation failed${NC}"
    echo "See log: /tmp/torch2trt_install.log"
    TORCH2TRT_OK=false
fi

echo ""

################################################################################
# APPROACH 2: Install whisper_trt (if torch2trt succeeded)
################################################################################

if [ "$TORCH2TRT_OK" = true ]; then
    echo -e "${YELLOW}[Approach 2] Installing whisper_trt...${NC}"

    cd /tmp
    rm -rf whisper_trt

    git clone https://github.com/NVIDIA-AI-IOT/whisper_trt.git
    cd whisper_trt

    CUDA_HOME=/usr/local/cuda python3 setup.py install --user 2>&1 | tee /tmp/whisper_trt_install.log

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ whisper_trt installed successfully${NC}"
        WHISPER_TRT_OK=true
    else
        echo -e "${RED}✗ whisper_trt installation failed${NC}"
        echo "See log: /tmp/whisper_trt_install.log"
        WHISPER_TRT_OK=false
    fi
else
    WHISPER_TRT_OK=false
fi

echo ""

################################################################################
# TEST INSTALLATION
################################################################################

echo -e "${YELLOW}Testing installation...${NC}"

if python3 -c "import torch2trt" 2>/dev/null; then
    echo -e "${GREEN}✓ torch2trt import successful${NC}"
else
    echo -e "${RED}✗ torch2trt import failed${NC}"
fi

if python3 -c "import whisper_trt" 2>/dev/null; then
    echo -e "${GREEN}✓ whisper_trt import successful${NC}"
    echo ""
    echo -e "${GREEN}SUCCESS: whisper_trt is ready to use!${NC}"
    exit 0
else
    echo -e "${RED}✗ whisper_trt import failed${NC}"
fi

echo ""

################################################################################
# FALLBACK: Provide alternative solutions
################################################################################

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  WhisperTRT Installation Failed${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""
echo "Don't worry! You have several alternatives:"
echo ""
echo -e "${YELLOW}Option 1: Use ONNX + TensorRT (Manual, but works)${NC}"
echo "  This bypasses whisper_trt and uses ONNX as intermediate format"
echo "  See: scripts/convert_whisper_onnx_trt.py"
echo ""
echo -e "${YELLOW}Option 2: Use PyTorch Whisper (Slower but functional)${NC}"
echo "  Your base.pt model already works with regular Whisper"
echo "  Latency: ~1-2s instead of <500ms"
echo "  Command: python3 -c 'import whisper; whisper.load_model(\"base\")'"
echo ""
echo -e "${YELLOW}Option 3: Use faster-whisper (CPU-optimized)${NC}"
echo "  pip install faster-whisper"
echo "  Faster than PyTorch, but not as fast as TensorRT"
echo ""
echo -e "${YELLOW}Option 4: Skip Whisper TensorRT for now${NC}"
echo "  Focus on YOLO conversion first"
echo "  Come back to Whisper optimization later"
echo ""
echo -e "${BLUE}============================================================${NC}"
echo ""
echo "Recommended: Use Option 2 (PyTorch) for now, optimize later"

exit 1
