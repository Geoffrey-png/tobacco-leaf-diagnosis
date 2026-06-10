"""
模型诊断模块 — 全面评估当前模型性能，量化瓶颈。
=================================================
功能：
  1) 在 val / test 集上运行完整评估，提取 mAP、precision、recall、F1 等指标
  2) 逐类别分析，识别表现最差的类别（weak classes）
  3) 分析 confusion matrix，识别类别混淆对
  4) 生成诊断 JSON 报告供下游模块使用
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# 复用 train_yolo 的常量与校验
sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_yolo import (
    DEFAULT_DATA,
    DEFAULT_NAME,
    DEFAULT_PROJECT,
    train_device_arg,
    validate_dataset,
    load_yaml,
)

ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_WEIGHTS = ROOT / "runs" / DEFAULT_NAME / "weights" / "best.pt"
DIAG_OUTPUT_DIR = ROOT / "runs" / f"{DEFAULT_NAME}_diagnosis"


def ensure_matplotlib_agg() -> None:
    """强制 matplotlib 使用非交互后端，避免 tk 等依赖缺失导致崩溃。"""
    import matplotlib

    matplotlib.use("Agg")


# ================================================================
#  Part 1: 核心评估（val + test）
# ================================================================


def run_evaluation(
    weights: Path,
    data: Path,
    split: str,
    imgsz: int,
    batch: int,
    device: str | None,
    project: Path,
    name: str,
) -> dict[str, Any]:
    """在指定 split 上运行 Ultralytics model.val() 并返回原始结果。"""
    from ultralytics import YOLO

    model = YOLO(str(weights))
    raw = model.val(
        data=str(data),
        imgsz=imgsz,
        batch=batch,
        device=device,
        split=split,
        project=str(project),
        name=name,
        verbose=False,
    )
    # 将 DetMetrics 转为 dict
    result: dict[str, Any] = {}
    # 整体指标
    result["mAP50"] = round(float(raw.box.map50), 5)
    result["mAP50_95"] = round(float(raw.box.map), 5)
    result["precision"] = round(float(raw.box.mp), 5) if raw.box.mp else 0.0
    result["recall"] = round(float(raw.box.mr), 5) if raw.box.mr else 0.0

    # 逐类别 AP50
    result["per_class_ap50"] = {}
    ap50_values = raw.box.ap50  # type: ignore  # 可能是 list 或 Tensor
    if ap50_values is not None:
        ap50_list = ap50_values.tolist() if hasattr(ap50_values, "tolist") else list(ap50_values)
        result["per_class_ap50"] = {str(i): round(float(v), 5) for i, v in enumerate(ap50_list)}

    # 逐类别 F1（从 confusion matrix 推算）
    if hasattr(raw, "confusion_matrix") and raw.confusion_matrix is not None:
        cm = raw.confusion_matrix.matrix
        result["confusion_matrix"] = cm.tolist() if hasattr(cm, "tolist") else None
    else:
        result["confusion_matrix"] = None

    result["speed"] = {
        "preprocess_ms": round(float(raw.speed.get("preprocess", 0)), 2),
        "inference_ms": round(float(raw.speed.get("inference", 0)), 2),
        "postprocess_ms": round(float(raw.speed.get("postprocess", 0)), 2),
    }

    return result


# ================================================================
#  Part 2: 逐类别深度诊断
# ================================================================


def analyze_per_class(
    class_names: list[str],
    val_result: dict[str, Any],
    test_result: dict[str, Any],
) -> pd.DataFrame:
    """将 val 和 test 的逐类 AP50 汇总为 DataFrame，标记薄弱类别。"""
    records = []
    for i, name in enumerate(class_names):
        ap_val = val_result.get("per_class_ap50", {}).get(str(i), 0.0)
        ap_test = test_result.get("per_class_ap50", {}).get(str(i), 0.0)
        records.append(
            {
                "class_id": i,
                "class_name": name,
                "AP50_val": ap_val,
                "AP50_test": ap_test,
            }
        )

    df = pd.DataFrame(records)
    df["avg_AP50"] = (df["AP50_val"] + df["AP50_test"]) / 2

    # 计算百分位阈值
    q25 = df["avg_AP50"].quantile(0.25)
    q50 = df["avg_AP50"].quantile(0.50)
    df["tier"] = df["avg_AP50"].apply(
        lambda x: "weak" if x <= q25 else ("moderate" if x <= q50 else "strong")
    )

    return df.sort_values("avg_AP50")


# ================================================================
#  Part 3: 混淆分析
# ================================================================


def analyze_confusion(
    class_names: list[str], confusion_matrix: Any
) -> dict[str, Any]:
    """从混淆矩阵中提取最易混淆的类别对。"""
    if confusion_matrix is None:
        return {"top_confusion_pairs": [], "per_class_fp": {}, "per_class_fn": {}}

    cm = np.array(confusion_matrix)
    n = len(class_names)
    if cm.shape[0] > n:
        cm = cm[:n, :n]  # Ultralytics 的 CM 可能多一列（background）

    pairs = []
    for i in range(n):
        for j in range(n):
            if i != j and cm[i, j] > 0:
                pairs.append(
                    {
                        "true": class_names[i],
                        "pred": class_names[j],
                        "count": int(cm[i, j]),
                    }
                )

    pairs.sort(key=lambda x: x["count"], reverse=True)

    # 每类的 FP / FN
    per_class_fp = {}
    per_class_fn = {}
    for i in range(n):
        fp = int(cm[:-1, i].sum()) - int(cm[i, i]) if cm.shape[0] > n else int(cm[:, i].sum()) - int(cm[i, i])
        fn = int(cm[i, :].sum()) - int(cm[i, i])
        if fp > 0:
            per_class_fp[class_names[i]] = fp
        if fn > 0:
            per_class_fn[class_names[i]] = fn

    return {
        "top_confusion_pairs": pairs[:20],
        "per_class_fp": dict(sorted(per_class_fp.items(), key=lambda x: x[1], reverse=True)),
        "per_class_fn": dict(sorted(per_class_fn.items(), key=lambda x: x[1], reverse=True)),
    }


# ================================================================
#  Part 4: 瓶颈总结
# ================================================================


def summarize_bottlenecks(
    per_class_df: pd.DataFrame,
    confusion_analysis: dict[str, Any],
    val_result: dict[str, Any],
    test_result: dict[str, Any],
) -> dict[str, Any]:
    """汇总所有诊断结果为结构化的瓶颈报告。"""
    weak_classes = per_class_df[per_class_df["tier"] == "weak"]

    bottlenecks = {
        "overall_metrics": {
            "val_mAP50": val_result["mAP50"],
            "val_mAP50_95": val_result["mAP50_95"],
            "test_mAP50": test_result["mAP50"],
            "test_mAP50_95": test_result["mAP50_95"],
            "val_precision": val_result["precision"],
            "val_recall": val_result["recall"],
            "test_precision": test_result["precision"],
            "test_recall": test_result["recall"],
        },
        "weak_classes": weak_classes[["class_id", "class_name", "AP50_val", "AP50_test", "avg_AP50"]].to_dict(
            orient="records"
        ),
        "top_confusion_pairs": confusion_analysis.get("top_confusion_pairs", [])[:10],
        "speed_ms": val_result.get("speed", {}),
        "summary": {
            "total_classes": len(per_class_df),
            "weak_count": int((per_class_df["tier"] == "weak").sum()),
            "moderate_count": int((per_class_df["tier"] == "moderate").sum()),
            "strong_count": int((per_class_df["tier"] == "strong").sum()),
            "gap_strongest_vs_weakest": round(
                per_class_df["avg_AP50"].max() - per_class_df["avg_AP50"].min(), 4
            ),
        },
    }

    return bottlenecks


# ================================================================
#  Part 5: 可视化报告
# ================================================================


def generate_diagnosis_charts(
    per_class_df: pd.DataFrame,
    confusion_analysis: dict[str, Any],
    bottlenecks: dict[str, Any],
    output_dir: Path,
) -> list[Path]:
    """生成诊断图表并保存到 output_dir。"""
    import matplotlib.pyplot as plt
    import seaborn as sns

    ensure_matplotlib_agg()
    output_dir.mkdir(parents=True, exist_ok=True)
    saved = []

    # 设置中文字体
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # 图表 1: 逐类 AP50 柱状图（val vs test）
    fig, ax = plt.subplots(figsize=(14, 6))
    df_plot = per_class_df.set_index("class_name")
    x = range(len(df_plot))
    w = 0.35
    ax.bar([i - w / 2 for i in x], df_plot["AP50_val"], w, label="Val AP50", color="#4CAF50")
    ax.bar([i + w / 2 for i in x], df_plot["AP50_test"], w, label="Test AP50", color="#2196F3")
    ax.set_xticks(x)
    ax.set_xticklabels(df_plot.index, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("AP50")
    ax.set_title("Per-Class AP50: Validation vs Test")
    ax.legend()
    ax.set_ylim(0, 1)
    # 标记 weak 区间
    weak_mask = per_class_df["tier"] == "weak"
    for xi, weak in zip(x, weak_mask):
        if weak:
            ax.axvspan(xi - 0.5, xi + 0.5, alpha=0.08, color="red")
    fig.tight_layout()
    path1 = output_dir / "per_class_ap50.png"
    fig.savefig(path1, dpi=150)
    plt.close(fig)
    saved.append(path1)

    # 图表 2: 训练曲线（从 results.csv 读取）
    results_csv = ROOT / "runs" / DEFAULT_NAME / "results.csv"
    if results_csv.exists():
        df_hist = pd.read_csv(results_csv)
        df_hist.columns = [c.strip() for c in df_hist.columns]
        fig, axes = plt.subplots(1, 3, figsize=(16, 5))
        axes[0].plot(df_hist["epoch"], df_hist["metrics/mAP50(B)"], "b-", label="mAP50")
        axes[0].plot(df_hist["epoch"], df_hist["metrics/mAP50-95(B)"], "orange", label="mAP50-95")
        axes[0].set_xlabel("Epoch")
        axes[0].set_ylabel("mAP")
        axes[0].set_title("mAP Over Epochs")
        axes[0].legend()
        axes[0].grid(alpha=0.3)

        axes[1].plot(df_hist["epoch"], df_hist["train/box_loss"], "r-", label="Box Loss")
        axes[1].plot(df_hist["epoch"], df_hist["val/box_loss"], "r--", label="Val Box Loss")
        axes[1].set_xlabel("Epoch")
        axes[1].set_ylabel("Loss")
        axes[1].set_title("Box Loss")
        axes[1].legend()
        axes[1].grid(alpha=0.3)

        axes[2].plot(df_hist["epoch"], df_hist["train/cls_loss"], "g-", label="Cls Loss")
        axes[2].plot(df_hist["epoch"], df_hist["val/cls_loss"], "g--", label="Val Cls Loss")
        axes[2].set_xlabel("Epoch")
        axes[2].set_ylabel("Loss")
        axes[2].set_title("Classification Loss")
        axes[2].legend()
        axes[2].grid(alpha=0.3)

        fig.tight_layout()
        path2 = output_dir / "training_curves.png"
        fig.savefig(path2, dpi=150)
        plt.close(fig)
        saved.append(path2)

    # 图表 3: 混淆对热力图
    pairs = confusion_analysis.get("top_confusion_pairs", [])
    if pairs:
        top = pairs[:10]
        fig, ax = plt.subplots(figsize=(10, 5))
        labels = [f"{p['true']} → {p['pred']}" for p in top]
        counts = [p["count"] for p in top]
        colors = sns.color_palette("Reds", len(counts))
        bars = ax.barh(range(len(labels)), counts, color=colors, edgecolor="white")
        ax.set_yticks(range(len(labels)))
        ax.set_yticklabels(labels, fontsize=8)
        ax.set_xlabel("Confusion Count")
        ax.set_title("Top 10 Confusion Pairs (True → Pred)")
        ax.invert_yaxis()
        for bar, count in zip(bars, counts):
            ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height() / 2, str(count), va="center", fontsize=8)
        fig.tight_layout()
        path3 = output_dir / "confusion_pairs.png"
        fig.savefig(path3, dpi=150)
        plt.close(fig)
        saved.append(path3)

    # 图表 4: 类别分层饼图
    fig, ax = plt.subplots(figsize=(6, 6))
    summary = bottlenecks["summary"]
    sizes = [summary["strong_count"], summary["moderate_count"], summary["weak_count"]]
    labels = [f"Strong ({sizes[0]})", f"Moderate ({sizes[1]})", f"Weak ({sizes[2]})"]
    colors_pie = ["#4CAF50", "#FFC107", "#F44336"]
    ax.pie(sizes, labels=labels, colors=colors_pie, autopct="%1.1f%%", startangle=90)
    ax.set_title("Class Performance Distribution")
    path4 = output_dir / "class_tier_pie.png"
    fig.savefig(path4, dpi=150)
    plt.close(fig)
    saved.append(path4)

    return saved


# ================================================================
#  Main
# ================================================================


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Diagnose YOLO model performance bottlenecks.")
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--output-dir", type=Path, default=DIAG_OUTPUT_DIR)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.weights = args.weights.resolve()
    args.data = args.data.resolve()
    args.output_dir = args.output_dir.resolve()

    if not args.weights.exists():
        raise SystemExit(f"Weights file is missing: {args.weights}")

    dataset_info = validate_dataset(args.data)
    class_names: list[str] = dataset_info["names"]
    device = train_device_arg(args.device)

    print("=" * 60)
    print("  模型诊断 — 全面评估开始")
    print("=" * 60)
    print(f"  Model: {args.weights}")
    print(f"  Data: {args.data} ({len(class_names)} classes)")
    print(f"  Device: {args.device}")
    print()

    # ---- Step 1: Val 集评估 ----
    print("[1/5] Running validation set evaluation ...")
    val_result = run_evaluation(
        args.weights, args.data, "val", args.imgsz, args.batch, device,
        DEFAULT_PROJECT, f"{DEFAULT_NAME}_diagnosis_val"
    )
    print(f"  Val mAP50: {val_result['mAP50']:.4f}  mAP50-95: {val_result['mAP50_95']:.4f}")
    print(f"  Val Precision: {val_result['precision']:.4f}  Recall: {val_result['recall']:.4f}")

    # ---- Step 2: Test 集评估 ----
    print("[2/5] Running test set evaluation ...")
    test_result = run_evaluation(
        args.weights, args.data, "test", args.imgsz, args.batch, device,
        DEFAULT_PROJECT, f"{DEFAULT_NAME}_diagnosis_test"
    )
    print(f"  Test mAP50: {test_result['mAP50']:.4f}  mAP50-95: {test_result['mAP50_95']:.4f}")
    print(f"  Test Precision: {test_result['precision']:.4f}  Recall: {test_result['recall']:.4f}")

    # ---- Step 3: 逐类分析 ----
    print("[3/5] Analyzing per-class performance ...")
    per_class_df = analyze_per_class(class_names, val_result, test_result)
    weak_list = per_class_df[per_class_df["tier"] == "weak"]
    print(f"  Weak classes ({len(weak_list)}): {', '.join(weak_list['class_name'].tolist())}")

    # ---- Step 4: 混淆分析 ----
    print("[4/5] Analyzing confusion matrix ...")
    cm = val_result.get("confusion_matrix")
    confusion_analysis = analyze_confusion(class_names, cm)
    top_pairs = confusion_analysis.get("top_confusion_pairs", [])[:5]
    for p in top_pairs:
        print(f"  {p['true']} → {p['pred']} (count={p['count']})")

    # ---- Step 5: 生成报告 ----
    print("[5/5] Generating diagnosis report & charts ...")
    bottlenecks = summarize_bottlenecks(per_class_df, confusion_analysis, val_result, test_result)

    # 保存 JSON 报告
    args.output_dir.mkdir(parents=True, exist_ok=True)
    report_path = args.output_dir / "diagnosis_report.json"
    report_path.write_text(json.dumps(bottlenecks, indent=2, ensure_ascii=False), encoding="utf-8")

    # 保存逐类 CSV
    csv_path = args.output_dir / "per_class_metrics.csv"
    per_class_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # 生成图表
    chart_paths = generate_diagnosis_charts(per_class_df, confusion_analysis, bottlenecks, args.output_dir)

    # 打印最终总结
    s = bottlenecks["summary"]
    print()
    print("=" * 60)
    print("  诊断完成")
    print("=" * 60)
    print(f"  Weak: {s['weak_count']} | Moderate: {s['moderate_count']} | Strong: {s['strong_count']}")
    print(f"  Gap (strongest - weakest): {s['gap_strongest_vs_weakest']:.4f}")
    print(f"  JSON report:  {report_path}")
    print(f"  CSV metrics:  {csv_path}")
    for p in chart_paths:
        print(f"  Chart:        {p}")


if __name__ == "__main__":
    main()
