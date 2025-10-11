#!/bin/bash

################################################################################
# ONE-CLICK MODEL CONVERSION SCRIPT FOR JETSON ORIN NANO SUPER
################################################################################
#
# This script converts:
#   1. Whisper base (multilingual) to TensorRT FP16
#   2. YOLO11n to TensorRT INT8 (with calibration)
#
# USAGE:
#   ./scripts/convert_all_models_jetson.sh
#
# OR run step by step (see sections below)
#
# REQUIREMENTS:
#   - Jetson Orin Nano Super with JetPack 6.x
#   - Python 3.8+
#   - ~5GB free disk space
#   - Internet connection (for downloads)
#
# ESTIMATED TIME:
#   - Whisper: 5-10 minutes
#   - YOLO calibration data: 10-30 minutes (COCO download is ~1GB)
#   - YOLO conversion: 20-30 minutes
#   - Total: 35-70 minutes
#
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project paths
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
MODELS_DIR="$PROJECT_ROOT/models"
WHISPER_DIR="$MODELS_DIR/whisper_trt"
YOLO_DIR="$MODELS_DIR/yolo11"
CALIB_DIR="$YOLO_DIR/calibration_data"

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  Jetson Model Conversion Script${NC}"
echo -e "${BLUE}============================================================${NC}"
echo "Project root: $PROJECT_ROOT"
echo "Models directory: $MODELS_DIR"
echo ""

################################################################################
# STEP 0: PRE-FLIGHT CHECKS
################################################################################

echo -e "${YELLOW}[STEP 0] Pre-flight checks...${NC}"

# Check if we're on Jetson
if [ ! -f /etc/nv_tegra_release ]; then
    echo -e "${RED}WARNING: Not running on Jetson device!${NC}"
    echo "TensorRT engines are device-specific. Continue anyway? (y/n)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check Python packages
echo "Checking Python packages..."
python3 -c "import torch" 2>/dev/null || { echo -e "${RED}ERROR: PyTorch not installed${NC}"; exit 1; }
python3 -c "import whisper" 2>/dev/null || { echo -e "${RED}ERROR: openai-whisper not installed${NC}"; exit 1; }
python3 -c "from ultralytics import YOLO" 2>/dev/null || { echo -e "${RED}ERROR: ultralytics not installed${NC}"; exit 1; }
python3 -c "import tensorrt" 2>/dev/null || { echo -e "${RED}ERROR: TensorRT not installed${NC}"; exit 1; }

echo -e "${GREEN}✓ All dependencies installed${NC}"
echo ""

################################################################################
# STEP 1: WHISPER MODEL CONVERSION (TensorRT FP16)
################################################################################
#
# MANUAL INSTRUCTIONS:
#
# Whisper conversion has two main approaches:
#
# APPROACH A: Using Ultralytics (Simpler, but limited control)
#   python3 -c "
#   from ultralytics import YOLO
#   # Note: Ultralytics doesn't directly support Whisper, skip to approach B
#   "
#
# APPROACH B: Using TensorRT Python API (More control)
#   This is what we implement below
#
# APPROACH C: Using whisper_trt (NVIDIA's official tool)
#   Requires torch2trt which needs CUDA compilation
#   More complex setup, but best performance
#
# We'll use APPROACH B with fallback manual instructions for APPROACH C
#
################################################################################

echo -e "${YELLOW}[STEP 1] Converting Whisper base (multilingual) to TensorRT FP16...${NC}"

WHISPER_PT="$WHISPER_DIR/base.pt"
WHISPER_ENGINE="$WHISPER_DIR/whisper_base_fp16.engine"

if [ -f "$WHISPER_ENGINE" ]; then
    echo -e "${GREEN}✓ Whisper TensorRT engine already exists: $WHISPER_ENGINE${NC}"
    echo "Skip conversion? (y/n, default: y)"
    read -r skip_whisper
    skip_whisper=${skip_whisper:-y}
    if [[ "$skip_whisper" =~ ^[Yy]$ ]]; then
        echo "Skipping Whisper conversion"
    else
        rm -f "$WHISPER_ENGINE"
    fi
fi

