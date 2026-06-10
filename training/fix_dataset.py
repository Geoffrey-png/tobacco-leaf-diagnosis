"""
修复数据集划分 — 为薄弱类别补充训练样本。
===========================================
1) 将 Class 14 (Tobacco leaf curl disease) 从 valid/test 借调样本到 train
2) 修复数据增强模块：用 PIL 替代 OpenCV 读取图片
"""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN_DATASET = ROOT / "datasets" / "tobacco_plant_clean_v1"
SPLITS = ["train", "valid", "test"]


def count_class_images(split: str, class_ids: set[int]) -> dict[int, list[str]]:
    """返回包含指定类别的图片列表，按类别分组。"""
    label_dir = CLEAN_DATASET / split / "labels"
    result: dict[int, set[str]] = {c: set() for c in class_ids}
    for lbl in label_dir.glob("*.txt"):
        for line in lbl.read_text(encoding="utf-8").strip().splitlines():
            parts = line.split()
            if len(parts) >= 5:
                cid = int(parts[0])
                if cid in class_ids:
                    result[cid].add(lbl.stem)
    return {k: sorted(v) for k, v in result.items()}


def move_sample(sample_name: str, from_split: str, to_split: str) -> None:
    """将图片+标签从 from_split 移动到 to_split。"""
    from_img = CLEAN_DATASET / from_split / "images" / f"{sample_name}.jpg"
    from_lbl = CLEAN_DATASET / from_split / "labels" / f"{sample_name}.txt"
    to_img = CLEAN_DATASET / to_split / "images" / f"{sample_name}.jpg"
    to_lbl = CLEAN_DATASET / to_split / "labels" / f"{sample_name}.txt"

    if not from_img.exists():
        # Try other extensions
        for ext in [".jpeg", ".png", ".webp", ".bmp"]:
            alt = CLEAN_DATASET / from_split / "images" / f"{sample_name}{ext}"
            if alt.exists():
                from_img = alt
                to_img = CLEAN_DATASET / to_split / "images" / f"{sample_name}{ext}"
                break
        else:
            print(f"  WARN: Image not found for {sample_name}")
            return

    shutil.move(str(from_img), str(to_img))
    shutil.move(str(from_lbl), str(to_lbl))
    print(f"  {sample_name}: {from_split} → {to_split}")


def main() -> None:
    # 薄弱类别 ID
    WEAK_CLASSES = {8: "Powdery Mildew", 11: "Tobacco leaf curl disease -TLCD-",
                    12: "Tobacco mosaic virus -TMV-", 14: "brown sport"}

    print("=" * 60)
    print("  修复数据集划分 — 薄弱类别补样本")
    print("=" * 60)

    # 1. 检查 Class 11 (leaf curl) 当前状态
    print("\n[1] Class 11 (Tobacco leaf curl disease):")
    for split in SPLITS:
        cnt = count_class_images(split, {11})
        img_count = len(cnt.get(11, []))
        print(f"  {split}: {img_count} images")

    # 2. 从 test 借 8 张到 train
    print("\n[2] 从 test 借 8 张 class 11 到 train ...")
    test_imgs = count_class_images("test", {11}).get(11, [])
    to_move = test_imgs[:8]
    for name in to_move:
        move_sample(name, "test", "train")

    # 3. 再从 valid 借 1 张
    print("\n[3] 从 valid 借 1 张 class 11 到 train ...")
    valid_imgs = count_class_images("valid", {11}).get(11, [])
    if valid_imgs:
        move_sample(valid_imgs[0], "valid", "train")

    # 4. 检查修复结果
    print("\n[4] 修复后 class 11 分布:")
    for split in SPLITS:
        cnt = count_class_images(split, {11})
        img_count = len(cnt.get(11, []))
        print(f"  {split}: {img_count} images")

    # 5. 检查所有类别分布
    print("\n[5] 全量类别分布:")
    all_classes = set(range(15))
    for split in SPLITS:
        cnt = count_class_images(split, all_classes)
        total = sum(len(v) for v in cnt.values())
        classes_with_data = sum(1 for v in cnt.values() if len(v) > 0)
        print(f"  {split}: {total} class-occurrences across {classes_with_data}/15 classes")

    print("\n  修复完成。")


if __name__ == "__main__":
    main()
