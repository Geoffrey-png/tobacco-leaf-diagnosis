# 训练阶段说明

本目录负责数据集下载、数据审查、类别清洗、YOLO 训练、模型评估和权重导出。后端正式推理权重固定为 `models/best.pt`，训练阶段不会自动覆盖它。

## 目录内容

```text
training/
  audit_dataset.py           审查 Roboflow 原始 v11 数据
  check_training_env.py      检查 Python、Ultralytics、Torch、CUDA 和 GPU
  class_map.clean_v1.yaml    clean v1 类别保留、合并、剔除规则
  dataset.yaml               Roboflow 原始 v11 训练配置
  dataset.clean.yaml         clean v1 训练配置
  download_roboflow.py       Roboflow v11 下载脚本
  evaluate_yolo.py           YOLO 权重评估脚本
  export_best_model.py       把正式 best.pt 导出到 models/best.pt
  prepare_clean_dataset.py   生成 clean v1 数据集
  requirements.txt           训练阶段依赖
  train_yolo.py              YOLO 训练脚本
```

## 数据集来源

主数据集：

- 来源：https://universe.roboflow.com/test-m3lcq/tobacco-plant
- Workspace：`test-m3lcq`
- Project：`tobacco-plant`
- Version：`11`
- 格式：YOLO/Ultralytics
- 本地目录：`datasets/roboflow_tobacco_plant_v11/`
- 原始配置：`training/dataset.yaml`

下载数据集需要本地 `.env`：

```powershell
Copy-Item .env.example .env
notepad .env
```

`.env` 内容格式：

```text
ROBOFLOW_API_KEY=your_key_here
```

下载和审查：

```powershell
.\scripts\setup-training.ps1
.\scripts\download-dataset.ps1
.\scripts\audit-dataset.ps1
```

审查报告：

```text
docs/DATASET_AUDIT.md
```

## clean v1 数据集

clean v1 是首轮训练用的稳健精简版数据集。

输出目录：

```text
datasets/tobacco_plant_clean_v1/
```

训练配置：

```text
training/dataset.clean.yaml
```

生成命令：

```powershell
.\scripts\prepare-clean-dataset.ps1
```

清洗规则：

- `Healthy` 与 `Healthy Leaf` 合并为 `Healthy`。
- 剔除 `Black shank`、`Dead`、`Tobacco rattle virus`、`frogeye leaf spot`。
- 被剔除类别的标注框会从标签文件中移除。
- 图片全部保留。
- 清洗后没有框的图片生成空标签，作为背景样本。

clean v1 类别数量：15。

clean v1 类别：

```text
0  Black Spot
1  Early Blight
2  Healthy
3  Late Blight
4  Leaf Miner
5  Leaf Mold
6  Leaf Spot
7  Mosaic Virus
8  Powdery Mildew
9  Septoria_Blight
10 Spider Mites
11 Tobacco leaf curl disease -TLCD-
12 Tobacco mosaic virus -TMV-
13 Yellow Leaf Curl Virus
14 brown sport
```

审查报告：

```text
docs/DATASET_CLEAN_AUDIT.md
```

当前 clean v1 审查要点：

- 图片总数：3330。
- train：2614 张。
- valid：395 张。
- test：321 张。
- 保留框数：15177。
- 移除框数：82。
- 坏图：0。
- 图片和标签一一匹配。
- 原始数据中仍记录到 4 行无效 YOLO 标注，清洗脚本已跳过并写入报告。

## 训练环境

训练虚拟环境：

```text
training/.venv
```

pip 缓存：

```text
training/.pip-cache
```

Ultralytics 配置：

```text
training/.ultralytics
```

基础训练依赖：

```powershell
.\scripts\setup-training.ps1
```

GPU 训练依赖：

```powershell
.\scripts\setup-training-gpu.ps1
```

当前 GPU 训练环境：

- Python：3.13.4
- Ultralytics：8.4.62
- Torch：2.6.0+cu124
- TorchVision：0.21.0+cu124
- Torch CUDA：12.4
- GPU：NVIDIA GeForce RTX 2070 with Max-Q Design，8GB

检查 CUDA：

```powershell
.\scripts\check-training-env.ps1 -RequireCuda
```

如果 CUDA 不可用，smoke 训练会停止，不会自动切 CPU。

## 训练前检查顺序

正式训练前建议按这个顺序走：

```powershell
.\scripts\audit-dataset.ps1
.\scripts\prepare-clean-dataset.ps1
.\scripts\setup-training-gpu.ps1
.\scripts\check-training-env.ps1 -RequireCuda
.\scripts\train-yolo.ps1 --dry-run
```

`--dry-run` 只检查配置和数据目录，不会启动训练。

## Smoke 训练

smoke 训练用于验证训练环境、数据配置、GPU、Ultralytics 和评估流程是否可用。

训练：

```powershell
.\scripts\train-yolo-smoke.ps1
```

等价核心参数：

```text
model=yolo11n.pt
data=training/dataset.clean.yaml
epochs=2
batch=4
imgsz=640
device=0
name=tobacco_clean_v1_smoke
```

评估：

```powershell
.\scripts\evaluate-yolo-smoke.ps1
```

输出：

```text
runs/tobacco_clean_v1_smoke/
runs/tobacco_clean_v1_smoke_eval/
```

当前 smoke 结果：

- 已生成：`runs/tobacco_clean_v1_smoke/weights/best.pt`
- val 整体 `mAP50` 约 `0.516`

注意：smoke 权重只训练 2 epoch，不要复制到 `models/best.pt`。

## 正式训练

默认正式训练：

```powershell
.\scripts\train-yolo.ps1
```

默认参数：

```text
model=yolo11n.pt
data=training/dataset.clean.yaml
epochs=80
batch=8
imgsz=640
device=auto
patience=20
project=runs
name=tobacco_clean_v1
```

如果 8GB 显存不足，可降低 batch：

```powershell
.\scripts\train-yolo.ps1 --batch 4
```

如果要强制使用 GPU 0：

```powershell
.\scripts\train-yolo.ps1 --device 0
```

正式训练输出：

```text
runs/tobacco_clean_v1/
```

正式最佳权重：

```text
runs/tobacco_clean_v1/weights/best.pt
```

## 评估

评估验证集：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split val
```

评估测试集：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split test
```

评估输出默认写入：

```text
runs/tobacco_clean_v1_eval/
```

## 导出后端权重

确认正式模型质量可以接受后，再导出给后端：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt
```

导出后路径：

```text
models/best.pt
```

后端 YOLO Detector 会自动检查并加载该文件。

如果 `models/best.pt` 已存在，导出脚本默认不会覆盖。确认要覆盖时使用：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt --force
```

## 重要提醒

- 不要把 `.env` 提交。
- 不要把 `datasets/`、`runs/`、`models/*.pt` 提交。
- 不要把 smoke 权重导出给后端。
- 训练环境与后端环境分开维护。
- 如果 PowerShell 显示中文乱码，文件本身通常仍是 UTF-8，可用 VS Code 打开查看。
