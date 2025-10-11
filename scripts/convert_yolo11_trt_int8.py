#!/usr/bin/env python3
"""
YOLO11n TensorRT INT8 Conversion Script

Converts YOLO11n to TensorRT INT8 format with calibration for Jetson Orin Nano Super.
According to spec-tech-stack-2025.md:
- Target: ~50 FPS @ 1920x1080 (vs 10-12 FPS FP16)
- Input size: 640x640
- Memory: ~600MB VRAM
- Requires calibration on deployment device
"""

import os
import sys
import argparse
import logging
from pathlib import Path
import subprocess
import shutil
import urllib.request
import zipfile

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
MODELS_DIR = PROJECT_ROOT / "models" / "yolo11"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Calibration data
CALIB_DIR = MODELS_DIR / "calibration_data"
CALIB_DIR.mkdir(parents=True, exist_ok=True)

# Model URLs (Ultralytics YOLO11)
YOLO11_URLS = {
    "yolo11n": "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n.pt",
}


def check_dependencies():
    """Check if required dependencies are installed."""
    logger.info("Checking dependencies...")

    required_packages = [
        "torch",
        "ultralytics",
        "tensorrt",
        "opencv-python",
        "numpy",
    ]

    missing = []
    for package in required_packages:
        pkg_name = package.replace("-", "_").replace("opencv_python", "cv2")
        try:
            __import__(pkg_name)
            logger.info(f"✓ {package} found")
        except ImportError:
            missing.append(package)
            logger.warning(f"✗ {package} not found")

    if missing:
        logger.error(f"Missing dependencies: {', '.join(missing)}")
        logger.info("Install with: pip install -i https://pypi.tuna.tsinghua.edu.cn/simple " + " ".join(missing))
        return False

    # Check TensorRT version
    try:
        import tensorrt as trt
        logger.info(f"✓ TensorRT version: {trt.__version__}")
    except Exception as e:
        logger.warning(f"Could not check TensorRT version: {e}")

    return True


def download_yolo11n():
    """Download YOLO11n model if not already present."""
    model_path = MODELS_DIR / "yolo11n.pt"

    if model_path.exists():
        logger.info(f"✓ YOLO11n model already exists: {model_path}")
        return str(model_path)

    logger.info("Downloading YOLO11n model...")
    try:
        url = YOLO11_URLS["yolo11n"]
        logger.info(f"Downloading from: {url}")

        # Download with progress
        urllib.request.urlretrieve(url, str(model_path))

        logger.info(f"✓ Model downloaded: {model_path}")
        logger.info(f"Model size: {model_path.stat().st_size / 1024 / 1024:.1f} MB")
        return str(model_path)

    except Exception as e:
        logger.error(f"Download failed: {e}")
        logger.info("\nAlternative: Download manually from:")
        logger.info(f"  {YOLO11_URLS['yolo11n']}")
        logger.info(f"  Save to: {model_path}")
        return None


def prepare_calibration_data(num_images=100, download=True):
    """
    Prepare calibration dataset for INT8 quantization.

    Args:
        num_images: Number of calibration images to use
        download: Whether to download COCO validation set if not present
    """
    logger.info("Preparing calibration data...")

    # Check if calibration data already exists
    existing_images = list(CALIB_DIR.glob("*.jpg")) + list(CALIB_DIR.glob("*.png"))
    if len(existing_images) >= num_images:
        logger.info(f"✓ Found {len(existing_images)} calibration images in {CALIB_DIR}")
        return True

    if not download:
        logger.warning(f"Only {len(existing_images)} calibration images found, need {num_images}")
        logger.info(f"Add images to: {CALIB_DIR}")
        return len(existing_images) >= num_images

    # Download COCO validation set subset
    logger.info(f"Downloading COCO validation images (subset: {num_images} images)...")

    try:
        import cv2
        import numpy as np

        # Option 1: Download from COCO
        coco_val_url = "http://images.cocodataset.org/zips/val2017.zip"
        coco_zip_path = MODELS_DIR / "val2017.zip"
        coco_extract_path = MODELS_DIR / "val2017"

        if not coco_extract_path.exists():
            logger.info(f"Downloading COCO val2017 (~1GB)...")
            logger.info("This may take a while...")

            # Download
            urllib.request.urlretrieve(coco_val_url, str(coco_zip_path))

            # Extract
            logger.info("Extracting...")
            with zipfile.ZipFile(coco_zip_path, 'r') as zip_ref:
                zip_ref.extractall(MODELS_DIR)

            # Cleanup
            coco_zip_path.unlink()
            logger.info(f"✓ COCO validation set extracted to: {coco_extract_path}")

        # Copy subset for calibration
        logger.info(f"Copying {num_images} images for calibration...")
        coco_images = list(coco_extract_path.glob("*.jpg"))[:num_images]

        for i, img_path in enumerate(coco_images):
            dest_path = CALIB_DIR / f"calib_{i:04d}.jpg"
            shutil.copy(img_path, dest_path)

        logger.info(f"✓ Calibration data ready: {len(list(CALIB_DIR.glob('*.jpg')))} images")
        return True

    except Exception as e:
        logger.error(f"Failed to prepare calibration data: {e}")
        logger.info("\nManual preparation:")
        logger.info(f"1. Add {num_images} representative images to: {CALIB_DIR}")
        logger.info("2. Images should be diverse and representative of deployment environment")
        logger.info("3. Supported formats: .jpg, .png")
        return False


