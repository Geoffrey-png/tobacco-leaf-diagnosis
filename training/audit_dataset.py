from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "datasets" / "roboflow_tobacco_plant_v11"
DATASET_YAML = ROOT / "training" / "dataset.yaml"
AUDIT_REPORT = ROOT / "docs" / "DATASET_AUDIT.md"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SPLITS = {
    "train": ("train/images", "train/labels"),
    "valid": ("valid/images", "valid/labels"),
    "test": ("test/images", "test/labels"),
}


@dataclass
class SplitStats:
    images: int = 0
    labels: int = 0
    empty_labels: int = 0
    missing_labels: int = 0
    orphan_labels: int = 0
    bad_images: int = 0
    invalid_rows: int = 0
    out_of_range_classes: int = 0


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise SystemExit(f"Missing dataset yaml: {path}")
    try:
        import yaml
    except ImportError as exc:
        raise SystemExit("PyYAML is not installed. Run .\\scripts\\setup-training.ps1 first.") from exc
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit(f"Invalid YAML structure: {path}")
    return data


def class_names(data: dict[str, Any]) -> list[str]:
    names = data.get("names")
    if isinstance(names, list):
        return [str(name) for name in names]
    if isinstance(names, dict):
        return [str(names[key]) for key in sorted(names, key=lambda item: int(item))]
    raise SystemExit("dataset.yaml must contain names as a list or dictionary.")


def validate_image(path: Path) -> bool:
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit("Pillow is not installed. Run .\\scripts\\setup-training.ps1 first.") from exc

    try:
        with Image.open(path) as image:
            image.verify()
        return True
    except Exception:
        return False


def parse_label(path: Path, class_count: int) -> tuple[Counter[int], int, int]:
    class_counter: Counter[int] = Counter()
    invalid_rows = 0
    out_of_range = 0

    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        if len(parts) != 5:
            invalid_rows += 1
            continue
        try:
            class_id = int(float(parts[0]))
            coords = [float(value) for value in parts[1:]]
        except ValueError:
            invalid_rows += 1
            continue
        if class_id < 0 or class_id >= class_count:
            out_of_range += 1
        else:
            class_counter[class_id] += 1
        if any(value < 0 or value > 1 for value in coords):
            invalid_rows += 1

    return class_counter, invalid_rows, out_of_range


def audit_split(split: str, image_rel: str, label_rel: str, class_count: int) -> tuple[SplitStats, Counter[int]]:
    stats = SplitStats()
    class_counter: Counter[int] = Counter()
    image_dir = DATASET_DIR / image_rel
    label_dir = DATASET_DIR / label_rel

    images = sorted(path for path in image_dir.glob("*") if path.suffix.lower() in IMAGE_EXTS) if image_dir.exists() else []
    labels = sorted(label_dir.glob("*.txt")) if label_dir.exists() else []
    image_stems = {path.stem for path in images}
    label_stems = {path.stem for path in labels}

    stats.images = len(images)
    stats.labels = len(labels)
    stats.missing_labels = len(image_stems - label_stems)
    stats.orphan_labels = len(label_stems - image_stems)

    for image in images:
        if not validate_image(image):
            stats.bad_images += 1

    for label in labels:
        if label.stat().st_size == 0:
            stats.empty_labels += 1
        counts, invalid_rows, out_of_range = parse_label(label, class_count)
        class_counter.update(counts)
        stats.invalid_rows += invalid_rows
        stats.out_of_range_classes += out_of_range

    return stats, class_counter


def status_for(stats_by_split: dict[str, SplitStats]) -> str:
    serious = []
    for split, stats in stats_by_split.items():
        if stats.images == 0:
            serious.append(f"{split} has no images")
        if stats.bad_images:
            serious.append(f"{split} has bad images")
        if stats.out_of_range_classes:
            serious.append(f"{split} has class ids out of range")
        if stats.invalid_rows:
            serious.append(f"{split} has invalid YOLO rows")
    return "PASS" if not serious else "REVIEW_REQUIRED"