if [ ! -f "$WHISPER_ENGINE" ]; then
    echo "Attempting automatic Whisper conversion..."
    echo ""
    echo "Choose Whisper conversion method:"
    echo "  1) Simple ONNX+TensorRT (Recommended, no whisper_trt needed)"
    echo "  2) Try whisper_trt installation (Complex, may fail)"
    echo "  3) Skip Whisper TensorRT (Use PyTorch, slower but works)"
    echo ""
    read -p "Enter choice (1-3, default: 1): " whisper_choice
    whisper_choice=${whisper_choice:-1}

    case $whisper_choice in
        1)
            echo ""
            echo -e "${GREEN}Using simple ONNX+TensorRT approach...${NC}"
            echo "This method doesn't require whisper_trt installation"
            echo ""
            python3 scripts/convert_whisper_simple.py --model base --fp16 || {
                echo -e "${RED}Simple conversion failed${NC}"
                echo "Falling back to PyTorch Whisper"
            }
            ;;
        2)
            echo ""
            echo -e "${YELLOW}Attempting whisper_trt installation...${NC}"
            scripts/install_whisper_trt_jetson.sh || {
                echo -e "${RED}whisper_trt installation failed${NC}"
                echo "Falling back to simple approach..."
                python3 scripts/convert_whisper_simple.py --model base --fp16 || {
                    echo "Falling back to PyTorch Whisper"
                }
            }
            ;;
        3)
            echo ""
            echo -e "${YELLOW}Skipping Whisper TensorRT conversion${NC}"
            echo "Will use PyTorch Whisper (slower: ~1-2s vs <500ms)"
            ;;
        *)
            echo -e "${RED}Invalid choice, using simple approach${NC}"
            python3 scripts/convert_whisper_simple.py --model base --fp16
            ;;
    esac
fi

echo ""

################################################################################
# STEP 2: YOLO CALIBRATION DATA PREPARATION
################################################################################
#
# MANUAL INSTRUCTIONS:
#
# Calibration data is essential for INT8 quantization. You have options:
#
# OPTION A: Download COCO validation set (recommended, ~1GB, 5000 images)
#   wget http://images.cocodataset.org/zips/val2017.zip
#   unzip val2017.zip -d models/yolo11/
#   # Select 100-200 diverse images for calibration
#
# OPTION B: Use custom images (faster if you have them)
#   # Copy 100-200 representative images to:
#   mkdir -p models/yolo11/calibration_data
#   cp /path/to/your/images/*.jpg models/yolo11/calibration_data/
#   # Images should be diverse: indoor/outdoor, various lighting, objects
#
# OPTION C: Extract frames from video
#   ffmpeg -i your_video.mp4 -vf "fps=1" -q:v 2 models/yolo11/calibration_data/frame_%04d.jpg
#   # This extracts 1 frame per second
#
# OPTION D: Capture from camera
#   python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0
#   # Move camera around for ~3 minutes to capture diverse scenes
#
# WHY CALIBRATION IS IMPORTANT:
#   INT8 uses 8-bit integers instead of 32-bit floats
#   Calibration finds optimal quantization ranges for each layer
#   Without calibration: accuracy can drop significantly
#   With proper calibration: <1-2% accuracy loss, 5x speedup
#
################################################################################

echo -e "${YELLOW}[STEP 2] Preparing YOLO11n calibration data...${NC}"

# Check if calibration data exists
CALIB_COUNT=$(find "$CALIB_DIR" -name "*.jpg" -o -name "*.png" 2>/dev/null | wc -l)

