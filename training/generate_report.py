"""
性能对比报告生成模块 — 可视化优化前后指标变化。
=================================================
功能：
  1) 读取诊断报告 + 微调对比结果
  2) 生成多维度对比图表（雷达图、分组柱状图、趋势图）
  3) 输出 HTML 格式的综合诊断报告
  4) 生成 Excel 格式的逐类对比明细表
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ULTRALYTICS_CONFIG_DIR = ROOT / "training" / ".ultralytics"
ULTRALYTICS_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("YOLO_CONFIG_DIR", str(ULTRALYTICS_CONFIG_DIR))
DEFAULT_DIAGNOSIS_DIR = ROOT / "runs" / "tobacco_clean_v1_diagnosis"
DEFAULT_FINETUNE_DIR = ROOT / "runs" / "tobacco_clean_v1_finetuned"


def ensure_matplotlib_agg() -> None:
    import matplotlib
    matplotlib.use("Agg")


def load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def generate_comparison_charts(
    diagnosis_report: dict[str, Any],
    val_comparison: dict[str, Any] | None,
    test_comparison: dict[str, Any] | None,
    per_class_csv: Path | None,
    output_dir: Path,
) -> list[Path]:
    """生成全套对比图表。"""
    import matplotlib.pyplot as plt
    import seaborn as sns

    ensure_matplotlib_agg()
    output_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    # ---- Chart 1: 整体指标对比柱状图 ----
    if val_comparison or test_comparison:
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        for ax, (title, comp) in zip(axes, [("Validation", val_comparison), ("Test", test_comparison)]):
            if comp is None:
                ax.text(0.5, 0.5, "No data", ha="center", va="center")
                ax.set_title(title)
                continue
            metrics = ["mAP50", "mAP50_95", "precision", "recall"]
            baseline_vals = [comp["baseline"][m] for m in metrics]
            finetuned_vals = [comp["finetuned"][m] for m in metrics]

            x = np.arange(len(metrics))
            w = 0.35
            ax.bar(x - w / 2, baseline_vals, w, label="Baseline", color="#90A4AE")
            ax.bar(x + w / 2, finetuned_vals, w, label="Finetuned", color="#4CAF50")
            ax.set_xticks(x)
            ax.set_xticklabels(metrics)
            ax.set_ylabel("Score")
            ax.set_ylim(0, max(max(baseline_vals), max(finetuned_vals)) * 1.2)
            ax.set_title(title)
            ax.legend()
            ax.grid(axis="y", alpha=0.3)

        fig.suptitle("Baseline vs Finetuned: Overall Metrics", fontsize=14)
        fig.tight_layout()
        p = output_dir / "overall_comparison.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved.append(p)

    # ---- Chart 2: 逐类 AP50 优化前后对比 ----
    if per_class_csv and per_class_csv.exists():
        df = pd.read_csv(per_class_csv)
        fig, ax = plt.subplots(figsize=(14, 6))
        df_sorted = df.sort_values("avg_AP50")
        ax.barh(df_sorted["class_name"], df_sorted["AP50_val"], color="#90A4AE", label="Baseline AP50 (Val)")
        ax.set_xlabel("AP50")
        ax.set_title("Per-Class AP50 (Val) — Baseline")
        ax.legend()
        ax.set_xlim(0, 1)
        fig.tight_layout()
        p = output_dir / "per_class_baseline.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved.append(p)

    # ---- Chart 3: 雷达图：Baseline vs Finetuned ----
    if val_comparison:
        baseline = val_comparison["baseline"]
        finetuned = val_comparison["finetuned"]
        categories = ["mAP50", "mAP50-95", "Precision", "Recall"]
        b_vals = [baseline["mAP50"], baseline["mAP50_95"], baseline["precision"], baseline["recall"]]
        f_vals = [finetuned["mAP50"], finetuned["mAP50_95"], finetuned["precision"], finetuned["recall"]]

        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        b_vals += b_vals[:1]
        f_vals += f_vals[:1]
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
        ax.fill(angles, b_vals, alpha=0.25, color="#90A4AE", label="Baseline")
        ax.fill(angles, f_vals, alpha=0.25, color="#4CAF50", label="Finetuned")
        ax.plot(angles, b_vals, linewidth=2, color="#90A4AE")
        ax.plot(angles, f_vals, linewidth=2, color="#4CAF50")
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories)
        ax.set_ylim(0, max(max(b_vals), max(f_vals)) * 1.15)
        ax.set_title("Val Metrics Radar: Baseline vs Finetuned")
        ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.0))
        p = output_dir / "radar_comparison.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved.append(p)

    # ---- Chart 4: 指标变化 waterfall ----
    if val_comparison:
        diff = val_comparison["diff"]
        fig, ax = plt.subplots(figsize=(8, 5))
        metrics = ["mAP50", "mAP50_95", "precision", "recall"]
        values = [diff[m] for m in metrics]
        colors = ["#4CAF50" if v >= 0 else "#F44336" for v in values]
        bars = ax.bar(metrics, values, color=colors, edgecolor="white")
        ax.axhline(y=0, color="black", linewidth=0.5)
        ax.set_ylabel("Delta")
        ax.set_title("Metric Change: Finetuned vs Baseline (Val)")
        for bar, val in zip(bars, values):
            y = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, y + (0.002 if y >= 0 else -0.008),
                    f"{val:+.4f}", ha="center", va="bottom" if y >= 0 else "top", fontsize=10)
        fig.tight_layout()
        p = output_dir / "metric_delta.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved.append(p)

    return saved


def generate_html_report(
    diagnosis_report: dict[str, Any] | None,
    error_report: dict[str, Any] | None,
    val_comparison: dict[str, Any] | None,
    test_comparison: dict[str, Any] | None,
    chart_paths: list[Path],
    output_path: Path,
) -> None:
    """生成 HTML 格式的综合诊断与优化报告。"""
    charts_rel = [str(p.relative_to(output_path.parent) if p.is_relative_to(output_path.parent) else p.name) for p in chart_paths]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>Model Performance Diagnosis & Optimization Report</title>
<style>
  body {{ font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif; margin: 40px auto; max-width: 1000px; background: #f5f5f5; }}
  .card {{ background: white; border-radius: 8px; padding: 24px; margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }}
  h1 {{ color: #2E7D32; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }}
  h2 {{ color: #333; }}
  table {{ width: 100%; border-collapse: collapse; margin: 12px 0; }}
  th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #e0e0e0; }}
  th {{ background: #f0f0f0; font-weight: 600; }}
  .metric-good {{ color: #4CAF50; font-weight: bold; }}
  .metric-bad {{ color: #F44336; font-weight: bold; }}
  .tag {{ display: inline-block; padding: 2px 8px; border-radius: 3px; font-size: 12px; }}
  .tag-weak {{ background: #ffebee; color: #c62828; }}
  .tag-moderate {{ background: #fff8e1; color: #f57f17; }}
  .tag-strong {{ background: #e8f5e9; color: #2e7d32; }}
  .chart {{ max-width: 100%; border-radius: 4px; margin: 16px 0; }}
  .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; }}
  .summary-item {{ text-align: center; padding: 16px; background: #fafafa; border-radius: 6px; }}
  .summary-value {{ font-size: 28px; font-weight: bold; color: #2E7D32; }}
  .summary-label {{ font-size: 13px; color: #666; margin-top: 4px; }}
</style>
</head>
<body>

<h1>🌿 烟叶病虫害检测模型 — 诊断与优化报告</h1>

<div class="card">
  <h2>📊 总体指标概览</h2>
  <div class="summary-grid">
"""

    if diagnosis_report:
        meta = diagnosis_report.get("overall_metrics", {})
        items = [
            ("Val mAP50", f"{meta.get('val_mAP50', 0):.4f}"),
            ("Val mAP50-95", f"{meta.get('val_mAP50_95', 0):.4f}"),
            ("Test mAP50", f"{meta.get('test_mAP50', 0):.4f}"),
            ("Test mAP50-95", f"{meta.get('test_mAP50_95', 0):.4f}"),
        ]
        for label, value in items:
            html += f'<div class="summary-item"><div class="summary-value">{value}</div><div class="summary-label">{label}</div></div>\n'

    html += """
  </div>
</div>

<div class="card">
  <h2>🔍 类别分层分析</h2>
  <table>
    <tr><th>类别</th><th>Val AP50</th><th>Test AP50</th><th>平均 AP50</th><th>层级</th></tr>
"""

    if diagnosis_report:
        for c in diagnosis_report.get("weak_classes", []):
            html += f"""<tr>
    <td>{c['class_name']}</td><td>{c.get('AP50_val', 0):.4f}</td><td>{c.get('AP50_test', 0):.4f}</td>
    <td>{c.get('avg_AP50', 0):.4f}</td><td><span class="tag tag-weak">Weak ⚠</span></td>
</tr>"""

    html += "\n  </table>\n</div>\n"

    # Error patterns
    if error_report:
        html += '<div class="card"><h2>🚨 错误模式分析</h2>'
        patterns = error_report.get("patterns", {})
        summary = error_report.get("summary", {})

        html += f"<p><b>Total FP:</b> {summary.get('total_fp', 0)} | <b>Total FN:</b> {summary.get('total_fn', 0)}</p>"
        html += f"<p><b>FP/image:</b> {summary.get('fp_per_image', 0):.2f} | <b>FN/image:</b> {summary.get('fn_per_image', 0):.2f}</p>"

        fn_classes = patterns.get("high_fn_classes", [])
        if fn_classes:
            html += "<h3>高漏检率类别 (Top FN)</h3><ul>"
            for c in fn_classes:
                html += f"<li><b>{c['class']}</b> — {c['fn_count']} missed detections</li>"
            html += "</ul>"

        fp_classes = patterns.get("high_fp_classes", [])
        if fp_classes:
            html += "<h3>高误报率类别 (Top FP)</h3><ul>"
            for c in fp_classes:
                html += f"<li><b>{c['class']}</b> — {c['fp_count']} false alarms</li>"
            html += "</ul>"

        mp = patterns.get("most_confused_pair")
        if mp:
            html += f"<p><b>最容易混淆的类别对：</b> {mp['gt']} → {mp['pred']} (发生 {mp['count']} 次)</p>"

        html += f"<p><b>小目标漏检占比：</b> {patterns.get('small_object_ratio', 0):.1%}</p>"
        html += "</div>\n"

    # Comparison
    if val_comparison or test_comparison:
        html += '<div class="card"><h2>📈 微调前后对比</h2>'
        for title, comp in [("Validation", val_comparison), ("Test", test_comparison)]:
            if comp is None:
                continue
            html += f"<h3>{title}</h3><table><tr><th>Metric</th><th>Baseline</th><th>Finetuned</th><th>Delta</th></tr>"
            for metric in ["mAP50", "mAP50_95", "precision", "recall"]:
                b = comp["baseline"][metric]
                f = comp["finetuned"][metric]
                d = comp["diff"][metric]
                cls = "metric-good" if d >= 0 else "metric-bad"
                sign = "+" if d >= 0 else ""
                html += f"<tr><td>{metric}</td><td>{b:.4f}</td><td>{f:.4f}</td><td class='{cls}'>{sign}{d:.4f}</td></tr>"
            html += "</table>"
        html += "</div>\n"

    # Charts
    if chart_paths:
        html += '<div class="card"><h2>📉 可视化图表</h2>'
        for cp in charts_rel:
            html += f'<img class="chart" src="{cp}" alt="Chart">\n'
        html += "</div>\n"

    html += """
<div class="card">
  <h2>💡 优化建议</h2>
  <ol>
    <li><b>增加训练数据：</b>对薄弱类别（AP50 最低的 25%）定向采集/增强 2-3 倍训练样本</li>
    <li><b>类别权重平衡：</b>对样本数少于中位数 50% 的类别施加 1.5-2x 的类别损失权重</li>
    <li><b>改进小目标检测：</b>减小模型下采样倍数或增加高分辨率分支</li>
    <li><b>分阶段微调：</b>先冻结 backbone 只训练 head（10 epoch），再全模型 fine-tune（20 epoch）</li>
    <li><b>集成学习：</b>训练 yolo11s 并与 yolo11n 做 TTA（Test-Time Augmentation）集成</li>
    <li><b>优化推理阈值：</b>基于验证集逐类别调整 confidence 和 NMS IoU 阈值</li>
  </ol>
</div>

</body></html>"""

    output_path.write_text(html, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate comprehensive model performance comparison report.")
    parser.add_argument("--diagnosis-dir", type=Path, default=DEFAULT_DIAGNOSIS_DIR)
    parser.add_argument("--finetune-dir", type=Path, default=DEFAULT_FINETUNE_DIR)
    parser.add_argument("--output-dir", type=Path, default=None)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.diagnosis_dir = args.diagnosis_dir.resolve()
    args.finetune_dir = args.finetune_dir.resolve()
    if args.output_dir is None:
        args.output_dir = args.diagnosis_dir / "comparison_report"
    args.output_dir = args.output_dir.resolve()

    ensure_matplotlib_agg()

    diagnosis = load_json(args.diagnosis_dir / "diagnosis_report.json")
    error_report = load_json(args.diagnosis_dir / "error_analysis.json")
    val_comp = load_json(args.finetune_dir / "comparison_val.json")
    test_comp = load_json(args.finetune_dir / "comparison_test.json")
    per_class_csv = args.diagnosis_dir / "per_class_metrics.csv"

    print("=" * 60)
    print("  性能对比报告生成")
    print("=" * 60)

    # 生成图表
    chart_paths = generate_comparison_charts(
        diagnosis, val_comp, test_comp, per_class_csv, args.output_dir
    )
    for p in chart_paths:
        print(f"  Chart: {p}")

    # 生成 HTML 报告
    html_path = args.output_dir / "diagnosis_report.html"
    generate_html_report(
        diagnosis, error_report, val_comp, test_comp, chart_paths, html_path
    )
    print(f"  HTML Report: {html_path}")

    print("\n  Report generation complete.")


if __name__ == "__main__":
    main()