def export_to_onnx(model_path: str, img_size=640):
    """Export YOLO11n to ONNX format."""
    onnx_path = MODELS_DIR / "yolo11n.onnx"

    if onnx_path.exists():
        logger.info(f"✓ ONNX model already exists: {onnx_path}")
        return str(onnx_path)

    logger.info(f"Exporting to ONNX (img_size={img_size})...")

    try:
        from ultralytics import YOLO

        # Load model
        model = YOLO(model_path)

        # Export to ONNX
        logger.info("Running ONNX export...")
        export_path = model.export(
            format="onnx",
            imgsz=img_size,
            dynamic=False,  # Fixed input size for TensorRT
            simplify=True,
            opset=14,
        )

        # Move to models directory if needed
        if export_path != str(onnx_path):
            shutil.move(export_path, onnx_path)

        logger.info(f"✓ ONNX export complete: {onnx_path}")
        logger.info(f"ONNX size: {onnx_path.stat().st_size / 1024 / 1024:.1f} MB")
        return str(onnx_path)

    except Exception as e:
        logger.error(f"ONNX export failed: {e}")
        return None


def convert_to_tensorrt_int8(onnx_path: str, calibration_cache: str = None, force: bool = False):
    """
    Convert ONNX model to TensorRT INT8 engine with calibration.

    Args:
        onnx_path: Path to ONNX model
        calibration_cache: Path to calibration cache (optional)
        force: Force reconversion even if engine exists
    """
    engine_path = MODELS_DIR / "yolo11n_int8.engine"

    if engine_path.exists() and not force:
        logger.info(f"TensorRT engine already exists: {engine_path}")
        logger.info("Use --force to reconvert")
        return str(engine_path)

    logger.info("Converting ONNX to TensorRT INT8 with calibration...")

    # Check calibration data
    calib_images = list(CALIB_DIR.glob("*.jpg")) + list(CALIB_DIR.glob("*.png"))
    if len(calib_images) < 10:
        logger.error(f"Insufficient calibration images: {len(calib_images)} found, need at least 10")
        logger.info("Run with --prepare-calib to download calibration data")
        return None

    logger.info(f"Using {len(calib_images)} calibration images")

    try:
        # Method 1: Use Ultralytics built-in TensorRT export with INT8
        logger.info("Method 1: Using Ultralytics TensorRT export...")

        from ultralytics import YOLO

        # Load from ONNX
        pt_model_path = MODELS_DIR / "yolo11n.pt"
        model = YOLO(str(pt_model_path))

        # Export to TensorRT INT8 with calibration
        logger.info("Exporting to TensorRT INT8 (this may take 10-30 minutes)...")
        logger.info("Calibration in progress...")

        export_path = model.export(
            format="engine",
            imgsz=640,
            int8=True,
            data=str(CALIB_DIR),  # Calibration data directory
            batch=1,
            workspace=4,  # 4GB workspace
            verbose=True,
        )

        # Move to expected location
        if export_path != str(engine_path):
            shutil.move(export_path, engine_path)

        logger.info(f"✓ TensorRT INT8 engine created: {engine_path}")
        logger.info(f"Engine size: {engine_path.stat().st_size / 1024 / 1024:.1f} MB")
        return str(engine_path)

    except Exception as e:
        logger.warning(f"Ultralytics export failed: {e}")
        logger.info("Trying alternative method with trtexec...")

    # Method 2: Use trtexec with calibration
    try:
        logger.info("Method 2: Using trtexec with INT8 calibration...")

        # Build trtexec command
        calib_cache_path = MODELS_DIR / "yolo11n_calibration.cache"

        trtexec_cmd = [
            "trtexec",
            f"--onnx={onnx_path}",
            f"--saveEngine={engine_path}",
            "--int8",
            f"--calib={CALIB_DIR}",
            "--verbose",
            "--workspace=4096",  # 4GB
            "--buildOnly",
            "--timingCacheFile=timing.cache",
        ]

        logger.info(f"Running: {' '.join(trtexec_cmd)}")
        logger.info("This may take 10-30 minutes for calibration and optimization...")

        result = subprocess.run(
            trtexec_cmd,
            capture_output=True,
            text=True,
            cwd=str(MODELS_DIR)
        )

        if result.returncode == 0:
            logger.info(f"✓ TensorRT INT8 engine created: {engine_path}")
            logger.info(f"Engine size: {engine_path.stat().st_size / 1024 / 1024:.1f} MB")

            # Save calibration cache
            if calib_cache_path.exists():
                logger.info(f"✓ Calibration cache saved: {calib_cache_path}")
                logger.info("Reuse this cache for faster future conversions")

            return str(engine_path)
        else:
            logger.error(f"trtexec failed: {result.stderr}")

    except Exception as e:
        logger.error(f"trtexec conversion failed: {e}")

    # Method 3: Manual instructions
    logger.error("Automatic conversion failed. Manual conversion required:")
    logger.info("""
    On Jetson device:

    1. Install dependencies:
        sudo apt-get install tensorrt python3-libnvinfer-dev

    2. Convert using Ultralytics:
        from ultralytics import YOLO
        model = YOLO('models/yolo11/yolo11n.pt')
        model.export(format='engine', int8=True, data='models/yolo11/calibration_data')

    3. Or use trtexec:
        trtexec --onnx=yolo11n.onnx --saveEngine=yolo11n_int8.engine --int8 \\
                --calib=calibration_data/ --workspace=4096 --verbose

    Note: INT8 calibration MUST be done on the target Jetson device!
    """)

    return None


