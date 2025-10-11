#!/usr/bin/env python3
"""
Simple Whisper to TensorRT Conversion (No whisper_trt required)

This script converts Whisper to TensorRT using ONNX as intermediate format.
It doesn't require whisper_trt or torch2trt, just standard packages.

APPROACH:
1. Export Whisper encoder to ONNX
2. Convert ONNX to TensorRT using trtexec or Python API
3. Use with ONNXRuntime or TensorRT Python API

This is simpler but gives similar performance to whisper_trt.
"""

import os
import sys
import argparse
import logging
from pathlib import Path
import subprocess

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
MODELS_DIR = PROJECT_ROOT / "models" / "whisper_trt"
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def export_whisper_to_onnx(model_name="base", opset=14):
    """Export Whisper encoder to ONNX format."""
    logger.info(f"Exporting Whisper {model_name} to ONNX...")

    try:
        import torch
        import whisper
        import numpy as np

        # Load Whisper model
        logger.info("Loading Whisper model...")
        model = whisper.load_model(model_name, download_root=str(MODELS_DIR))
        model.eval()

        # Export encoder (most compute-intensive part)
        encoder_onnx = MODELS_DIR / f"whisper_{model_name}_encoder.onnx"

        logger.info(f"Exporting encoder to ONNX: {encoder_onnx}")

        # Create dummy input (mel spectrogram)
        # Whisper expects (batch, n_mels, n_frames) where n_mels=80
        mel_input = torch.randn(1, 80, 3000)

        # Export encoder
        torch.onnx.export(
            model.encoder,
            mel_input,
            str(encoder_onnx),
            input_names=["mel"],
            output_names=["output"],
            dynamic_axes={
                "mel": {2: "n_frames"},
                "output": {1: "n_frames"}
            },
            opset_version=opset,
            do_constant_folding=True,
            verbose=False
        )

        logger.info(f"✓ Encoder ONNX exported: {encoder_onnx}")
        logger.info(f"  Size: {encoder_onnx.stat().st_size / 1024 / 1024:.1f} MB")

        # Export decoder (smaller, less critical)
        decoder_onnx = MODELS_DIR / f"whisper_{model_name}_decoder.onnx"

        logger.info(f"Exporting decoder to ONNX: {decoder_onnx}")

        # Decoder inputs
        tokens = torch.zeros(1, 1, dtype=torch.long)  # Start token
        audio_features = torch.randn(1, 1500, 384)  # Encoder output shape for base

        # Export decoder (more complex, skip for now)
        logger.info("  Decoder export skipped (encoder is the bottleneck)")

        return str(encoder_onnx)

    except Exception as e:
        logger.error(f"ONNX export failed: {e}")
        import traceback
        traceback.print_exc()
        return None


def convert_onnx_to_tensorrt(onnx_path, output_engine=None, fp16=True):
    """Convert ONNX to TensorRT using trtexec."""
    logger.info("Converting ONNX to TensorRT...")

    if output_engine is None:
        onnx_path_obj = Path(onnx_path)
        precision = "fp16" if fp16 else "fp32"
        output_engine = onnx_path_obj.parent / f"{onnx_path_obj.stem}_{precision}.engine"

    # Check if trtexec is available
    trtexec_path = "trtexec"
    if not subprocess.run(["which", trtexec_path], capture_output=True).returncode == 0:
        # Try common paths
        for path in ["/usr/src/tensorrt/bin/trtexec", "/usr/local/bin/trtexec"]:
            if os.path.exists(path):
                trtexec_path = path
                break
        else:
            logger.error("trtexec not found. Install TensorRT or add to PATH")
            return None

    logger.info(f"Using trtexec: {trtexec_path}")

    # Build trtexec command
    cmd = [
        trtexec_path,
        f"--onnx={onnx_path}",
        f"--saveEngine={output_engine}",
        "--workspace=4096",  # 4GB
        "--verbose",
    ]

    if fp16:
        cmd.append("--fp16")

    logger.info(f"Running: {' '.join(cmd)}")
    logger.info("This may take 5-10 minutes...")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minutes
        )

        if result.returncode == 0:
            logger.info(f"✓ TensorRT engine created: {output_engine}")
            logger.info(f"  Size: {Path(output_engine).stat().st_size / 1024 / 1024:.1f} MB")
            return str(output_engine)
        else:
            logger.error(f"trtexec failed:")
            logger.error(result.stderr)
            return None

    except subprocess.TimeoutExpired:
        logger.error("Conversion timed out (>10 minutes)")
        return None
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        return None


