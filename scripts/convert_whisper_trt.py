#!/usr/bin/env python3
"""
WhisperTRT Model Conversion Script

Converts OpenAI Whisper models to TensorRT format for optimized inference on Jetson.
According to arch-voice-optimization.md:
- Target: Whisper base.en
- Expected: 3x faster than whisper.cpp, 60% less memory
- Latency: <500ms for 5-second clips
"""

import os
import sys
import argparse
import logging
from pathlib import Path
import subprocess
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
MODELS_DIR = PROJECT_ROOT / "models" / "whisper_trt"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Available Whisper models
WHISPER_MODELS = {
    # English-only models (faster)
    "tiny.en": {"size": "~40MB", "recommended_for": "testing (English only)", "lang": "en"},
    "base.en": {"size": "~140MB", "recommended_for": "production (English only)", "lang": "en"},
    "small.en": {"size": "~480MB", "recommended_for": "better accuracy (English only)", "lang": "en"},
    "medium.en": {"size": "~1.5GB", "recommended_for": "high accuracy (English only, slow)", "lang": "en"},

    # Multilingual models (supports Chinese, Japanese, etc.)
    "tiny": {"size": "~75MB", "recommended_for": "testing (multilingual)", "lang": "multi"},
    "base": {"size": "~145MB", "recommended_for": "production (multilingual, recommended for Chinese) ✓", "lang": "multi"},
    "small": {"size": "~490MB", "recommended_for": "better accuracy (multilingual)", "lang": "multi"},
    "medium": {"size": "~1.5GB", "recommended_for": "high accuracy (multilingual, slow)", "lang": "multi"},
}


def check_dependencies():
    """Check if required dependencies are installed."""
    logger.info("Checking dependencies...")

    required_packages = [
        "torch",
        "whisper",
        "tensorrt",
    ]

    missing = []
    for package in required_packages:
        try:
            __import__(package)
            logger.info(f"✓ {package} found")
        except ImportError:
            missing.append(package)
            logger.warning(f"✗ {package} not found")

    if missing:
        logger.error(f"Missing dependencies: {', '.join(missing)}")
        logger.info("Install with: pip install -i https://pypi.tuna.tsinghua.edu.cn/simple " + " ".join(missing))
        return False

    # Check for tensorrt-llm or whisper_trt
    try:
        import whisper_trt
        logger.info("✓ whisper_trt found")
    except ImportError:
        logger.warning("✗ whisper_trt not found")
        logger.info("Clone from: https://github.com/NVIDIA-AI-IOT/whisper_trt")
        logger.info("Or install TensorRT-LLM for Whisper conversion")

    return True


def download_whisper_model(model_name: str):
    """Download Whisper model if not already present."""
    import whisper

    logger.info(f"Downloading Whisper model: {model_name}")
    try:
        model = whisper.load_model(model_name, download_root=str(MODELS_DIR))
        logger.info(f"✓ Model {model_name} downloaded successfully")
        return model
    except Exception as e:
        logger.error(f"Failed to download model: {e}")
        return None