def benchmark_model(engine_path: str):
    """
    Benchmark the converted TensorRT engine.

    Args:
        engine_path: Path to TensorRT engine
    """
    logger.info(f"Benchmarking engine: {engine_path}")

    try:
        from ultralytics import YOLO
        import time
        import cv2
        import numpy as np

        # Load engine
        model = YOLO(engine_path, task="detect")

        # Create test image (640x640)
        test_img = np.random.randint(0, 255, (640, 640, 3), dtype=np.uint8)

        # Warmup
        logger.info("Warming up...")
        for _ in range(10):
            _ = model.predict(test_img, verbose=False)

        # Benchmark
        logger.info("Running benchmark (100 iterations)...")
        times = []
        for i in range(100):
            start = time.perf_counter()
            result = model.predict(test_img, verbose=False)
            elapsed = time.perf_counter() - start
            times.append(elapsed)

            if (i + 1) % 20 == 0:
                logger.info(f"Progress: {i+1}/100 iterations")

        avg_time = np.mean(times)
        std_time = np.std(times)
        fps = 1.0 / avg_time

        logger.info(f"\nBenchmark Results:")
        logger.info(f"  Average inference time: {avg_time*1000:.2f}ms ± {std_time*1000:.2f}ms")
        logger.info(f"  FPS: {fps:.1f}")
        logger.info(f"  Target: ≥50 FPS ({'✓' if fps >= 50 else '✗'})")

        if fps >= 50:
            logger.info("✓ Performance target met!")
        else:
            logger.warning(f"⚠ Performance {50/fps:.1f}x slower than target")

        # Performance comparison
        logger.info(f"\nPerformance vs FP16:")
        logger.info(f"  Expected FP16: 10-12 FPS")
        logger.info(f"  Current INT8: {fps:.1f} FPS")
        logger.info(f"  Speedup: {fps/11:.1f}x")

    except Exception as e:
        logger.error(f"Benchmarking failed: {e}")
        logger.info("\nManual benchmark:")
        logger.info("  from ultralytics import YOLO")
        logger.info(f"  model = YOLO('{engine_path}')")
        logger.info("  model.predict('test_image.jpg', verbose=True)")


