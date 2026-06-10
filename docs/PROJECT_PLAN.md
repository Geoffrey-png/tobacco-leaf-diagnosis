# 烟叶病虫害检测系统项目计划

## Summary

项目目标是构建一个真正可用的烟叶病虫害检测系统，而不是演示型页面。系统分阶段完成：

1. 先搭建可启动、可上传、可保存记录的前后端检测系统。
2. 接入 Roboflow tobacco plant v11 数据集。
3. 清洗原始类别，生成首轮训练用 clean v1 数据集。
4. 实现后端 YOLO 推理适配层。
5. 准备训练、评估和导出脚本。
6. 配置 GPU 训练环境并完成 2 epoch smoke 训练验证。
7. 后续进行正式训练、评估和模型接入。

当前项目已完成 1 到 6。下一阶段建议进入正式训练参数选择和正式训练。

## 当前完成情况

### 前后端系统

- 后端：FastAPI + SQLite + SQLAlchemy。
- 前端：Vue 3 + Vite + TypeScript + Element Plus。
- 后端提供健康检查、模型状态、图片上传检测、历史记录和详情接口。
- 前端提供检测工作台、图片预览、模型状态、历史记录和详情抽屉。
- 无正式模型时，检测接口只保存记录并返回 `model_not_ready`，不生成虚假结论。

### 模型接入

- 后端已经实现 YOLO Detector。
- 后端固定检查 `models/best.pt`。
- 权重不存在时返回 `not_loaded`。
- 权重存在时加载 Ultralytics YOLO，推理后保存结果图到 `outputs/`。
- 检测框使用像素坐标：`x`、`y`、`width`、`height`。

### 数据集接入

- 数据集：Roboflow Universe `test-m3lcq/tobacco-plant` v11。
- 下载目录：`datasets/roboflow_tobacco_plant_v11/`。
- 原始配置：`training/dataset.yaml`。
- 原始审查报告：`docs/DATASET_AUDIT.md`。

### clean v1 数据集

- 输出目录：`datasets/tobacco_plant_clean_v1/`。
- 配置文件：`training/dataset.clean.yaml`。
- 审查报告：`docs/DATASET_CLEAN_AUDIT.md`。
- 图片总数：3330。
- 训练类别数：15。
- 保留框数：15177。
- 移除框数：82。

### 训练环境

- 训练虚拟环境：`training/.venv`。
- GPU 环境已验证可用。
- 当前 CUDA 训练组合：`torch==2.6.0+cu124`、`torchvision==0.21.0+cu124`、`ultralytics==8.4.62`。
- GPU：NVIDIA GeForce RTX 2070 with Max-Q Design，8GB。

### smoke 训练

- 已完成 2 epoch smoke 训练。
- 输出目录：`runs/tobacco_clean_v1_smoke/`。
- smoke 权重：`runs/tobacco_clean_v1_smoke/weights/best.pt`。
- smoke 评估目录：`runs/tobacco_clean_v1_smoke_eval/`。
- val 整体 `mAP50` 约 `0.516`。
- smoke 权重没有导出到 `models/best.pt`。

## Key Design

### 系统边界

- 后端负责上传、记录、推理和结果图输出。
- 前端负责用户操作、状态展示和历史记录查看。
- 训练脚本独立于后端运行。
- 正式训练完成后，只通过 `models/best.pt` 与后端衔接。

### 数据流

检测流程：

```text
前端上传图片
  -> FastAPI /api/detect
  -> 保存原图到 uploads/
  -> YOLO Detector 检查 models/best.pt
  -> 无权重：记录 pending_model
  -> 有权重：推理，保存 outputs/，记录 boxes
  -> 前端展示检测状态和历史记录
```

训练流程：

```text
Roboflow v11 原始数据
  -> audit_dataset.py
  -> prepare_clean_dataset.py
  -> dataset.clean.yaml
  -> train_yolo.py
  -> evaluate_yolo.py
  -> export_best_model.py
  -> models/best.pt
```

### 类别策略

首轮不追求覆盖所有原始类别，而是先训练一个更稳健的 15 类模型。

合并：

- `Healthy`
- `Healthy Leaf`

剔除：

- `Black shank`
- `Dead`
- `Tobacco rattle virus`
- `frogeye leaf spot`

## Test Plan

### 后端

```powershell
.\scripts\smoke-backend.ps1
```

验证内容：

- FastAPI 能启动。
- `GET /api/health` 返回正常。
- `GET /api/model/info` 在无正式权重时返回 `not_loaded`。
- 上传图片能写入 `uploads/` 和 SQLite。
- 无正式权重时返回 `model_not_ready`。

### 前端

```powershell
cd frontend
npm run build
```

验证内容：

- TypeScript 编译通过。
- Vite 生产构建通过。
- 页面结构和接口类型没有明显断裂。

### 数据

```powershell
.\scripts\audit-dataset.ps1
.\scripts\prepare-clean-dataset.ps1
```

验证内容：

- 原始数据审查报告可生成。
- clean v1 数据可生成。
- 图片和标签一一匹配。
- clean 标签 class id 在 0 到 14 范围内。

### 训练

```powershell
.\scripts\check-training-env.ps1 -RequireCuda
.\scripts\train-yolo.ps1 --dry-run
.\scripts\train-yolo-smoke.ps1
.\scripts\evaluate-yolo-smoke.ps1
```

验证内容：

- CUDA 可用。
- clean 数据配置可读取。
- 2 epoch 训练能完成。
- smoke `best.pt` 能被评估。
- `models/best.pt` 不被自动覆盖。

## Assumptions

- 当前项目是本地研究和开发用途。
- Ultralytics 使用 AGPL-3.0 许可，后续如需闭源商用，应重新评估 ONNX Runtime 或其他部署方案。
- smoke 权重不代表正式模型质量。
- 正式模型必须经过完整训练和评估后再导出到 `models/best.pt`。
- 数据集许可证和使用范围按 Roboflow 页面说明执行。
- 项目目录中的虚拟环境、缓存、数据集、训练输出和权重不提交版本库。

## Next Steps

建议下一步：

1. 选择正式训练参数。
2. 使用 clean v1 跑正式 80 epoch 训练。
3. 分别评估 val 和 test。
4. 查看混淆矩阵和类别指标，判断是否需要第二轮数据清洗。
5. 如果模型质量可接受，把正式 `best.pt` 导出到 `models/best.pt`。
6. 启动后端和前端，上传测试图片做真实端到端检测。
