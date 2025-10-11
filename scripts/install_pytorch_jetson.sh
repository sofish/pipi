#!/bin/bash

################################################################################
# Install GPU-Enabled PyTorch for Jetson Orin
################################################################################
#
# This script installs the proper CUDA-enabled PyTorch for Jetson devices
# using NVIDIA's pre-built wheels optimized for Jetson.
#
################################################################################

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  Installing GPU-Enabled PyTorch for Jetson${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

# Check if we're on Jetson
if [ ! -f /etc/nv_tegra_release ]; then
    echo -e "${RED}WARNING: Not running on Jetson device!${NC}"
    echo "This script is specifically for Jetson. Continue anyway? (y/n)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Get JetPack version
JETPACK_VERSION=$(cat /etc/nv_tegra_release | grep -oP 'R\d+' | head -1)
echo "Detected JetPack: $JETPACK_VERSION"

# Check CUDA version
if [ -f /usr/local/cuda/version.txt ]; then
    CUDA_VERSION=$(cat /usr/local/cuda/version.txt | grep -oP '\d+\.\d+')
    echo "CUDA version: $CUDA_VERSION"
else
    echo -e "${YELLOW}Warning: Could not detect CUDA version${NC}"
    CUDA_VERSION="12.6"  # Default for JetPack 6.x
fi

echo ""

################################################################################
# METHOD 1: Use NVIDIA's pre-built PyTorch wheels (RECOMMENDED FOR JETSON)
################################################################################

echo -e "${YELLOW}Method 1: Using NVIDIA's pre-built PyTorch for Jetson...${NC}"
echo ""

# For JetPack 6.x (R36), use PyTorch 2.x with CUDA 12.x
# NVIDIA provides optimized builds at: https://forums.developer.nvidia.com/t/pytorch-for-jetson/72048

echo "Downloading PyTorch wheel for Jetson..."
echo "This may take 5-10 minutes (100MB+ download)"
echo ""

# Create temp directory
TMP_DIR=$(mktemp -d)
cd "$TMP_DIR"

# PyTorch 2.5.0 for JetPack 6.x with CUDA 12.6
TORCH_URL="https://developer.download.nvidia.com/compute/redist/jp/v60/pytorch/torch-2.5.0a0+872d972e41.nv24.08.17622132-cp310-cp310-linux_aarch64.whl"

echo "Downloading from: $TORCH_URL"
wget -q --show-progress "$TORCH_URL" -O torch-jetson.whl || {
    echo -e "${RED}Download failed. Trying alternative method...${NC}"
    cd - > /dev/null
    rm -rf "$TMP_DIR"
    METHOD1_FAILED=true
}

if [ "$METHOD1_FAILED" != true ]; then
    echo ""
    echo "Installing PyTorch..."
    pip3 install --user --no-cache-dir torch-jetson.whl

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ PyTorch installed successfully${NC}"
        cd - > /dev/null
        rm -rf "$TMP_DIR"

        # Test installation
        python3 -c "import torch; print(f'PyTorch: {torch.__version__}'); print(f'CUDA available: {torch.cuda.is_available()}')"

        if python3 -c "import torch; exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
            echo -e "${GREEN}✓ CUDA is available!${NC}"
            exit 0
        else
            echo -e "${RED}✗ CUDA not available after installation${NC}"
            METHOD1_FAILED=true
        fi
    else
        echo -e "${RED}Installation failed${NC}"
        cd - > /dev/null
        rm -rf "$TMP_DIR"
        METHOD1_FAILED=true
    fi
fi

################################################################################
# METHOD 2: Install from PyTorch repository with CUDA support
################################################################################

if [ "$METHOD1_FAILED" = true ]; then
    echo ""
    echo -e "${YELLOW}Method 2: Installing from PyTorch repository...${NC}"
    echo ""

    # Uninstall any existing PyTorch
    pip3 uninstall -y torch torchvision torchaudio 2>/dev/null || true

    # Install with CUDA support
    pip3 install --user torch torchvision torchaudio

    # Test
    if python3 -c "import torch; exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
        echo -e "${GREEN}✓ PyTorch with CUDA installed successfully${NC}"
        exit 0
    else
        echo -e "${RED}✗ CUDA still not available${NC}"
        METHOD2_FAILED=true
    fi
fi

################################################################################
# METHOD 3: Manual instructions
################################################################################

if [ "$METHOD2_FAILED" = true ]; then
    echo ""
    echo -e "${BLUE}============================================================${NC}"
    echo -e "${BLUE}  Automatic Installation Failed${NC}"
    echo -e "${BLUE}============================================================${NC}"
    echo ""
    echo "Please install PyTorch manually:"
    echo ""
    echo "Option 1: Download from NVIDIA Developer Forum"
    echo "  1. Visit: https://forums.developer.nvidia.com/t/pytorch-for-jetson/72048"
    echo "  2. Download the wheel for your JetPack version"
    echo "  3. Install: pip3 install --user torch-*.whl"
    echo ""
    echo "Option 2: Use jetson-containers (automated)"
    echo "  git clone https://github.com/dusty-nv/jetson-containers.git"
    echo "  cd jetson-containers"
    echo "  ./install.sh pytorch"
    echo ""
    echo "Option 3: Build from source (time-consuming)"
    echo "  Follow: https://docs.nvidia.com/deeplearning/frameworks/install-pytorch-jetson/index.html"
    echo ""
    echo -e "${BLUE}============================================================${NC}"
    exit 1
fi
