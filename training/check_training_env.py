from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))


def module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def module_version(name: str) -> str:
    if not module_available(name):
        return "not_installed"
    module = __import__(name)
    return str(getattr(module, "__version__", "unknown"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Check YOLO training environment.")
    parser.add_argument("--require-cuda", action="store_true", help="Exit with an error if CUDA is unavailable.")
    args = parser.parse_args()

    print("Training environment")
    print(f"  python: {sys.version.split()[0]}")
    print(f"  platform: {platform.platform()}")
    print(f"  ultralytics: {module_version('ultralytics')}")
    print(f"  torch: {module_version('torch')}")
    print(f"  torchvision: {module_version('torchvision')}")

    if not module_available("torch"):
        if args.require_cuda:
            raise SystemExit("Torch is not installed. Run .\\scripts\\setup-training-gpu.ps1 first.")
        print("  cuda_available: false")
        print("  cuda_device_count: 0")
        return

    import torch

    cuda_available = torch.cuda.is_available()
    device_count = torch.cuda.device_count() if cuda_available else 0
    print(f"  cuda_available: {str(cuda_available).lower()}")
    print(f"  cuda_device_count: {device_count}")
    print(f"  torch_cuda: {getattr(torch.version, 'cuda', None)}")

    if cuda_available:
        for index in range(device_count):
            name = torch.cuda.get_device_name(index)
            props = torch.cuda.get_device_properties(index)
            total_gb = props.total_memory / (1024**3)
            print(f"  gpu_{index}: {name}, {total_gb:.1f} GB")
    elif args.require_cuda:
        raise SystemExit("CUDA is not available in the training environment. Stop before GPU training.")


if __name__ == "__main__":
    main()