def main():
    parser = argparse.ArgumentParser(
        description="Convert YOLO11n to TensorRT INT8 format with calibration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Full conversion pipeline (recommended)
  python3 scripts/convert_yolo11_trt_int8.py --all

  # Step by step:
  python3 scripts/convert_yolo11_trt_int8.py --download
  python3 scripts/convert_yolo11_trt_int8.py --prepare-calib
  python3 scripts/convert_yolo11_trt_int8.py --export-onnx
  python3 scripts/convert_yolo11_trt_int8.py --convert-trt

  # With benchmarking
  python3 scripts/convert_yolo11_trt_int8.py --all --benchmark

  # Force reconversion
  python3 scripts/convert_yolo11_trt_int8.py --convert-trt --force

Important:
  INT8 calibration MUST be performed on the target Jetson device
  for optimal accuracy and performance!
        """
    )

    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all conversion steps"
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download YOLO11n model"
    )
    parser.add_argument(
        "--prepare-calib",
        action="store_true",
        help="Prepare calibration data"
    )
    parser.add_argument(
        "--calib-images",
        type=int,
        default=100,
        help="Number of calibration images (default: 100)"
    )
    parser.add_argument(
        "--export-onnx",
        action="store_true",
        help="Export to ONNX format"
    )
    parser.add_argument(
        "--convert-trt",
        action="store_true",
        help="Convert to TensorRT INT8"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force reconversion even if files exist"
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run benchmark after conversion"
    )
    parser.add_argument(
        "--img-size",
        type=int,
        default=640,
        help="Input image size (default: 640)"
    )
    parser.add_argument(
        "--skip-deps-check",
        action="store_true",
        help="Skip dependency checking"
    )

    args = parser.parse_args()

    # Default to --all if no specific step specified
    if not any([args.all, args.download, args.prepare_calib, args.export_onnx, args.convert_trt]):
        args.all = True

    logger.info("=" * 60)
    logger.info("YOLO11n TensorRT INT8 Conversion Tool")
    logger.info("=" * 60)
    logger.info(f"Output directory: {MODELS_DIR}")
    logger.info(f"Calibration directory: {CALIB_DIR}")
    logger.info("=" * 60)

    # Check dependencies
    if not args.skip_deps_check and not check_dependencies():
        logger.error("Dependency check failed. Install required packages first.")
        logger.info("\nQuick install (using Tsinghua mirror):")
        logger.info("pip install -i https://pypi.tuna.tsinghua.edu.cn/simple ultralytics torch tensorrt opencv-python")
        sys.exit(1)

    success = True
    model_path = None
    onnx_path = None
    engine_path = None

    # Step 1: Download model
    if args.all or args.download:
        model_path = download_yolo11n()
        if model_path is None:
            success = False

    # Step 2: Prepare calibration data
    if success and (args.all or args.prepare_calib):
        if not prepare_calibration_data(args.calib_images):
            logger.warning("Calibration data preparation incomplete")
            logger.info("You can add images manually or skip this warning if you have enough images")

    # Step 3: Export to ONNX
    if success and (args.all or args.export_onnx):
        if model_path is None:
            model_path = str(MODELS_DIR / "yolo11n.pt")
        onnx_path = export_to_onnx(model_path, args.img_size)
        if onnx_path is None:
            success = False

    # Step 4: Convert to TensorRT INT8
    if success and (args.all or args.convert_trt):
        if onnx_path is None:
            onnx_path = str(MODELS_DIR / "yolo11n.onnx")
        engine_path = convert_to_tensorrt_int8(onnx_path, force=args.force)
        if engine_path is None:
            success = False

    # Step 5: Benchmark
    if success and args.benchmark and engine_path:
        benchmark_model(engine_path)

    # Summary
    logger.info("\n" + "=" * 60)
    if success:
        logger.info("✓ Conversion completed successfully!")
        if engine_path:
            logger.info(f"Engine path: {engine_path}")
        logger.info("=" * 60)
        logger.info("\nNext steps:")
        logger.info("1. Integrate engine into pipi_perception_detector package")
        logger.info("2. Test with real camera input")
        logger.info("3. Verify ≥50 FPS target at 640x640")
    else:
        logger.error("✗ Conversion failed or incomplete")
        logger.info("=" * 60)
        logger.info("\nTroubleshooting:")
        logger.info("1. Check error messages above")
        logger.info("2. Ensure TensorRT is properly installed")
        logger.info("3. Run calibration on target Jetson device")
        logger.info("4. See manual conversion instructions above")


if __name__ == "__main__":
    main()
