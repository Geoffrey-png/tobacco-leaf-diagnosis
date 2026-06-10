from __future__ import annotations

import argparse
import os
from pathlib import Path

from train_yolo import DEFAULT_DATA, DEFAULT_NAME, DEFAULT_PROJECT, train_device_arg, validate_dataset


ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_WEIGHTS = ROOT / "runs" / DEFAULT_NAME / "weights" / "best.pt"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate a trained YOLO tobacco detection model.")
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS, help="Path to YOLO weights.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Ultralytics dataset yaml.")
    parser.add_argument("--imgsz", type=int, default=640, help="Evaluation image size.")
    parser.add_argument("--batch", type=int, default=8, help="Evaluation batch size.")
    parser.add_argument("--device", default="auto", help="Evaluation device: auto, cpu, 0, 0,1, etc.")
    parser.add_argument("--split", choices=["val", "test"], default="val", help="Dataset split to evaluate.")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT, help="Ultralytics project output directory.")
    parser.add_argument("--name", default=f"{DEFAULT_NAME}_eval", help="Ultralytics evaluation run name.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.weights = args.weights.resolve()
    args.data = args.data.resolve()
    args.project = args.project.resolve()

    if not args.weights.exists():
        raise SystemExit(f"Weights file is missing: {args.weights}")

    validate_dataset(args.data)

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit("Ultralytics is not installed. Run .\\scripts\\setup-training.ps1 first.") from exc

    print("YOLO evaluation configuration")
    print(f"  weights: {args.weights}")
    print(f"  data: {args.data}")
    print(f"  split: {args.split}")
    print(f"  imgsz: {args.imgsz}")
    print(f"  batch: {args.batch}")
    print(f"  device: {args.device}")

    model = YOLO(str(args.weights))
    model.val(
        data=str(args.data),
        imgsz=args.imgsz,
        batch=args.batch,
        device=train_device_arg(args.device),
        split=args.split,
        project=str(args.project),
        name=args.name,
    )


if __name__ == "__main__":
    main()