def write_report(
    names: list[str],
    stats_by_split: dict[str, SplitStats],
    class_counter: Counter[int],
) -> None:
    total_images = sum(stats.images for stats in stats_by_split.values())
    total_labels = sum(stats.labels for stats in stats_by_split.values())
    status = status_for(stats_by_split)

    lines = [
        "# Roboflow Tobacco Plant 数据集审查报告",
        "",
        f"- 审查时间：{datetime.now().isoformat(timespec='seconds')}",
        "- 来源：https://universe.roboflow.com/test-m3lcq/tobacco-plant",
        "- Workspace：`test-m3lcq`",
        "- Project：`tobacco-plant`",
        "- Version：`11`",
        "- License：CC BY 4.0",
        f"- 本地目录：`{DATASET_DIR.relative_to(ROOT).as_posix()}`",
        f"- 结论：`{status}`",
        "",
        "## 汇总",
        "",
        f"- 图片总数：{total_images}",
        f"- 标签文件总数：{total_labels}",
        f"- 类别数：{len(names)}",
        "",
        "## Split 统计",
        "",
        "| split | images | labels | empty labels | missing labels | orphan labels | bad images | invalid rows | out-of-range classes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for split, stats in stats_by_split.items():
        lines.append(
            f"| {split} | {stats.images} | {stats.labels} | {stats.empty_labels} | "
            f"{stats.missing_labels} | {stats.orphan_labels} | {stats.bad_images} | "
            f"{stats.invalid_rows} | {stats.out_of_range_classes} |"
        )

    lines.extend(["", "## 类别分布", "", "| id | class | boxes |", "| ---: | --- | ---: |"])
    for index, name in enumerate(names):
        lines.append(f"| {index} | {name} | {class_counter[index]} |")

    lines.extend(
        [
            "",
            "## 备注",
            "",
            "- 本脚本只审查并记录问题，不自动修改图片或标签。",
            "- 如果结论为 `REVIEW_REQUIRED`，训练前应人工复核对应 split 和类别。",
        ]
    )

    AUDIT_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_not_downloaded_report() -> None:
    lines = [
        "# Roboflow Tobacco Plant 数据集审查报告",
        "",
        f"- 审查时间：{datetime.now().isoformat(timespec='seconds')}",
        "- 来源：https://universe.roboflow.com/test-m3lcq/tobacco-plant",
        "- Workspace：`test-m3lcq`",
        "- Project：`tobacco-plant`",
        "- Version：`11`",
        "- License：CC BY 4.0",
        f"- 本地目录：`{DATASET_DIR.relative_to(ROOT).as_posix()}`",
        "- 结论：`NOT_DOWNLOADED`",
        "",
        "## 下一步",
        "",
        "复制 `.env.example` 为 `.env`，填入 Roboflow API key 后运行：",
        "",
        "```powershell",
        ".\\scripts\\download-dataset.ps1",
        ".\\scripts\\audit-dataset.ps1",
        "```",
        "",
        "本报告不会自动下载、修改或清理任何数据。",
    ]
    AUDIT_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    if not DATASET_DIR.exists() or not (DATASET_DIR / "data.yaml").exists():
        write_not_downloaded_report()
        print(f"Dataset is not downloaded. Audit placeholder written: {AUDIT_REPORT}")
        return

    data = load_yaml(DATASET_YAML)
    names = class_names(data)
    stats_by_split: dict[str, SplitStats] = {}
    total_counter: Counter[int] = Counter()

    for split, (image_rel, label_rel) in SPLITS.items():
        stats, counter = audit_split(split, image_rel, label_rel, len(names))
        stats_by_split[split] = stats
        total_counter.update(counter)

    write_report(names, stats_by_split, total_counter)
    print(f"Dataset audit written: {AUDIT_REPORT}")


if __name__ == "__main__":
    main()
