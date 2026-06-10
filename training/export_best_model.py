from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from train_yolo import DEFAULT_NAME


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "runs" / DEFAULT_NAME / "weights" / "best.pt"
DEFAULT_TARGET = ROOT / "models" / "best.pt"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Copy trained best.pt into models/best.pt.")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="Source best.pt from a training run.")
    parser.add_argument("--target", type=Path, default=DEFAULT_TARGET, help="Target model path used by the backend.")
    parser.add_argument("--force", action="store_true", help="Overwrite target if it already exists.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.source.resolve()
    target = args.target.resolve()

    if not source.exists():
        raise SystemExit(f"Source best.pt is missing: {source}")
    if target.exists() and not args.force:
        raise SystemExit(f"Target already exists: {target}. Use --force to overwrite it.")

    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    print(f"Exported model: {target}")


if __name__ == "__main__":
    main()
