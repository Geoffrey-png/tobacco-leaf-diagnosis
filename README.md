# Tobacco Leaf Diagnosis · 烟叶病虫害检测系统

> 🚀 基于 YOLOv11 + FastAPI + Vue 3 + uni-app 的烟叶病虫害智能检测平台，支持 Web 管理台、微信小程序、图片上传、实时推理、检测历史管理。

[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green)](https://fastapi.tiangolo.com/)
[![Vue](https://img.shields.io/badge/Vue-3.5-brightgreen)](https://vuejs.org/)
[![YOLO](https://img.shields.io/badge/YOLO-11n-orange)](https://docs.ultralytics.com/)
[![License](https://img.shields.io/badge/License-CC%20BY%204.0-lightgrey)](https://creativecommons.org/licenses/by/4.0/)

✅ **当前状态：全平台检测闭环已完成** — 80 epoch YOLOv11n 正式训练完成 (mAP50 0.63)，前后端已接入真实模型，微信小程序已部署，支持拍照/相册实时检测。

### 核心特性

- 📱 **微信小程序**：uni-app + Vue 3，支持拍照/相册检测、结果展示、历史记录
- 🔍 **15 类烟草病害检测**：覆盖黑斑病、白粉病、叶斑病、花叶病毒等常见烟草病虫害
- ⚡ **实时 YOLO 推理**：RTX 2070 上单图推理 ~3.5ms，含预处理 < 8ms
- 🖥️ **全栈 Web 系统**：FastAPI 后端 + Vue 3 管理台，开箱即用
- 📊 **检测记录管理**：SQLite 持久化，支持历史查询与结果追溯
- 🎯 **自动诊断流水线**：模型评估、错误分析、定向增强、性能对比报告

## 项目结构

```text
backend/    FastAPI 后端服务
frontend/   Vue 3 + Vite + Element Plus 前端管理台
miniprogram/  uni-app 微信小程序（Vue 3 + TypeScript）
datasets/   Roboflow 原始数据和 clean v1 数据
docs/       项目文档、接口文档、数据审查报告
models/     正式模型权重目录，后端固定读取 models/best.pt
outputs/    检测结果图输出目录
runs/       YOLO 训练和评估输出目录
scripts/    项目启动、数据、训练、验证脚本
training/   数据下载、审查、清洗、训练、评估脚本
uploads/    用户上传的原始图片
```

所有虚拟环境、依赖缓存、训练配置和工具配置都放在项目目录内：

- 后端虚拟环境：`backend/.venv`
- 后端 pip 缓存：`backend/.pip-cache`
- 前端依赖：`frontend/node_modules`
- 前端 npm 缓存：`frontend/.npm-cache`
- 训练虚拟环境：`training/.venv`
- 训练 pip 缓存：`training/.pip-cache`
- Ultralytics 本地配置：`training/.ultralytics`

## 快速启动

后端：

```powershell
.\scripts\setup-backend.ps1
.\scripts\start-backend.ps1
```

后端接口文档：

```text
http://127.0.0.1:8000/docs
```

前端：

```powershell
.\scripts\setup-frontend.ps1
.\scripts\start-frontend.ps1
```

前端默认访问：

```text
http://127.0.0.1:5173
```

微信小程序：

```powershell
cd miniprogram
npm install
npm run build:mp-weixin
```

用微信开发者工具导入 `miniprogram/dist/build/mp-weixin` 目录。

真机调试时，后端默认监听 `0.0.0.0:8000`，小程序 API 地址使用电脑局域网 IP。

## 当前检测流程

1. 前端选择烟叶图片。
2. 前端调用 `POST /api/detect` 上传图片。
3. 后端把原图保存到 `uploads/`，YOLO Detector 执行推理。
4. 保存带框结果图到 `outputs/`，检测框写入 SQLite 记录。
5. 前端实时展示检测结果、风险等级与推理耗时。

## 模型性能

| 指标 | 值 |
|------|-----|
| 模型架构 | YOLOv11n (2.6M params, 6.3 GFLOPs) |
| mAP50 (Val) | 0.630 |
| mAP50-95 (Val) | 0.573 |
| 推理速度 | ~3.5ms (RTX 2070) |
| 检测类别 | 15 种烟草常见病虫害 |

详细诊断报告见 `runs/tobacco_clean_v1_diagnosis/`。

## 数据集

主数据集固定为 Roboflow Universe：

- Workspace：`test-m3lcq`
- Project：`tobacco-plant`
- Version：`11`
- 格式：YOLO/Ultralytics
- 许可证：按 Roboflow 页面记录为 CC BY 4.0

下载和审查：

```powershell
Copy-Item .env.example .env
notepad .env
.\scripts\setup-training.ps1
.\scripts\download-dataset.ps1
.\scripts\audit-dataset.ps1
```

说明和报告：

- 数据集说明：[datasets/README.md](datasets/README.md)
- 原始数据审查：[docs/DATASET_AUDIT.md](docs/DATASET_AUDIT.md)
- clean v1 审查：[docs/DATASET_CLEAN_AUDIT.md](docs/DATASET_CLEAN_AUDIT.md)

## 类别清洗

首轮训练使用 clean v1 数据集。清洗策略：

- 保留 15 个首轮训练类别。
- `Healthy` 与 `Healthy Leaf` 合并为 `Healthy`。
- 剔除极少样本类：`Black shank`、`Dead`、`Tobacco rattle virus`、`frogeye leaf spot`。
- 图片全部保留。
- 清洗后没有检测框的图片保留为空标签，作为背景样本。

执行：

```powershell
.\scripts\prepare-clean-dataset.ps1
```

清洗后训练配置：

```text
training/dataset.clean.yaml
```

clean v1 类别：

```text
Black Spot
Early Blight
Healthy
Late Blight
Leaf Miner
Leaf Mold
Leaf Spot
Mosaic Virus
Powdery Mildew
Septoria_Blight
Spider Mites
Tobacco leaf curl disease -TLCD-
Tobacco mosaic virus -TMV-
Yellow Leaf Curl Virus
brown sport
```

## 训练环境

训练环境使用 `training/.venv`。当前 GPU 训练环境验证结果：

- Python：3.13.4
- Ultralytics：8.4.62
- Torch：2.6.0+cu124
- TorchVision：0.21.0+cu124
- CUDA：12.4
- GPU：NVIDIA GeForce RTX 2070 with Max-Q Design，8GB

安装 GPU 训练环境：

```powershell
.\scripts\setup-training-gpu.ps1
```

检查训练环境：

```powershell
.\scripts\check-training-env.ps1 -RequireCuda
```

如果 CUDA 不可用，smoke 训练脚本会停止，不会自动切到 CPU 长时间训练。

## 训练脚本

训练 dry-run：

```powershell
.\scripts\train-yolo.ps1 --dry-run
```

默认正式训练配置：

- 初始权重：`yolo11n.pt`
- 数据配置：`training/dataset.clean.yaml`
- 图像尺寸：`640`
- 训练轮数：`80`
- batch：`8`
- device：`auto`
- patience：`20`
- 输出目录：`runs/tobacco_clean_v1/`

正式训练：

```powershell
.\scripts\train-yolo.ps1
```

评估正式训练权重：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt
```

导出正式权重给后端：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt
```

导出后，后端会读取：

```text
models/best.pt
```

## Smoke 训练

smoke 训练只用于验证训练链路，不作为正式模型。

```powershell
.\scripts\train-yolo-smoke.ps1
.\scripts\evaluate-yolo-smoke.ps1
```

当前 smoke 训练结果：

- 输出目录：`runs/tobacco_clean_v1_smoke/`
- smoke 权重：`runs/tobacco_clean_v1_smoke/weights/best.pt`
- 验证输出：`runs/tobacco_clean_v1_smoke_eval/`
- val 整体 `mAP50` 约 `0.516`

不要把 smoke 权重复制到 `models/best.pt`。它只训练了 2 epoch，只能证明环境和流程能跑通。

## 验证命令

后端 smoke test：

```powershell
.\scripts\smoke-backend.ps1
```

前端构建：

```powershell
cd frontend
npm run build
```

训练脚本静态检查：

```powershell
.\training\.venv\Scripts\python.exe -m py_compile training\check_training_env.py training\train_yolo.py training\evaluate_yolo.py training\export_best_model.py
```

清空本地开发数据：

```powershell
.\scripts\reset-dev-data.ps1
```

## 重要约定

- `.env` 只放本地 Roboflow API key，不提交。
- `datasets/`、`runs/`、`uploads/`、`outputs/`、`models/*.pt` 都不提交。
- `models/best.pt` 只放正式训练后的最佳权重。
- smoke 权重不接入后端。
- 训练环境和后端环境分开，避免训练依赖影响后端启动。
- `miniprogram/node_modules/`、`miniprogram/dist/` 不提交。
- 小程序 API 地址 (`miniprogram/src/api/index.ts`) 包含本地 IP，仅开发环境使用。

## 微信小程序

小程序基于 uni-app + Vue 3 + TypeScript，复用后端 API。

功能：

- 拍照检测 / 相册选图检测
- 检测结果展示（风险等级、检测框列表、置信度）
- 标注图查看（先下载到本地再预览）
- 检测历史记录与详情页
- 原图/标注图对比

技术要点：

- 后端 CORS 配置为 `["*"]`，支持小程序跨域请求。
- 后端 `base_url` 配置项可控制返回完整 URL，便于小程序加载图片。
- 小程序 `<image>` 和 `previewImage` 不支持 `http://` 远程 URL，需先 `uni.downloadFile` 下载到本地临时路径。
- 真机调试时后端监听 `0.0.0.0`，小程序 API 地址使用局域网 IP。

## 更多文档

- 小程序说明：[miniprogram/README.md](miniprogram/README.md)
- 项目计划：[docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)
- 后续计划：[docs/NEXT_STEPS_PLAN.md](docs/NEXT_STEPS_PLAN.md)
- API 文档：[docs/API.md](docs/API.md)
- 训练说明：[training/README.md](training/README.md)
- 故障排查：[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