if [ "$CALIB_COUNT" -ge 100 ]; then
    echo -e "${GREEN}✓ Found $CALIB_COUNT calibration images${NC}"
    echo "Use existing calibration data? (y/n, default: y)"
    read -r use_existing_calib
    use_existing_calib=${use_existing_calib:-y}
    if [[ "$use_existing_calib" =~ ^[Yy]$ ]]; then
        echo "Using existing calibration data"
    else
        echo "Clearing existing calibration data..."
        rm -f "$CALIB_DIR"/*.jpg "$CALIB_DIR"/*.png
        CALIB_COUNT=0
    fi
fi

if [ "$CALIB_COUNT" -lt 100 ]; then
    echo "Insufficient calibration images ($CALIB_COUNT found, need 100+)"
    echo ""
    echo "Choose calibration data source:"
    echo "  1) Download COCO validation subset (recommended, ~1GB, 10-30 min)"
    echo "  2) Use custom images directory"
    echo "  3) Extract from video file"
    echo "  4) Capture from camera (interactive)"
    echo "  5) Skip INT8, use FP16 instead (faster, no calibration needed)"
    echo ""
    read -p "Enter choice (1-5): " calib_choice

    case $calib_choice in
        1)
            echo "Downloading COCO validation subset..."
            echo "This will download ~1GB of data. Continue? (y/n)"
            read -r confirm_download
            if [[ "$confirm_download" =~ ^[Yy]$ ]]; then
                python3 scripts/prepare_calibration_data.py --coco --num-images 100 || {
                    echo -e "${RED}COCO download failed. Try manual download:${NC}"
                    echo "  wget http://images.cocodataset.org/zips/val2017.zip"
                    echo "  unzip val2017.zip -d $YOLO_DIR/"
                    echo "  python3 scripts/prepare_calibration_data.py --from-dir $YOLO_DIR/val2017"
                    exit 1
                }
            else
                echo "Skipping COCO download"
                calib_choice=5
            fi
            ;;
        2)
            read -p "Enter path to image directory: " custom_dir
            if [ -d "$custom_dir" ]; then
                python3 scripts/prepare_calibration_data.py --from-dir "$custom_dir" --num-images 100
            else
                echo -e "${RED}Directory not found: $custom_dir${NC}"
                exit 1
            fi
            ;;
        3)
            read -p "Enter path to video file: " video_file
            if [ -f "$video_file" ]; then
                python3 scripts/prepare_calibration_data.py --from-video "$video_file" --num-images 100 --skip-frames 30
            else
                echo -e "${RED}Video file not found: $video_file${NC}"
                exit 1
            fi
            ;;
        4)
            echo "Starting camera capture (move camera around for diverse scenes)..."
            python3 scripts/prepare_calibration_data.py --from-camera --num-images 100 --interval 2.0
            ;;
        5)
            echo "Will use FP16 instead of INT8 (no calibration needed)"
            USE_FP16=true
            ;;
        *)
            echo -e "${RED}Invalid choice${NC}"
            exit 1
            ;;
    esac

    # Validate calibration data
    if [ "$calib_choice" != "5" ]; then
        python3 scripts/prepare_calibration_data.py --validate || {
            echo -e "${RED}Calibration data validation failed${NC}"
            exit 1
        }
    fi
fi

echo ""

################################################################################
# STEP 3: YOLO11N TENSORRT CONVERSION
################################################################################
#
# MANUAL INSTRUCTIONS:
#
# APPROACH A: Using Ultralytics built-in TensorRT export (Recommended)
#   python3 -c "
#   from ultralytics import YOLO
#   model = YOLO('models/yolo11/yolo11n.pt')
#
#   # For INT8 with calibration:
#   model.export(
#       format='engine',
#       imgsz=640,
#       int8=True,
#       data='models/yolo11/calibration_data',
#       batch=1,
#       workspace=4,  # 4GB workspace
#       verbose=True
#   )
#
#   # For FP16 (faster, no calibration):
#   model.export(
#       format='engine',
#       imgsz=640,
#       half=True,
#       batch=1,
#       workspace=4,
#       verbose=True
#   )
#   "
#
# APPROACH B: Using trtexec (Lower level control)
#   # First export to ONNX:
#   python3 scripts/convert_yolo11_trt_int8.py --export-onnx
#
#   # Then convert with trtexec:
#   trtexec \
#       --onnx=models/yolo11/yolo11n.onnx \
#       --saveEngine=models/yolo11/yolo11n_int8.engine \
#       --int8 \
#       --calib=models/yolo11/calibration_data \
#       --workspace=4096 \
#       --verbose
#
# PERFORMANCE EXPECTATIONS:
#   FP16: ~30-40 FPS @ 640x640, ~800MB VRAM, no calibration needed
#   INT8: ~50-60 FPS @ 640x640, ~600MB VRAM, requires calibration
#
# ACCURACY TRADE-OFFS:
#   FP16: Same accuracy as PyTorch model
#   INT8: 1-2% mAP decrease (acceptable for 5x speedup)
#
################################################################################

echo -e "${YELLOW}[STEP 3] Converting YOLO11n to TensorRT...${NC}"

if [ "$USE_FP16" = true ]; then
    echo "Converting YOLO11n to TensorRT FP16..."
    YOLO_ENGINE="$YOLO_DIR/yolo11n_fp16.engine"
    PRECISION="FP16"
else
    echo "Converting YOLO11n to TensorRT INT8..."
    YOLO_ENGINE="$YOLO_DIR/yolo11n_int8.engine"
    PRECISION="INT8"
fi

if [ -f "$YOLO_ENGINE" ]; then
    echo -e "${GREEN}✓ YOLO TensorRT engine already exists: $YOLO_ENGINE${NC}"
    echo "Skip conversion? (y/n, default: y)"
    read -r skip_yolo
    skip_yolo=${skip_yolo:-y}
    if [[ "$skip_yolo" =~ ^[Yy]$ ]]; then
        echo "Skipping YOLO conversion"
    else
        rm -f "$YOLO_ENGINE"
    fi
fi

if [ ! -f "$YOLO_ENGINE" ]; then
    echo "Starting YOLO TensorRT conversion ($PRECISION)..."
    echo "This will take 20-30 minutes for INT8 (calibration), or 5-10 minutes for FP16"
    echo ""

    # Use Python to convert with Ultralytics
    if [ "$USE_FP16" = true ]; then
        # FP16 conversion
        python3 << EOF
from ultralytics import YOLO
import sys

print("Loading YOLO11n model...")
model = YOLO('$YOLO_DIR/yolo11n.pt')

print("Exporting to TensorRT FP16...")
print("This may take 5-10 minutes...")

try:
    engine_path = model.export(
        format='engine',
        imgsz=640,
        half=True,
        batch=1,
        workspace=4,
        verbose=True
    )
    print(f"✓ TensorRT engine created: {engine_path}")

    # Move to expected location
    import shutil
    import os
    if os.path.abspath(engine_path) != os.path.abspath('$YOLO_ENGINE'):
        shutil.move(engine_path, '$YOLO_ENGINE')
        print(f"✓ Moved to: $YOLO_ENGINE")

    sys.exit(0)
except Exception as e:
    print(f"ERROR: Conversion failed: {e}")
    sys.exit(1)
EOF
    else
        # INT8 conversion with calibration
        python3 << EOF
from ultralytics import YOLO
import sys

print("Loading YOLO11n model...")
model = YOLO('$YOLO_DIR/yolo11n.pt')

print("Exporting to TensorRT INT8 with calibration...")
print("This may take 20-30 minutes (calibration is compute-intensive)...")
print("")
print("Progress indicators:")
print("  - Loading calibration images")
print("  - Running calibration (this is the slow part)")
print("  - Building TensorRT engine")
print("  - Saving engine file")
print("")

try:
    engine_path = model.export(
        format='engine',
        imgsz=640,
        int8=True,
        data='$CALIB_DIR',
        batch=1,
        workspace=4,
        verbose=True
    )
    print(f"✓ TensorRT engine created: {engine_path}")

    # Move to expected location
    import shutil
    import os
    if os.path.abspath(engine_path) != os.path.abspath('$YOLO_ENGINE'):
        shutil.move(engine_path, '$YOLO_ENGINE')
        print(f"✓ Moved to: $YOLO_ENGINE")

    sys.exit(0)
except Exception as e:
    print(f"ERROR: Conversion failed: {e}")
    print("")
    print("Common issues:")
    print("  1. Insufficient GPU memory: Close other applications")
    print("  2. Invalid calibration data: Run validate step")
    print("  3. TensorRT version mismatch: Check JetPack version")
    sys.exit(1)
EOF
    fi

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ YOLO TensorRT conversion successful${NC}"
    else
        echo -e "${RED}✗ YOLO TensorRT conversion failed${NC}"
        exit 1
    fi
fi

echo ""

################################################################################
# STEP 4: BENCHMARKING (OPTIONAL)
################################################################################
#
# MANUAL INSTRUCTIONS:
#
# Benchmark Whisper:
#   python3 scripts/convert_whisper_trt.py --model base --benchmark --test-audio path/to/audio.wav
#
# Benchmark YOLO:
#   python3 -c "
#   from ultralytics import YOLO
#   import time
#   import numpy as np
#
#   model = YOLO('models/yolo11/yolo11n_int8.engine')
#   img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)
#
#   # Warmup
#   for _ in range(10):
#       model.predict(img, verbose=False)
#
#   # Benchmark
#   times = []
#   for _ in range(100):
#       start = time.perf_counter()
#       model.predict(img, verbose=False)
#       times.append(time.perf_counter() - start)
#
#   avg = np.mean(times)
#   fps = 1.0 / avg
#   print(f'Average: {avg*1000:.2f}ms, FPS: {fps:.1f}')
#   "
#
################################################################################

echo -e "${YELLOW}[STEP 4] Benchmarking (optional)...${NC}"
echo "Run benchmarks? (y/n, default: n)"
read -r run_benchmarks
run_benchmarks=${run_benchmarks:-n}

if [[ "$run_benchmarks" =~ ^[Yy]$ ]]; then
    echo "Running YOLO benchmark..."

    if [ -f "$YOLO_ENGINE" ]; then
        python3 << EOF
from ultralytics import YOLO
import time
import numpy as np

print("Loading YOLO TensorRT engine...")
model = YOLO('$YOLO_ENGINE')

print("Creating test image (640x640)...")
img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)

print("Warming up (10 iterations)...")
for _ in range(10):
    model.predict(img, verbose=False)

print("Running benchmark (100 iterations)...")
times = []
for i in range(100):
    start = time.perf_counter()
    model.predict(img, verbose=False)
    elapsed = time.perf_counter() - start
    times.append(elapsed)

    if (i + 1) % 20 == 0:
        print(f"  Progress: {i+1}/100")

avg = np.mean(times)
std = np.std(times)
fps = 1.0 / avg

print("")
print("=" * 60)
print("YOLO11n $PRECISION Benchmark Results:")
print("=" * 60)
print(f"Average inference time: {avg*1000:.2f}ms ± {std*1000:.2f}ms")
print(f"FPS: {fps:.1f}")
print(f"Target: ≥50 FPS ({'✓ PASS' if fps >= 50 else '✗ FAIL'})")
print("=" * 60)
EOF
    fi

    # Whisper benchmark (if engine exists)
    if [ -f "$WHISPER_ENGINE" ]; then
        echo ""
        echo "Whisper benchmark requires whisper_trt"
        echo "Run: python3 scripts/convert_whisper_trt.py --model base --benchmark"
    fi
fi

echo ""

################################################################################
# STEP 5: SUMMARY
################################################################################

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}  Conversion Complete!${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""
echo "Model Status:"
echo ""

# Whisper
if [ -f "$WHISPER_ENGINE" ]; then
    WHISPER_SIZE=$(du -h "$WHISPER_ENGINE" | cut -f1)
    echo -e "  ${GREEN}✓${NC} Whisper base (multilingual): $WHISPER_ENGINE"
    echo "    Size: $WHISPER_SIZE"
    echo "    Languages: Chinese (中文) + 96 others"
    echo "    Target: <500ms for 5-second audio"
else
    echo -e "  ${YELLOW}⚠${NC} Whisper: Using PyTorch model ($WHISPER_PT)"
    echo "    Note: Slower than TensorRT, but functional"
fi

echo ""

# YOLO
if [ -f "$YOLO_ENGINE" ]; then
    YOLO_SIZE=$(du -h "$YOLO_ENGINE" | cut -f1)
    echo -e "  ${GREEN}✓${NC} YOLO11n $PRECISION: $YOLO_ENGINE"
    echo "    Size: $YOLO_SIZE"
    if [ "$PRECISION" = "INT8" ]; then
        echo "    Target: ≥50 FPS @ 640x640"
    else
        echo "    Target: ~30-40 FPS @ 640x640"
    fi
else
    echo -e "  ${RED}✗${NC} YOLO11n: Conversion failed"
fi

echo ""
echo -e "${BLUE}============================================================${NC}"
echo ""
echo "Next Steps:"
echo "  1. Integrate models into ROS 2 packages"
echo "  2. Update pipi_voice_asr to use Whisper engine"
echo "  3. Update pipi_perception_detector to use YOLO engine"
echo "  4. Test full voice + vision pipeline"
echo ""
echo "Integration examples:"
echo "  See: CONVERSION_STATUS.md"
echo "  See: scripts/README_MODEL_CONVERSION.md"
echo ""
echo -e "${GREEN}Done!${NC}"
