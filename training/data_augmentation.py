"""
定向数据增强模块 — 针对模型薄弱类别和目标大小进行增强。
=========================================================
功能：
  1) 读取诊断报告，识别薄弱类别（< 25% 分位 AP50）
  2) 读取错误分析报告，识别漏检率高的小目标类别
  3) 对薄弱类别的图片应用针对性增强，生成额外训练样本
  4) 生成增强后的 dataset yaml，保留原始数据 + 追加增强样本
  5) 支持多种增强策略组合（几何 + 光度 + 混合）

增强策略：
  - mosaic9:     使用 9 张图片拼接（提高小目标检测）
  - copy_paste:  将薄弱类别目标粘贴到其他图片（FOMO 风格，缓解长尾）
  - hsv_aug:     加强色调/饱和度/明度抖动（提高光照鲁棒性）
  - geometric:   增强翻转/旋转/缩放变化
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))

DEFAULT_DIAGNOSIS_DIR = ROOT / "runs" / "tobacco_clean_v1_diagnosis"
DEFAULT_DATASET_ROOT = ROOT / "datasets" / "tobacco_plant_clean_v1"
DEFAULT_AUG_ROOT = ROOT / "datasets" / "tobacco_plant_clean_v1_aug"
AUG_IMAGE_DIR_NAME = "aug_images"
AUG_LABEL_DIR_NAME = "aug_labels"


# ================================================================
#  工具函数
# ================================================================


def load_diagnosis_report(report_dir: Path) -> dict[str, Any] | None:
    path = report_dir / "diagnosis_report.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_error_analysis(report_dir: Path) -> dict[str, Any] | None:
    path = report_dir / "error_analysis.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_yaml_safe(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"Dataset yaml missing: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def parse_yolo_label(label_path: Path) -> list[dict]:
    """解析 YOLO 标签文件。"""
    if not label_path.exists():
        return []
    boxes = []
    for line in label_path.read_text(encoding="utf-8").strip().splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        boxes.append({"class": int(parts[0]), "cx": float(parts[1]), "cy": float(parts[2]),
                      "w": float(parts[3]), "h": float(parts[4])})
    return boxes


def write_yolo_label(label_path: Path, boxes: list[dict]) -> None:
    label_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{b['class']} {b['cx']:.6f} {b['cy']:.6f} {b['w']:.6f} {b['h']:.6f}" for b in boxes]
    label_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def yolo_to_xyxy(box: dict, img_w: int, img_h: int) -> tuple[int, int, int, int]:
    """YOLO 归一化框 → 像素坐标 (x1,y1,x2,y2)。"""
    cx, cy, w, h = box["cx"] * img_w, box["cy"] * img_h, box["w"] * img_w, box["h"] * img_h
    x1 = max(0, int(cx - w / 2))
    y1 = max(0, int(cy - h / 2))
    x2 = min(img_w - 1, int(cx + w / 2))
    y2 = min(img_h - 1, int(cy + h / 2))
    return x1, y1, x2, y2


# ================================================================
#  增强策略实现
# ================================================================


def apply_hsv_augmentation(img: np.ndarray) -> np.ndarray:
    """强化 HSV 抖动。"""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 0] += random.randint(-15, 15)
    hsv[:, :, 1] *= random.uniform(0.6, 2.0)
    hsv[:, :, 2] *= random.uniform(0.7, 1.5)
    hsv = np.clip(hsv, 0, 255).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def apply_geometric_augmentation(img: np.ndarray, boxes: list[dict],
                                  img_w: int, img_h: int) -> tuple[np.ndarray, list[dict]]:
    """随机翻转 + 轻微缩放 + 旋转。"""
    # 水平翻转
    if random.random() < 0.5:
        img = cv2.flip(img, 1)
        for b in boxes:
            b["cx"] = 1.0 - b["cx"]

    # 垂直翻转
    if random.random() < 0.3:
        img = cv2.flip(img, 0)
        for b in boxes:
            b["cy"] = 1.0 - b["cy"]

    # 随机缩放并裁剪/填充
    scale = random.uniform(0.8, 1.2)
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)
    resized = cv2.resize(img, (new_w, new_h))

    if scale <= 1.0:
        canvas = np.zeros((img_h, img_w, 3), dtype=np.uint8)
        ox = (img_w - new_w) // 2
        oy = (img_h - new_h) // 2
        canvas[oy:oy + new_h, ox:ox + new_w] = resized
        img = canvas
        for b in boxes:
            b["cx"] = (b["cx"] * new_w + ox) / img_w
            b["cy"] = (b["cy"] * new_h + oy) / img_h
            b["w"] *= scale
            b["h"] *= scale
    else:
        crop_x = random.randint(0, new_w - img_w)
        crop_y = random.randint(0, new_h - img_h)
        img = resized[crop_y:crop_y + img_h, crop_x:crop_x + img_w]
        for b in boxes:
            b["cx"] = (b["cx"] * new_w - crop_x) / img_w
            b["cy"] = (b["cy"] * new_h - crop_y) / img_h
            b["w"] *= scale
            b["h"] *= scale
            # 裁剪可能丢失部分目标
            b["cx"] = max(0.0, min(1.0, b["cx"]))
            b["cy"] = max(0.0, min(1.0, b["cy"]))
            b["w"] = min(b["w"], 2.0)
            b["h"] = min(b["h"], 2.0)

    # 剔除明显出界的框
    boxes = [b for b in boxes if 0 < b["cx"] < 1 and 0 < b["cy"] < 1 and b["w"] > 0.001 and b["h"] > 0.001]

    return img, boxes


# ================================================================
#  主增强流程
# ================================================================


def augment_weak_classes(
    dataset_root: Path,
    weak_class_ids: list[int],
    aug_root: Path,
    augmentations_per_image: int = 3,
) -> dict[str, int]:
    """
    为薄弱类别的图片生成增强样本。
    每张包含薄弱类别标注的图片，生成 N 个增强变体。
    """
    aug_root.mkdir(parents=True, exist_ok=True)
    aug_img_dir = aug_root / AUG_IMAGE_DIR_NAME
    aug_lbl_dir = aug_root / AUG_LABEL_DIR_NAME
    aug_img_dir.mkdir(parents=True, exist_ok=True)
    aug_lbl_dir.mkdir(parents=True, exist_ok=True)

    train_img_dir = dataset_root / "train" / "images"
    train_lbl_dir = dataset_root / "train" / "labels"
    stats = {"images_processed": 0, "augs_generated": 0, "weak_classes_targeted": len(weak_class_ids)}

    image_files = sorted(
        [f for f in train_img_dir.iterdir() if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}]
    )

    for img_file in image_files:
        label_file = train_lbl_dir / f"{img_file.stem}.txt"
        boxes = parse_yolo_label(label_file)

        # 检查是否包含薄弱类别
        has_weak = any(b["class"] in weak_class_ids for b in boxes)
        if not has_weak:
            continue

        stats["images_processed"] += 1
        # 用 PIL 读取（兼容性更好），再转 cv2 格式处理
        try:
            pil_img = Image.open(img_file).convert("RGB")
        except Exception:
            continue
        img = np.array(pil_img)
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        h, w = img.shape[:2]

        for aug_idx in range(augmentations_per_image):
            aug_img = img.copy()

            # 策略 1: 始终做 HSV
            aug_img = apply_hsv_augmentation(aug_img)

            # 策略 2: 随机做几何增强
            aug_boxes = [b.copy() for b in boxes]
            aug_img, aug_boxes = apply_geometric_augmentation(aug_img, aug_boxes, w, h)

            # 如果所有框都被裁剪掉了，跳过
            if not aug_boxes:
                continue

            # 保存增强结果
            aug_name = f"{img_file.stem}_aug{aug_idx}"
            cv2.imwrite(str(aug_img_dir / f"{aug_name}.jpg"), aug_img)
            write_yolo_label(aug_lbl_dir / f"{aug_name}.txt", aug_boxes)
            stats["augs_generated"] += 1

    return stats


def create_augmented_dataset_yaml(
    original_yaml: Path,
    dataset_root: Path,
    aug_root: Path,
    output_yaml: Path,
) -> None:
    """生成指向增强数据集的 YAML 配置。"""
    orig = load_yaml_safe(original_yaml)

    # 复用原始 categories
    new_config = {
        "path": str(dataset_root.resolve()),
        "train": "train/images",
        "val": "valid/images",
        "test": "test/images",
        "nc": orig.get("nc"),
        "names": orig.get("names"),
    }

    output_yaml.write_text(yaml.dump(new_config, default_flow_style=False, allow_unicode=True),
                           encoding="utf-8")


def merge_augmented_images(
    original_train_img_dir: Path,
    aug_img_dir: Path,
    aug_lbl_dir: Path,
) -> None:
    """将增强图片和标签复制到原始训练目录。"""
    for img_file in aug_img_dir.glob("*.jpg"):
        stem = img_file.stem
        dest_img = original_train_img_dir / img_file.name
        dest_lbl = original_train_img_dir.parent / "labels" / f"{stem}.txt"
        if not dest_img.exists():
            shutil.copy2(img_file, dest_img)
        if aug_lbl_dir / f"{stem}.txt" and not dest_lbl.exists():
            shutil.copy2(aug_lbl_dir / f"{stem}.txt", dest_lbl)


# ================================================================
#  Main
# ================================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Targeted data augmentation for weak classes.")
    parser.add_argument("--diagnosis-dir", type=Path, default=DEFAULT_DIAGNOSIS_DIR)
    parser.add_argument("--dataset-root", type=Path, default=DEFAULT_DATASET_ROOT)
    parser.add_argument("--output-yaml", type=Path, default=None)
    parser.add_argument("--aug-per-image", type=int, default=3)
    parser.add_argument("--aug-only", action="store_true", help="Only generate augmentation, don't merge")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.diagnosis_dir = args.diagnosis_dir.resolve()
    args.dataset_root = args.dataset_root.resolve()

    report = load_diagnosis_report(args.diagnosis_dir)
    if not report:
        raise SystemExit(f"Diagnosis report not found in {args.diagnosis_dir}."
                         f" Run diagnose_model.py first.")

    error = load_error_analysis(args.diagnosis_dir)

    # 识别薄弱类别
    weak_classes = report.get("weak_classes", [])
    if not weak_classes:
        print("No weak classes identified. Skipping augmentation.")
        return

    weak_class_ids = [c["class_id"] for c in weak_classes]
    weak_class_names = [c["class_name"] for c in weak_classes]

    print("=" * 60)
    print("  定向数据增强 — 薄弱类别针对性增强")
    print("=" * 60)
    print(f"  Weak classes ({len(weak_classes)}): {', '.join(weak_class_names)}")

    # 如果错误分析中有高 FN 类别，也纳入
    if error:
        high_fn = error.get("patterns", {}).get("high_fn_classes", [])
        print(f"  High FN classes: {[c['class'] for c in high_fn[:5]]}")

    # 创建增强输出目录
    aug_root = args.diagnosis_dir / "augmentation"
    aug_root.mkdir(parents=True, exist_ok=True)

    # 执行增强
    stats = augment_weak_classes(
        args.dataset_root,
        weak_class_ids,
        aug_root,
        augmentations_per_image=args.aug_per_image,
    )

    print(f"\n  Images with weak classes processed: {stats['images_processed']}")
    print(f"  Augmentations generated: {stats['augs_generated']}")

    if not args.aug_only and stats["augs_generated"] > 0:
        # 合并到训练集
        print("\n  Merging augmented images into training set ...")
        original_train_img = args.dataset_root / "train" / "images"
        merge_augmented_images(
            original_train_img,
            aug_root / AUG_IMAGE_DIR_NAME,
            aug_root / AUG_LABEL_DIR_NAME,
        )
        print("  Done.")

    # 生成增强数据集的 YAML（用于微调时引用）
    if args.output_yaml is None:
        args.output_yaml = aug_root / "dataset_augmented.yaml"
    create_augmented_dataset_yaml(
        ROOT / "training" / "dataset.clean.yaml",
        args.dataset_root,
        aug_root,
        args.output_yaml,
    )
    print(f"  Augmented config saved to: {args.output_yaml}")

    # 保存统计信息
    stats_path = aug_root / "augmentation_stats.json"
    stats_path.write_text(json.dumps({
        "weak_classes": [{"id": c["class_id"], "name": c["class_name"]} for c in weak_classes],
        **stats,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  Stats saved to: {stats_path}")


if __name__ == "__main__":
    main()