def convert_to_tensorrt(model_name: str, precision: str = "fp16", force: bool = False):
    """
    Convert Whisper model to TensorRT engine.

    Args:
        model_name: Name of Whisper model (e.g., "base.en")
        precision: TensorRT precision mode ("fp16" or "int8")
        force: Force reconversion even if engine exists
    """
    engine_path = MODELS_DIR / f"whisper_{model_name.replace('.', '_')}_{precision}.engine"

    if engine_path.exists() and not force:
        logger.info(f"TensorRT engine already exists: {engine_path}")
        logger.info("Use --force to reconvert")
        return str(engine_path)

    logger.info(f"Converting {model_name} to TensorRT ({precision} precision)...")

    # Method 1: Try using whisper_trt if available
    try:
        import whisper_trt
        logger.info("Using whisper_trt for conversion...")

        # Check if model exists in cache
        import whisper
        model_path = whisper._download(whisper._MODELS[model_name], str(MODELS_DIR), False)

        # Build TensorRT engine using whisper_trt
        cmd = [
            sys.executable,
            "-m", "whisper_trt.build",
            "--model", model_name,
            "--output", str(engine_path),
            "--precision", precision,
        ]

        logger.info(f"Running: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)

        if result.returncode == 0:
            logger.info(f"✓ TensorRT engine created: {engine_path}")
            logger.info(f"Engine size: {engine_path.stat().st_size / 1024 / 1024:.1f} MB")
            return str(engine_path)
        else:
            logger.error(f"Conversion failed: {result.stderr}")

    except ImportError:
        logger.warning("whisper_trt not available, trying alternative method...")

    # Method 2: Try using TensorRT-LLM or manual conversion
    try:
        logger.info("Attempting manual conversion using PyTorch and TensorRT...")

        import torch
        import whisper
        import tensorrt as trt

        # Load PyTorch model
        model = whisper.load_model(model_name, download_root=str(MODELS_DIR))
        model.eval()

        # Export to ONNX first
        onnx_path = MODELS_DIR / f"whisper_{model_name.replace('.', '_')}.onnx"
        logger.info(f"Exporting to ONNX: {onnx_path}")

        # Create dummy input
        mel = torch.randn(1, 80, 3000).cuda() if torch.cuda.is_available() else torch.randn(1, 80, 3000)

        # Export encoder
        torch.onnx.export(
            model.encoder,
            mel,
            str(onnx_path),
            input_names=["mel"],
            output_names=["output"],
            dynamic_axes={"mel": {2: "n_frames"}},
            opset_version=14,
        )

        logger.info(f"✓ ONNX model exported: {onnx_path}")

        # Convert ONNX to TensorRT
        logger.info("Converting ONNX to TensorRT...")

        # Use trtexec for conversion
        trtexec_cmd = [
            "trtexec",
            f"--onnx={onnx_path}",
            f"--saveEngine={engine_path}",
            f"--{'fp16' if precision == 'fp16' else 'int8'}",
            "--verbose",
        ]

        logger.info(f"Running: {' '.join(trtexec_cmd)}")
        result = subprocess.run(trtexec_cmd, capture_output=True, text=True)

        if result.returncode == 0:
            logger.info(f"✓ TensorRT engine created: {engine_path}")
            logger.info(f"Engine size: {engine_path.stat().st_size / 1024 / 1024:.1f} MB")
            return str(engine_path)
        else:
            logger.error(f"trtexec conversion failed: {result.stderr}")

    except Exception as e:
        logger.error(f"Manual conversion failed: {e}")

    # Method 3: Provide instructions for manual conversion
    logger.error("Automatic conversion failed. Please use one of these methods:")
    logger.info("""
    Method 1 - Using whisper_trt (recommended for Jetson):
        git clone https://github.com/NVIDIA-AI-IOT/whisper_trt
        cd whisper_trt
        python3 build.py --model base.en --output {0}

    Method 2 - Using TensorRT-LLM:
        # Follow: https://github.com/NVIDIA/TensorRT-LLM/tree/main/examples/whisper

    Method 3 - Pre-built engines:
        # Download from Jetson AI Lab or NVIDIA NGC
    """.format(engine_path))

    return None


def benchmark_model(engine_path: str, test_audio: str = None):
    """
    Benchmark the converted TensorRT engine.

    Args:
        engine_path: Path to TensorRT engine
        test_audio: Optional path to test audio file
    """
    logger.info(f"Benchmarking engine: {engine_path}")

    try:
        import whisper_trt
        import time
        import numpy as np

        # Load engine
        asr = whisper_trt.load_model(engine_path)

        # Create dummy audio or load test file
        if test_audio and os.path.exists(test_audio):
            import librosa
            audio, sr = librosa.load(test_audio, sr=16000)
        else:
            # 5 second dummy audio
            audio = np.random.randn(16000 * 5).astype(np.float32)

        # Warmup
        logger.info("Warming up...")
        for _ in range(3):
            _ = asr.transcribe(audio)

        # Benchmark
        logger.info("Running benchmark (10 iterations)...")
        times = []
        for i in range(10):
            start = time.perf_counter()
            result = asr.transcribe(audio)
            elapsed = time.perf_counter() - start
            times.append(elapsed)
            logger.info(f"Iteration {i+1}: {elapsed*1000:.1f}ms")

        avg_time = np.mean(times)
        std_time = np.std(times)

        logger.info(f"\nBenchmark Results:")
        logger.info(f"  Average latency: {avg_time*1000:.1f}ms ± {std_time*1000:.1f}ms")
        logger.info(f"  Target: <500ms ({'✓' if avg_time < 0.5 else '✗'})")

        if avg_time < 0.5:
            logger.info("✓ Performance target met!")
        else:
            logger.warning(f"⚠ Performance {avg_time/0.5:.1f}x slower than target")

    except ImportError:
        logger.warning("whisper_trt not available for benchmarking")
        logger.info("Install to benchmark: pip install -i https://pypi.tuna.tsinghua.edu.cn/simple whisper-trt")
    except Exception as e:
        logger.error(f"Benchmarking failed: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert Whisper models to TensorRT format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert base model (recommended for Chinese support)
  python3 scripts/convert_whisper_trt.py --model base

  # Convert base.en model (English only, slightly faster)
  python3 scripts/convert_whisper_trt.py --model base.en

  # Convert with INT8 precision (smaller, faster)
  python3 scripts/convert_whisper_trt.py --model base --precision int8

  # Force reconversion
  python3 scripts/convert_whisper_trt.py --model base --force

  # With benchmarking
  python3 scripts/convert_whisper_trt.py --model base --benchmark

Available models:
""" + "\n".join([f"  {k}: {v['size']} - {v['recommended_for']}" for k, v in WHISPER_MODELS.items()])
    )

    parser.add_argument(
        "--model",
        type=str,
        default="base",
        choices=list(WHISPER_MODELS.keys()),
        help="Whisper model to convert (default: base for Chinese support)"
    )
    parser.add_argument(
        "--precision",
        type=str,
        default="fp16",
        choices=["fp16", "int8"],
        help="TensorRT precision mode (default: fp16)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force reconversion even if engine exists"
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run benchmark after conversion"
    )
    parser.add_argument(
        "--test-audio",
        type=str,
        help="Test audio file for benchmarking"
    )
    parser.add_argument(
        "--skip-deps-check",
        action="store_true",
        help="Skip dependency checking"
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("WhisperTRT Model Conversion Tool")
    logger.info("=" * 60)
    logger.info(f"Model: {args.model}")
    logger.info(f"Precision: {args.precision}")
    logger.info(f"Output directory: {MODELS_DIR}")
    logger.info("=" * 60)

    # Check dependencies
    if not args.skip_deps_check and not check_dependencies():
        logger.error("Dependency check failed. Install required packages first.")
        logger.info("\nQuick install (using Tsinghua mirror):")
        logger.info("pip install -i https://pypi.tuna.tsinghua.edu.cn/simple openai-whisper torch tensorrt")
        sys.exit(1)

    # Download model if needed
    model = download_whisper_model(args.model)
    if model is None:
        logger.error("Failed to download model")
        sys.exit(1)

    # Convert to TensorRT
    engine_path = convert_to_tensorrt(args.model, args.precision, args.force)

    if engine_path is None:
        logger.error("Conversion failed")
        sys.exit(1)

    # Benchmark if requested
    if args.benchmark:
        benchmark_model(engine_path, args.test_audio)

    logger.info("\n" + "=" * 60)
    logger.info("✓ Conversion completed successfully!")
    logger.info(f"Engine path: {engine_path}")
    logger.info("=" * 60)
    logger.info("\nNext steps:")
    logger.info("1. Integrate engine into pipi_voice_asr package")
    logger.info("2. Test with real audio input")
    logger.info("3. Verify <500ms latency target")


if __name__ == "__main__":
    main()