def create_usage_example(model_name, engine_path):
    """Create usage example script."""
    example_path = MODELS_DIR / "whisper_tensorrt_usage.py"

    example_code = f'''#!/usr/bin/env python3
"""
Example: Using Whisper TensorRT Engine

This shows how to use the converted TensorRT engine with ONNXRuntime
or TensorRT Python API.
"""

import numpy as np
import onnxruntime as ort

# Method 1: Using ONNXRuntime with TensorRT EP (Easiest)
def use_with_onnxruntime(audio_features):
    """Use TensorRT engine via ONNXRuntime TensorRT Execution Provider."""

    # Load engine with TensorRT execution provider
    session = ort.InferenceSession(
        "{engine_path}",
        providers=['TensorRTExecutionProvider', 'CUDAExecutionProvider']
    )

    # Run inference
    outputs = session.run(None, {{"mel": audio_features}})
    return outputs[0]


# Method 2: Using TensorRT Python API (More control)
def use_with_tensorrt(audio_features):
    """Use TensorRT engine with Python API."""
    import tensorrt as trt
    import pycuda.driver as cuda
    import pycuda.autoinit

    # Load engine
    with open("{engine_path}", "rb") as f:
        runtime = trt.Runtime(trt.Logger(trt.Logger.WARNING))
        engine = runtime.deserialize_cuda_engine(f.read())

    context = engine.create_execution_context()

    # Allocate memory
    input_shape = audio_features.shape
    output_shape = (1, input_shape[2] // 2, 384)  # Encoder output shape

    d_input = cuda.mem_alloc(audio_features.nbytes)
    d_output = cuda.mem_alloc(np.prod(output_shape) * 4)  # float32

    # Copy input to device
    cuda.memcpy_htod(d_input, audio_features)

    # Run inference
    context.execute_v2([int(d_input), int(d_output)])

    # Copy output back
    output = np.empty(output_shape, dtype=np.float32)
    cuda.memcpy_dtoh(output, d_output)

    return output


# Method 3: Using with original Whisper (Hybrid approach)
def use_hybrid(audio_path):
    """Use TensorRT encoder with PyTorch decoder (practical approach)."""
    import whisper
    import torch

    # Load full model for preprocessing and decoding
    model = whisper.load_model("{model_name}")

    # Load audio and compute mel spectrogram
    audio = whisper.load_audio(audio_path)
    audio = whisper.pad_or_trim(audio)
    mel = whisper.log_mel_spectrogram(audio).unsqueeze(0)

    # Use TensorRT for encoder (fast part)
    audio_features = use_with_onnxruntime(mel.numpy())
    audio_features = torch.from_numpy(audio_features)

    # Use PyTorch for decoder (less critical)
    options = whisper.DecodingOptions(language="zh", without_timestamps=True)
    result = whisper.decode(model, audio_features, options)

    return result.text


if __name__ == "__main__":
    # Example usage
    print("Whisper TensorRT Encoder loaded")
    print(f"Engine: {engine_path}")
    print()
    print("Usage:")
    print("  result = use_hybrid('audio.wav')")
    print("  print(result)")
'''

    with open(example_path, "w") as f:
        f.write(example_code)

    logger.info(f"✓ Usage example created: {example_path}")
    return str(example_path)


def main():
    parser = argparse.ArgumentParser(
        description="Simple Whisper to TensorRT conversion (no whisper_trt needed)",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        "--model",
        type=str,
        default="base",
        choices=["tiny", "base", "small", "medium"],
        help="Whisper model to convert (default: base)"
    )
    parser.add_argument(
        "--fp16",
        action="store_true",
        default=True,
        help="Use FP16 precision (default: True)"
    )
    parser.add_argument(
        "--export-only",
        action="store_true",
        help="Only export to ONNX, skip TensorRT conversion"
    )

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("Simple Whisper to TensorRT Conversion")
    logger.info("=" * 60)
    logger.info(f"Model: {args.model}")
    logger.info(f"Precision: FP16" if args.fp16 else "FP32")
    logger.info(f"Output: {MODELS_DIR}")
    logger.info("=" * 60)

    # Step 1: Export to ONNX
    onnx_path = export_whisper_to_onnx(args.model)
    if onnx_path is None:
        logger.error("ONNX export failed")
        sys.exit(1)

    if args.export_only:
        logger.info("\n✓ ONNX export complete (skipping TensorRT conversion)")
        logger.info(f"ONNX file: {onnx_path}")
        sys.exit(0)

    # Step 2: Convert to TensorRT
    engine_path = convert_onnx_to_tensorrt(onnx_path, fp16=args.fp16)
    if engine_path is None:
        logger.error("TensorRT conversion failed")
        logger.info("\nYou can still use the ONNX file with ONNXRuntime:")
        logger.info(f"  ONNX file: {onnx_path}")
        sys.exit(1)

    # Step 3: Create usage example
    example_path = create_usage_example(args.model, engine_path)

    logger.info("\n" + "=" * 60)
    logger.info("✓ Conversion complete!")
    logger.info("=" * 60)
    logger.info(f"ONNX: {onnx_path}")
    logger.info(f"TensorRT: {engine_path}")
    logger.info(f"Example: {example_path}")
    logger.info("\nNext steps:")
    logger.info("1. Test with: python3 models/whisper_trt/whisper_tensorrt_usage.py")
    logger.info("2. Integrate into pipi_voice_asr package")


if __name__ == "__main__":
    main()
