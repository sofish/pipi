#!/usr/bin/env python3
"""
Calibration Data Preparation Helper

Prepares calibration images for TensorRT INT8 quantization.
Supports multiple data sources:
- COCO validation set (download)
- Custom images from directory
- Video frames extraction
- Webcam/camera capture
"""

import os
import sys
import argparse
import logging
from pathlib import Path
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
CALIB_DIR = PROJECT_ROOT / "models" / "yolo11" / "calibration_data"
CALIB_DIR.mkdir(parents=True, exist_ok=True)


def download_coco_samples(num_images=100):
    """Download COCO validation images."""
    logger.info(f"Downloading {num_images} COCO validation images...")

    try:
        import cv2
        import numpy as np

        # Use COCO val2017 subset
        coco_val_url = "http://images.cocodataset.org/zips/val2017.zip"
        models_dir = PROJECT_ROOT / "models" / "yolo11"
        coco_zip_path = models_dir / "val2017.zip"
        coco_extract_path = models_dir / "val2017"

        # Download if needed
        if not coco_extract_path.exists():
            logger.info(f"Downloading COCO val2017 (~1GB)...")
            logger.info("This is a one-time download, please be patient...")

            def progress_hook(count, block_size, total_size):
                percent = int(count * block_size * 100 / total_size)
                sys.stdout.write(f"\rProgress: {percent}%")
                sys.stdout.flush()

            urllib.request.urlretrieve(coco_val_url, str(coco_zip_path), progress_hook)
            print()  # New line after progress

            logger.info("Extracting...")
            with zipfile.ZipFile(coco_zip_path, 'r') as zip_ref:
                zip_ref.extractall(models_dir)

            coco_zip_path.unlink()
            logger.info(f"✓ Extracted to: {coco_extract_path}")

        # Copy diverse subset
        logger.info(f"Selecting {num_images} diverse images...")
        coco_images = sorted(coco_extract_path.glob("*.jpg"))

        # Select evenly distributed images
        step = max(1, len(coco_images) // num_images)
        selected = coco_images[::step][:num_images]

        for i, img_path in enumerate(selected):
            dest_path = CALIB_DIR / f"coco_{i:04d}.jpg"
            shutil.copy(img_path, dest_path)

        logger.info(f"✓ {len(selected)} COCO images copied to {CALIB_DIR}")
        return len(selected)

    except Exception as e:
        logger.error(f"COCO download failed: {e}")
        return 0


def copy_from_directory(source_dir: str, num_images=100):
    """Copy images from a custom directory."""
    source_path = Path(source_dir)

    if not source_path.exists():
        logger.error(f"Source directory not found: {source_dir}")
        return 0

    logger.info(f"Copying images from: {source_dir}")

    # Find all images
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff'}
    images = [f for f in source_path.rglob("*") if f.suffix.lower() in image_extensions]

    if not images:
        logger.error(f"No images found in {source_dir}")
        return 0

    logger.info(f"Found {len(images)} images")

    # Copy subset
    selected = images[:num_images]
    for i, img_path in enumerate(selected):
        dest_path = CALIB_DIR / f"custom_{i:04d}{img_path.suffix}"
        shutil.copy(img_path, dest_path)

    logger.info(f"✓ {len(selected)} images copied to {CALIB_DIR}")
    return len(selected)


def extract_from_video(video_path: str, num_frames=100, skip_frames=10):
    """Extract frames from video for calibration."""
    logger.info(f"Extracting frames from video: {video_path}")

    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            logger.error(f"Cannot open video: {video_path}")
            return 0

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        logger.info(f"Video: {total_frames} frames @ {fps:.1f} FPS")

        frame_idx = 0
        saved_count = 0

        while saved_count < num_frames:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % skip_frames == 0:
                dest_path = CALIB_DIR / f"video_{saved_count:04d}.jpg"
                cv2.imwrite(str(dest_path), frame)
                saved_count += 1

            frame_idx += 1

        cap.release()

        logger.info(f"✓ {saved_count} frames extracted to {CALIB_DIR}")
        return saved_count

    except ImportError:
        logger.error("OpenCV not installed. Install: pip install opencv-python")
        return 0
    except Exception as e:
        logger.error(f"Video extraction failed: {e}")
        return 0


def capture_from_camera(num_images=100, camera_id=0, interval=1.0):
    """Capture calibration images from camera."""
    logger.info(f"Capturing {num_images} images from camera {camera_id}")
    logger.info(f"Interval: {interval}s between captures")

    try:
        import cv2
        import time

        cap = cv2.VideoCapture(camera_id)
        if not cap.isOpened():
            logger.error(f"Cannot open camera {camera_id}")
            return 0

        logger.info("Press 'q' to quit early, 's' to skip frame")
        logger.info("Move camera around for diverse scenes...")

        saved_count = 0
        last_capture = 0

        while saved_count < num_images:
            ret, frame = cap.read()
            if not ret:
                logger.error("Failed to capture frame")
                break

            # Display
            cv2.putText(
                frame,
                f"Captured: {saved_count}/{num_images}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )
            cv2.imshow("Calibration Capture", frame)

            # Capture at interval
            current_time = time.time()
            if current_time - last_capture >= interval:
                dest_path = CALIB_DIR / f"camera_{saved_count:04d}.jpg"
                cv2.imwrite(str(dest_path), frame)
                saved_count += 1
                last_capture = current_time
                logger.info(f"Captured {saved_count}/{num_images}")

            # Handle key press
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                logger.info("Quit requested")
                break
            elif key == ord('s'):
                logger.info("Skipped frame")
                last_capture = current_time  # Reset timer

        cap.release()
        cv2.destroyAllWindows()

        logger.info(f"✓ {saved_count} images captured to {CALIB_DIR}")
        return saved_count

    except ImportError:
        logger.error("OpenCV not installed. Install: pip install opencv-python")
        return 0
    except Exception as e:
        logger.error(f"Camera capture failed: {e}")
        return 0


def validate_calibration_data():
    """Validate calibration images."""
    logger.info("Validating calibration data...")

    try:
        import cv2
        import numpy as np

        images = list(CALIB_DIR.glob("*.jpg")) + list(CALIB_DIR.glob("*.png"))

        if not images:
            logger.error("No calibration images found")
            return False

        logger.info(f"Found {len(images)} images")

        # Check each image
        valid_count = 0
        for img_path in images:
            img = cv2.imread(str(img_path))
            if img is None:
                logger.warning(f"Invalid image: {img_path.name}")
                continue

            # Check size
            h, w = img.shape[:2]
            if w < 640 or h < 640:
                logger.warning(f"Small image: {img_path.name} ({w}x{h})")

            valid_count += 1

        logger.info(f"✓ {valid_count}/{len(images)} valid images")

        # Recommendations
        if valid_count < 10:
            logger.error("Need at least 10 calibration images")
            return False
        elif valid_count < 50:
            logger.warning("Recommended: 50-100 images for better calibration")
        else:
            logger.info("✓ Sufficient calibration data")

        return valid_count >= 10

    except ImportError:
        logger.warning("OpenCV not available for validation")
        return True  # Assume valid
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Prepare calibration data for TensorRT INT8 quantization",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download COCO validation subset (recommended)
  python3 scripts/prepare_calibration_data.py --coco --num-images 100

  # Copy from custom directory
  python3 scripts/prepare_calibration_data.py --from-dir /path/to/images

  # Extract from video
  python3 scripts/prepare_calibration_data.py --from-video video.mp4 --skip-frames 30

  # Capture from camera
  python3 scripts/prepare_calibration_data.py --from-camera --interval 2.0

  # Validate existing data
  python3 scripts/prepare_calibration_data.py --validate

Calibration Tips:
  - Use 50-100 diverse images representative of your deployment environment
  - Images should cover various lighting conditions, objects, and scenes
  - Higher diversity = better INT8 accuracy
        """
    )

    parser.add_argument(
        "--coco",
        action="store_true",
        help="Download COCO validation subset"
    )
    parser.add_argument(
        "--from-dir",
        type=str,
        help="Copy images from directory"
    )
    parser.add_argument(
        "--from-video",
        type=str,
        help="Extract frames from video"
    )
    parser.add_argument(
        "--from-camera",
        action="store_true",
        help="Capture from camera"
    )
    parser.add_argument(
        "--camera-id",
        type=int,
        default=0,
        help="Camera device ID (default: 0)"
    )
    parser.add_argument(
        "--num-images",
        type=int,
        default=100,
        help="Number of calibration images (default: 100)"
    )
    parser.add_argument(
        "--skip-frames",
        type=int,
        default=10,
        help="Skip N frames when extracting from video (default: 10)"
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=1.0,
        help="Capture interval in seconds for camera (default: 1.0)"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate existing calibration data"
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Clear existing calibration data"
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Calibration Data Preparation Tool")
    logger.info("=" * 60)
    logger.info(f"Calibration directory: {CALIB_DIR}")
    logger.info("=" * 60)

    # Clear existing data if requested
    if args.clear:
        logger.info("Clearing existing calibration data...")
        for f in CALIB_DIR.glob("*"):
            if f.is_file():
                f.unlink()
        logger.info("✓ Calibration directory cleared")

    # Execute based on source
    total_images = 0

    if args.coco:
        total_images += download_coco_samples(args.num_images)

    if args.from_dir:
        total_images += copy_from_directory(args.from_dir, args.num_images)

    if args.from_video:
        total_images += extract_from_video(args.from_video, args.num_images, args.skip_frames)

    if args.from_camera:
        total_images += capture_from_camera(args.num_images, args.camera_id, args.interval)

    # Validate
    if args.validate or total_images > 0:
        is_valid = validate_calibration_data()

        logger.info("\n" + "=" * 60)
        if is_valid:
            logger.info("✓ Calibration data ready!")
            logger.info("=" * 60)
            logger.info("\nNext step:")
            logger.info("  python3 scripts/convert_yolo11_trt_int8.py --convert-trt")
        else:
            logger.error("✗ Calibration data incomplete or invalid")
            logger.info("=" * 60)
            logger.info("\nAdd more images using one of:")
            logger.info("  --coco              # Download COCO samples")
            logger.info("  --from-dir PATH     # Copy from directory")
            logger.info("  --from-video PATH   # Extract from video")
            logger.info("  --from-camera       # Capture from camera")


if __name__ == "__main__":
    main()
