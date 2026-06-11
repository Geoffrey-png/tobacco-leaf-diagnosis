"""
测试集逐类别评估脚本
- 加载 best.pt，在 test split 上运行 val
- 输出每类 Precision / Recall / F1 / mAP50 / mAP50-95
- 生成可视化图表
"""
import os, sys, json, warnings
from pathlib import Path
import numpy as np

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
os.environ["YOLO_CONFIG_DIR"] = str(ROOT / "training" / ".ultralytics")

WEIGHTS = ROOT / "runs" / "tobacco_clean_v1" / "weights" / "best.pt"
DATA_YAML = ROOT / "training" / "dataset.clean.yaml"
OUT_DIR = ROOT / "runs" / "tobacco_clean_v1_test_eval"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # ── 1. 加载模型并运行 test-set 评估 ──────────────────────────
    from ultralytics import YOLO

    print(f"Loading model: {WEIGHTS}")
    model = YOLO(str(WEIGHTS))

    print("Running validation on TEST split ...")
    results = model.val(
        data=str(DATA_YAML),
        split="test",
        imgsz=640,
        batch=8,
        device="0",
        project=str(OUT_DIR),
        name="eval",
        exist_ok=True,
        save_json=True,
        plots=True,
        verbose=True,
    )

    # ── 2. 提取逐类别指标 ────────────────────────────────────────
    box = results.box
    class_names = results.names
    num_classes = len(class_names)

    # 整体指标
    overall = {
        "mAP50":    float(box.map50),
        "mAP50_95": float(box.map),
        "Precision": float(box.mp),
        "Recall":    float(box.mr),
    }
    overall["F1"] = 2 * overall["Precision"] * overall["Recall"] / (
        overall["Precision"] + overall["Recall"] + 1e-9
    )

    # 逐类别
    ap50_arr = box.ap50
    ap_arr = box.ap

    per_class = {}
    for cid in range(num_classes):
        name = class_names[cid]
        p = float(box.p[cid]) if hasattr(box, "p") and box.p is not None else None
        r = float(box.r[cid]) if hasattr(box, "r") and box.r is not None else None
        if p is None or r is None:
            try:
                pr = results.curves[cid]
                f1_arr = 2 * pr.px * pr.py / (pr.px + pr.py + 1e-9)
                idx = np.argmax(f1_arr)
                r = float(pr.px[idx])
                p = float(pr.py[idx])
            except Exception:
                p, r = 0.0, 0.0
        f1 = 2 * p * r / (p + r + 1e-9)
        per_class[name] = {
            "Precision": round(p, 4),
            "Recall":    round(r, 4),
            "F1":        round(f1, 4),
            "mAP50":     round(float(ap50_arr[cid]), 4),
            "mAP50_95":  round(float(ap_arr[cid]), 4),
        }

    # ── 3. 打印表格 ──────────────────────────────────────────────
    sep = "─" * 80
    print(f"\n{'='*80}")
    print("  测试集评估结果  |  Test Set Evaluation")
    print(f"{'='*80}")
    print(f"  Overall  mAP50={overall['mAP50']:.4f}  mAP50-95={overall['mAP50_95']:.4f}  "
          f"P={overall['Precision']:.4f}  R={overall['Recall']:.4f}  F1={overall['F1']:.4f}")
    print(f"{'='*80}\n")

    header = f"{'Class':<40} {'Prec':>6} {'Recall':>7} {'F1':>6} {'mAP50':>7} {'mAP50-95':>9}"
    print(header)
    print(sep)
    for name, m in per_class.items():
        print(f"{name:<40} {m['Precision']:>6.4f} {m['Recall']:>7.4f} "
              f"{m['F1']:>6.4f} {m['mAP50']:>7.4f} {m['mAP50_95']:>9.4f}")
    print(sep)

    # ── 4. 保存 JSON ─────────────────────────────────────────────
    report = {"overall": {k: round(v, 4) for k, v in overall.items()}, "per_class": per_class}
    json_path = OUT_DIR / "per_class_metrics.json"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nJSON saved -> {json_path}")

    # ── 5. 可视化 ────────────────────────────────────────────────
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    classes = list(per_class.keys())
    metrics_keys = ["Precision", "Recall", "F1", "mAP50", "mAP50_95"]
    colors = ["#2196F3", "#4CAF50", "#FF9800", "#9C27B0", "#F44336"]

    # 5a. 分组柱状图
    fig, ax = plt.subplots(figsize=(18, 8))
    x = np.arange(len(classes))
    width = 0.15
    for i, mk in enumerate(metrics_keys):
        vals = [per_class[c][mk] for c in classes]
        ax.bar(x + i * width, vals, width, label=mk, color=colors[i])
    ax.set_xticks(x + width * 2)
    ax.set_xticklabels(classes, rotation=45, ha="right", fontsize=9)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("Per-Class Metrics on Test Set")
    ax.legend(loc="lower right")
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(OUT_DIR / "per_class_metrics.png", dpi=150)
    plt.close(fig)
    print(f"Chart saved -> {OUT_DIR / 'per_class_metrics.png'}")

    # 5b. mAP50 排序
    fig2, ax2 = plt.subplots(figsize=(10, 8))
    sorted_cls = sorted(per_class.items(), key=lambda x: x[1]["mAP50"], reverse=True)
    names_sorted = [c[0] for c in sorted_cls]
    vals_sorted  = [c[1]["mAP50"] for c in sorted_cls]
    bar_colors = ["#4CAF50" if v >= 0.7 else "#FF9800" if v >= 0.4 else "#F44336" for v in vals_sorted]
    ax2.barh(names_sorted[::-1], vals_sorted[::-1], color=bar_colors[::-1])
    ax2.set_xlim(0, 1.05)
    ax2.set_xlabel("mAP50")
    ax2.set_title("Classes Ranked by mAP50")
    for i, v in enumerate(vals_sorted[::-1]):
        ax2.text(v + 0.01, i, f"{v:.3f}", va="center", fontsize=9)
    plt.tight_layout()
    fig2.savefig(OUT_DIR / "class_ranking_map50.png", dpi=150)
    plt.close(fig2)
    print(f"Chart saved -> {OUT_DIR / 'class_ranking_map50.png'}")

    # 5c. F1 排序
    fig3, ax3 = plt.subplots(figsize=(10, 8))
    sorted_f1 = sorted(per_class.items(), key=lambda x: x[1]["F1"], reverse=True)
    names_f1 = [c[0] for c in sorted_f1]
    vals_f1  = [c[1]["F1"] for c in sorted_f1]
    bar_colors_f1 = ["#4CAF50" if v >= 0.7 else "#FF9800" if v >= 0.4 else "#F44336" for v in vals_f1]
    ax3.barh(names_f1[::-1], vals_f1[::-1], color=bar_colors_f1[::-1])
    ax3.set_xlim(0, 1.05)
    ax3.set_xlabel("F1 Score")
    ax3.set_title("Classes Ranked by F1 Score")
    for i, v in enumerate(vals_f1[::-1]):
        ax3.text(v + 0.01, i, f"{v:.3f}", va="center", fontsize=9)
    plt.tight_layout()
    fig3.savefig(OUT_DIR / "class_ranking_f1.png", dpi=150)
    plt.close(fig3)
    print(f"Chart saved -> {OUT_DIR / 'class_ranking_f1.png'}")

    print(f"\n{'='*80}")
    print("  Evaluation complete. All outputs in:", OUT_DIR)
    print(f"{'='*80}")


if __name__ == "__main__":
    main()
