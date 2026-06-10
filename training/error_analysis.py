"""
错误分析模块 — 对模型误判(FP)和漏判(FN)进行聚类与特征提取。
=============================================================
功能：
  1) 在 test 集上逐图推理，收集所有 FP 和 FN 样本
  2) 对误判按类别、置信度、目标大小等维度聚类
  3) 提取错误模式（如小目标漏检、相似类别混淆）
  4) 生成错误分析报告，为后续数据增强提供方向
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_yolo import DEFAULT_DATA, DEFAULT_NAME, DEFAULT_PROJECT, load_yaml

ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_WEIGHTS = ROOT / "runs" / DEFAULT_NAME / "weights" / "best.pt"
DEFAULT_OUTPUT = ROOT / "runs" / f"{DEFAULT_NAME}_diagnosis"


# ================================================================
#  IOU 计算
# ================================================================


def compute_iou(box_a: list[float], box_b: list[float]) -> float:
    """计算两个 YOLO 框 (cx,cy,w,h 归一化) 的 IoU。"""
    ax1, ay1 = box_a[0] - box_a[2] / 2, box_a[1] - box_a[3] / 2
    ax2, ay2 = box_a[0] + box_a[2] / 2, box_a[1] + box_a[3] / 2
    bx1, by1 = box_b[0] - box_b[2] / 2, box_b[1] - box_b[3] / 2
    bx2, by2 = box_b[0] + box_b[2] / 2, box_b[1] + box_b[3] / 2

    inter_x1 = max(ax1, bx1)
    inter_y1 = max(ay1, by1)
    inter_x2 = min(ax2, bx2)
    inter_y2 = min(ay2, by2)

    if inter_x2 <= inter_x1 or inter_y2 <= inter_y1:
        return 0.0

    inter_area = (inter_x2 - inter_x1) * (inter_y2 - inter_y1)
    area_a = (ax2 - ax1) * (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)
    union = area_a + area_b - inter_area
    return inter_area / union if union > 0 else 0.0


# ================================================================
#  误判收集
# ================================================================


def load_ground_truth(label_dir: Path, image_stem: str, img_w: int, img_h: int) -> list[dict[str, Any]]:
    """从 YOLO 标签文件加载归一化的 ground truth。"""
    label_path = label_dir / f"{image_stem}.txt"
    if not label_path.exists():
        return []
    gt = []
    for line in label_path.read_text(encoding="utf-8").strip().splitlines():
        parts = line.strip().split()
        if len(parts) >= 5:
            cls_id = int(parts[0])
            cx, cy, w, h = map(float, parts[1:5])
            area = w * h  # 归一化面积
            gt.append({
                "class_id": cls_id,
                "bbox": [cx, cy, w, h],
                "area": area,
                "pixel_w": w * img_w,
                "pixel_h": h * img_h,
            })
    return gt


def match_predictions(
    preds: list[dict[str, Any]],
    gts: list[dict[str, Any]],
    iou_threshold: float = 0.5,
) -> tuple[list[dict], list[dict], list[dict]]:
    """
    将预测框与 GT 匹配，返回 (TP, FP, FN)。
    使用简单贪心匹配：对每个 GT，选择同类别且 IoU 最高的 pred。
    """
    matched_gt = set()
    matched_pred = set()
    tp_list = []

    # 贪心匹配
    for gi, gt in enumerate(gts):
        best_iou = iou_threshold
        best_pi = -1
        for pi, pred in enumerate(preds):
            if pi in matched_pred:
                continue
            if pred["class_id"] != gt["class_id"]:
                continue
            iou = compute_iou(pred["bbox_norm"], gt["bbox"])
            if iou > best_iou:
                best_iou = iou
                best_pi = pi
        if best_pi >= 0:
            matched_gt.add(gi)
            matched_pred.add(best_pi)
            tp_list.append({"gt": gt, "pred": preds[best_pi], "iou": best_iou})

    fp_list = [preds[pi] for pi in range(len(preds)) if pi not in matched_pred]
    fn_list = [gts[gi] for gi in range(len(gts)) if gi not in matched_gt]

    return tp_list, fp_list, fn_list


def collect_errors(
    model,
    image_dir: Path,
    label_dir: Path,
    class_names: list[str],
    conf_threshold: float = 0.25,
    max_images: int = 0,
) -> dict[str, Any]:
    """
    在图像目录上逐张推理，收集所有 FP 和 FN 样本。
    返回按类别和错误类型分类的样本列表。
    """
    all_fp: list[dict] = []
    all_fn: list[dict] = []
    by_class_fn: dict[str, list[dict]] = defaultdict(list)
    by_class_fp: dict[str, list[dict]] = defaultdict(list)
    confusion_pairs: dict[tuple[str, str], int] = defaultdict(int)
    small_obj_fn = 0  # 小目标 (< 5% 面积) 漏检

    image_files = sorted(
        [f for f in image_dir.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}]
    )
    if max_images > 0:
        image_files = image_files[:max_images]

    print(f"  Processing {len(image_files)} images ...")
    for idx, img_path in enumerate(image_files):
        if idx % 50 == 0:
            print(f"    {idx}/{len(image_files)}")

        # 获取图片尺寸
        try:
            with Image.open(img_path) as im:
                img_w, img_h = im.size
        except Exception:
            continue

        # YOLO 推理
        results = model(str(img_path), conf=conf_threshold, verbose=False)
        preds = []
        if results and results[0].boxes is not None:
            boxes = results[0].boxes
            for i in range(len(boxes)):
                cls_id = int(boxes.cls[i].item())
                conf = float(boxes.conf[i].item())
                xywhn = boxes.xywhn[i].tolist()
                xyxy = boxes.xyxy[i].tolist()
                preds.append({
                    "class_id": cls_id,
                    "class_name": class_names[cls_id] if cls_id < len(class_names) else "unknown",
                    "confidence": conf,
                    "bbox_norm": xywhn,
                    "bbox_pixel": xyxy,
                    "area_norm": xywhn[2] * xywhn[3],
                    "area_pixel": (xyxy[2] - xyxy[0]) * (xyxy[3] - xyxy[1]),
                })

        gts = load_ground_truth(label_dir, img_path.stem, img_w, img_h)
        if not gts and not preds:
            continue

        _, fp_list, fn_list = match_predictions(preds, gts)

        # 记录 FP
        for fp in fp_list:
            fp["image"] = str(img_path.name)
            fp["image_w"] = img_w
            fp["image_h"] = img_h
            all_fp.append(fp)
            cname = fp.get("class_name", "unknown")
            by_class_fp[cname].append(fp)

        # 记录 FN — 并尝试关联最可能的预测类别
        for fn in fn_list:
            fn["image"] = str(img_path.name)
            fn["image_w"] = img_w
            fn["image_h"] = img_h
            fn["gt_class_name"] = class_names[fn["class_id"]] if fn["class_id"] < len(class_names) else "unknown"
            all_fn.append(fn)
            by_class_fn[fn["gt_class_name"]].append(fn)

            # 小目标
            if fn["area"] < 0.0025:  # 5% x 5% = 0.25% = 0.0025
                small_obj_fn += 1

            # 关联最近预测
            for pred in preds:
                iou = compute_iou(pred["bbox_norm"], fn["bbox"])
                if iou > 0.1:
                    confusion_pairs[(fn["gt_class_name"], pred["class_name"])] += 1

    return {
        "total_fp": len(all_fp),
        "total_fn": len(all_fn),
        "images_processed": len(image_files),
        "by_class_fp": {k: len(v) for k, v in sorted(by_class_fp.items(), key=lambda x: len(x[1]), reverse=True)},
        "by_class_fn": {k: len(v) for k, v in sorted(by_class_fn.items(), key=lambda x: len(x[1]), reverse=True)},
        "small_object_fn_count": small_obj_fn,
        "confusion_pairs": {
            f"{gt} -> {pred}": cnt
            for (gt, pred), cnt in sorted(
                confusion_pairs.items(), key=lambda x: x[1], reverse=True
            )[:20]
        },
        # 样本示例（每类最多保存 5 个）
        "fp_samples": {
            k: [
                {"image": vv["image"], "confidence": vv.get("confidence", 0), "area_norm": vv.get("area_norm", 0)}
                for vv in v[:5]
            ]
            for k, v in by_class_fp.items() if v
        },
        "fn_samples": {
            k: [
                {"image": vv["image"], "area": vv.get("area", 0)}
                for vv in v[:5]
            ]
            for k, v in by_class_fn.items() if v
        },
    }


# ================================================================
#  模式分析
# ================================================================


def analyze_error_patterns(error_result: dict[str, Any], class_names: list[str]) -> dict[str, Any]:
    """从错误收集结果中提取高级模式。"""
    patterns = {
        "high_fn_classes": [],
        "high_fp_classes": [],
        "small_object_ratio": 0.0,
        "most_confused_class": "",
    }

    total_fn = max(error_result["total_fn"], 1)
    if error_result["total_fn"] > 0:
        patterns["small_object_ratio"] = round(error_result["small_object_fn_count"] / total_fn, 4)

    # 高 FN 类别（漏检最多的前 5 类）
    fn_sorted = sorted(error_result["by_class_fn"].items(), key=lambda x: x[1], reverse=True)
    patterns["high_fn_classes"] = [{"class": k, "fn_count": v} for k, v in fn_sorted[:5]]

    # 高 FP 类别（误报最多的前 5 类）
    fp_sorted = sorted(error_result["by_class_fp"].items(), key=lambda x: x[1], reverse=True)
    patterns["high_fp_classes"] = [{"class": k, "fp_count": v} for k, v in fp_sorted[:5]]

    # 最易混淆的类别对
    pairs = error_result.get("confusion_pairs", {})
    if pairs:
        top_pair = max(pairs.items(), key=lambda x: x[1])
        key_parts = top_pair[0].split(" -> ", 1)
        patterns["most_confused_pair"] = {
            "gt": key_parts[0] if len(key_parts) > 1 else top_pair[0],
            "pred": key_parts[1] if len(key_parts) > 1 else "",
            "count": top_pair[1],
        }

    return patterns


# ================================================================
#  Main
# ================================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze model false positives and false negatives.")
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--split", choices=["val", "test"], default="test")
    parser.add_argument("--conf", type=float, default=0.25)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--max-images", type=int, default=0, help="Limit images for speed (0=all)")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.weights = args.weights.resolve()
    args.data = args.data.resolve()
    args.output_dir = args.output_dir.resolve()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    if not args.weights.exists():
        raise SystemExit(f"Weights file is missing: {args.weights}")

    from ultralytics import YOLO

    data = load_yaml(args.data)
    class_names: list[str] = data.get("names", [])

    # 解析数据集路径
    raw_path = data.get("path", "")
    dataset_root = Path(raw_path)
    if not dataset_root.is_absolute():
        dataset_root = args.data.parent / dataset_root
    dataset_root = dataset_root.resolve()

    split_map = {"val": "valid", "test": "test"}
    split_dir = dataset_root / split_map[args.split]
    image_dir = split_dir / "images"
    label_dir = split_dir / "labels"

    print("=" * 60)
    print("  错误分析 — FP / FN 聚类与模式提取")
    print("=" * 60)
    print(f"  Model: {args.weights}")
    print(f"  Split: {args.split} ({image_dir})")
    print(f"  Classes: {len(class_names)}")

    model = YOLO(str(args.weights))

    # 收集错误
    error_result = collect_errors(
        model, image_dir, label_dir, class_names,
        conf_threshold=args.conf, max_images=args.max_images
    )

    # 模式分析
    patterns = analyze_error_patterns(error_result, class_names)

    # 合并输出
    output = {
        "split": args.split,
        "conf_threshold": args.conf,
        "summary": {
            "total_fp": error_result["total_fp"],
            "total_fn": error_result["total_fn"],
            "images_processed": error_result["images_processed"],
            "fp_per_image": round(error_result["total_fp"] / max(error_result["images_processed"], 1), 2),
            "fn_per_image": round(error_result["total_fn"] / max(error_result["images_processed"], 1), 2),
        },
        "by_class_fp": error_result["by_class_fp"],
        "by_class_fn": error_result["by_class_fn"],
        "patterns": patterns,
        "confusion_pairs": error_result["confusion_pairs"],
        "fp_samples": error_result.get("fp_samples", {}),
        "fn_samples": error_result.get("fn_samples", {}),
    }

    output_path = args.output_dir / "error_analysis.json"
    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    print()
    print(f"  Total FP: {error_result['total_fp']}  |  Total FN: {error_result['total_fn']}")
    print(f"  FP/image: {output['summary']['fp_per_image']:.2f}")
    print(f"  FN/image: {output['summary']['fn_per_image']:.2f}")
    print(f"  Small object FN ratio: {patterns['small_object_ratio']:.2%}")
    print()
    print("  Top FN classes:")
    for c in patterns["high_fn_classes"][:3]:
        print(f"    {c['class']}: {c['fn_count']}")
    print("  Top FP classes:")
    for c in patterns["high_fp_classes"][:3]:
        print(f"    {c['class']}: {c['fp_count']}")
    if patterns.get("most_confused_pair"):
        mp = patterns["most_confused_pair"]
        print(f"  Most confused: {mp['gt']} → {mp['pred']} ({mp['count']})")
    print(f"\n  Report saved to: {output_path}")


if __name__ == "__main__":
    main()
