from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_DATA = ROOT / "training" / "dataset.clean.yaml"
DEFAULT_PROJECT = ROOT / "runs"
DEFAULT_NAME = "tobacco_clean_v1"
DEFAULT_MODEL = "yolo11n.pt"


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit("PyYAML is not installed. Run .\\scripts\\setup-training.ps1 first.") from exc

    if not path.exists():
        raise SystemExit(f"Dataset yaml is missing: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"Invalid dataset yaml: {path}")
    return data


def resolve_dataset_root(data_yaml: Path, data: dict[str, Any]) -> Path:
    raw_path = data.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise SystemExit("Dataset yaml must define a non-empty path.")
    dataset_root = Path(raw_path)
    if not dataset_root.is_absolute():
        dataset_root = data_yaml.parent / dataset_root
    return dataset_root.resolve()


def validate_dataset(data_yaml: Path) -> dict[str, Any]:
    data = load_yaml(data_yaml)
    dataset_root = resolve_dataset_root(data_yaml, data)
    names = data.get("names")
    nc = data.get("nc")

    if not isinstance(names, list) or not names:
        raise SystemExit("Dataset yaml must define a non-empty names list.")
    if nc != len(names):
        raise SystemExit(f"Dataset nc ({nc}) does not match names length ({len(names)}).")
    if not dataset_root.exists():
        raise SystemExit(f"Dataset root is missing: {dataset_root}")

    checked_splits: list[dict[str, Any]] = []
    split_keys = {"train": "train", "val": "valid", "test": "test"}
    for yaml_key, display_name in split_keys.items():
        split_rel = data.get(yaml_key)
        if not isinstance(split_rel, str) or not split_rel.strip():
            raise SystemExit(f"Dataset yaml must define {yaml_key}.")
        image_dir = (dataset_root / split_rel).resolve()
        label_dir = image_dir.parent / "labels"
        if not image_dir.exists():
            raise SystemExit(f"{display_name} image directory is missing: {image_dir}")
        if not label_dir.exists():
            raise SystemExit(f"{display_name} label directory is missing: {label_dir}")
        image_count = count_images(image_dir)
        label_count = len(list(label_dir.glob("*.txt")))
        if image_count == 0:
            raise SystemExit(f"{display_name} split has no images: {image_dir}")
        checked_splits.append(
            {
                "split": display_name,
                "images": image_count,
                "labels": label_count,
                "image_dir": image_dir,
                "label_dir": label_dir,
            }
        )

    return {
        "dataset_root": dataset_root,
        "class_count": len(names),
        "names": names,
        "splits": checked_splits,
    }


def count_images(path: Path) -> int:
    image_exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    return sum(1 for file in path.iterdir() if file.suffix.lower() in image_exts)


def train_device_arg(value: str) -> str | None:
    return None if value == "auto" else value


def print_config(args: argparse.Namespace, dataset_info: dict[str, Any]) -> None:
    print("YOLO training configuration")
    print(f"  model: {args.model}")
    print(f"  data: {args.data}")
    print(f"  dataset root: {dataset_info['dataset_root']}")
    print(f"  classes: {dataset_info['class_count']}")
    print(f"  imgsz: {args.imgsz}")
    print(f"  epochs: {args.epochs}")
    print(f"  batch: {args.batch}")
    print(f"  device: {args.device}")
    print(f"  patience: {args.patience}")
    print(f"  project: {args.project}")
    print(f"  name: {args.name}")
    for split in dataset_info["splits"]:
        print(f"  {split['split']}: {split['images']} images, {split['labels']} labels")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train YOLO for tobacco plant disease detection.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="Initial YOLO weights or model name.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Ultralytics dataset yaml.")
    parser.add_argument("--imgsz", type=int, default=640, help="Training image size.")
    parser.add_argument("--epochs", type=int, default=80, help="Training epochs.")
    parser.add_argument("--batch", type=int, default=8, help="Training batch size.")
    parser.add_argument("--device", default="auto", help="Training device: auto, cpu, 0, 0,1, etc.")
    parser.add_argument("--patience", type=int, default=20, help="Early stopping patience.")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT, help="Ultralytics project output directory.")
    parser.add_argument("--name", default=DEFAULT_NAME, help="Ultralytics run name.")
    parser.add_argument("--exist-ok", action="store_true", help="Allow reusing the same output run directory.")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print config without training.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.data = args.data.resolve()
    args.project = args.project.resolve()
    dataset_info = validate_dataset(args.data)
    print_config(args, dataset_info)

    if args.dry_run:
        print("Dry run passed. Training was not started.")
        return

    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit("Ultralytics is not installed. Run .\\scripts\\setup-training.ps1 first.") from exc

    model = YOLO(args.model)
    model.train(
        data=str(args.data),
        imgsz=args.imgsz,
        epochs=args.epochs,
        batch=args.batch,
        device=train_device_arg(args.device),
        patience=args.patience,
        project=str(args.project),
        name=args.name,
        exist_ok=args.exist_ok,
    )


if __name__ == "__main__":
    main()
