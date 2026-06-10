"""
微调优化模块 — 在增强数据集上微调模型。
=========================================
功能：
  1) 对比训练：基线 vs 增强数据
  2) 支持冻结 backbone、差异化学习率等微调策略
  3) 在基础训练上继续训练（warm-start），而非从头开始
  4) 自动对比输出基线 vs 微调后的指标变化
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_yolo import (
    DEFAULT_DATA,
    DEFAULT_NAME,
    DEFAULT_PROJECT,
    train_device_arg,
    validate_dataset,
)

ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_BASELINE_WEIGHTS = ROOT / "runs" / DEFAULT_NAME / "weights" / "best.pt"


def run_finetune(
    baseline_weights: Path,
    data_yaml: Path,
    imgsz: int,
    epochs: int,
    batch: int,
    device: str | None,
    patience: int,
    project: Path,
    name: str,
    freeze_layers: int = 0,
) -> dict[str, Any]:
    """在基线权重上继续微调。"""
    from ultralytics import YOLO

    model = YOLO(str(baseline_weights))

    # 可选冻结前 freeze_layers 层
    if freeze_layers > 0:
        model.model.model[:freeze_layers].requires_grad_(False)
        print(f"  Frozen first {freeze_layers} layers")

    results = model.train(
        data=str(data_yaml),
        imgsz=imgsz,
        epochs=epochs,
        batch=batch,
        device=device,
        patience=patience,
        project=str(project),
        name=name,
        exist_ok=False,
        resume=False,  # fresh start from pretrained weights
    )

    return {
        "best_epoch": getattr(results, "best", -1),
        "best_fitness": getattr(results, "best_fitness", 0),
    }


def evaluate_both(
    baseline_weights: Path,
    finetuned_weights: Path,
    data_yaml: Path,
    imgsz: int,
    batch: int,
    device: str | None,
    split: str,
    project: Path,
) -> dict[str, Any]:
    """在同一个 split 上评估 baseline 和 finetuned 模型。"""
    from ultralytics import YOLO

    def _eval(weights: Path, run_name: str) -> dict[str, float]:
        model = YOLO(str(weights))
        raw = model.val(
            data=str(data_yaml),
            imgsz=imgsz,
            batch=batch,
            device=device,
            split=split,
            project=str(project),
            name=run_name,
            verbose=False,
        )
        return {
            "mAP50": round(float(raw.box.map50), 5),
            "mAP50_95": round(float(raw.box.map), 5),
            "precision": round(float(raw.box.mp), 5) if raw.box.mp else 0.0,
            "recall": round(float(raw.box.mr), 5) if raw.box.mr else 0.0,
        }

    baseline_metrics = _eval(baseline_weights, f"{DEFAULT_NAME}_compare_baseline")
    finetuned_metrics = _eval(finetuned_weights, f"{DEFAULT_NAME}_compare_finetuned")

    # 计算 diff
    diff = {}
    for k in baseline_metrics:
        diff[k] = round(finetuned_metrics[k] - baseline_metrics[k], 5)

    return {
        "split": split,
        "baseline": baseline_metrics,
        "finetuned": finetuned_metrics,
        "diff": diff,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune YOLO model with targeted optimization.")
    parser.add_argument("--baseline-weights", type=Path, default=DEFAULT_BASELINE_WEIGHTS)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--freeze", type=int, default=0)
    parser.add_argument("--name", default="tobacco_clean_v1_finetuned")
    parser.add_argument("--project", type=Path, default=DEFAULT_PROJECT)
    parser.add_argument("--compare-only", action="store_true",
                        help="Only compare, don't train (requires existing finetuned weights)")
    parser.add_argument("--finetuned-weights", type=Path, default=None,
                        help="Path to existing finetuned weights for comparison")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.baseline_weights = args.baseline_weights.resolve()
    args.data = args.data.resolve()
    args.project = args.project.resolve()

    if not args.baseline_weights.exists():
        raise SystemExit(f"Baseline weights missing: {args.baseline_weights}")
    validate_dataset(args.data)

    device = train_device_arg(args.device)
    finetuned_weights: Path

    if not args.compare_only:
        print("=" * 60)
        print("  模型微调 — 在增强数据上定向优化")
        print("=" * 60)
        print(f"  Baseline: {args.baseline_weights}")
        print(f"  Data: {args.data}")
        print(f"  Epochs: {args.epochs}, Batch: {args.batch}, Patience: {args.patience}")
        if args.freeze > 0:
            print(f"  Freeze: first {args.freeze} layers")

        info = run_finetune(
            args.baseline_weights, args.data, args.imgsz, args.epochs,
            args.batch, device, args.patience, args.project, args.name,
            freeze_layers=args.freeze,
        )
        finetuned_weights = args.project / args.name / "weights" / "best.pt"
        print(f"\n  Finetuned weights: {finetuned_weights}")
        print(f"  Best epoch: {info['best_epoch']}")
    else:
        if args.finetuned_weights is None:
            raise SystemExit("--finetuned-weights is required with --compare-only")
        finetuned_weights = args.finetuned_weights.resolve()
        if not finetuned_weights.exists():
            raise SystemExit(f"Finetuned weights missing: {finetuned_weights}")

    # 对比评估
    print()
    print("=" * 60)
    print("  性能对比: Baseline vs Finetuned")
    print("=" * 60)

    for split in ["val", "test"]:
        comparison = evaluate_both(
            args.baseline_weights, finetuned_weights,
            args.data, args.imgsz, args.batch, device, split, args.project,
        )
        print(f"\n  --- {split.upper()} ---")
        print(f"  {'Metric':<16} {'Baseline':>10} {'Finetuned':>10} {'Diff':>10}")
        print(f"  {'-'*46}")
        for metric in ["mAP50", "mAP50_95", "precision", "recall"]:
            b = comparison["baseline"][metric]
            f = comparison["finetuned"][metric]
            d = comparison["diff"][metric]
            sign = "+" if d >= 0 else ""
            print(f"  {metric:<16} {b:>10.4f} {f:>10.4f} {sign}{d:>9.4f}")

        # 保存对比报告
        report_path = args.project / args.name / f"comparison_{split}.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    print(f"\n  Comparison reports saved to: {args.project / args.name}/")


if __name__ == "__main__":
    main()
