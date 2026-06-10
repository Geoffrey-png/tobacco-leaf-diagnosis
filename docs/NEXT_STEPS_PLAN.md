# 后续实施计划

## Summary

当前系统已经完成前后端框架、数据集接入、clean v1 数据清洗、YOLO 后端适配、训练脚本、GPU 环境和 2 epoch smoke 训练验证。下一阶段目标是训练出可用的正式模型，并把正式模型接入后端完成真实端到端检测。

后续工作分为 5 个阶段：

1. 正式训练准备。
2. clean v1 正式训练。
3. 模型评估与问题分析。
4. 正式权重接入后端。
5. 系统验收和优化。

## 阶段一：正式训练准备

### 目标

确认训练环境、数据、脚本和输出目录都处于可复现状态，避免正式训练中途因为环境或数据问题失败。

### 执行内容

运行数据和环境检查：

```powershell
.\scripts\audit-dataset.ps1
.\scripts\prepare-clean-dataset.ps1
.\scripts\setup-training-gpu.ps1
.\scripts\check-training-env.ps1 -RequireCuda
.\scripts\train-yolo.ps1 --dry-run
```

确认以下文件存在：

```text
training/dataset.clean.yaml
datasets/tobacco_plant_clean_v1/
runs/tobacco_clean_v1_smoke/weights/best.pt
```

确认以下文件不存在或暂不使用：

```text
models/best.pt
```

### 验收标准

- CUDA 可用。
- `train-yolo.ps1 --dry-run` 通过。
- clean v1 数据集中 train/valid/test 图片和标签匹配。
- 不把 smoke 权重复制到 `models/best.pt`。

## 阶段二：clean v1 正式训练

### 目标

使用 clean v1 数据集训练首个正式 YOLO 模型，输出正式训练 run 和最佳权重。

### 默认训练方案

默认配置：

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

启动正式训练：

```powershell
.\scripts\train-yolo.ps1
```

如果显存不足，改用：

```powershell
.\scripts\train-yolo.ps1 --batch 4 --device 0
```

### 输出产物

```text
runs/tobacco_clean_v1/
runs/tobacco_clean_v1/weights/best.pt
runs/tobacco_clean_v1/weights/last.pt
runs/tobacco_clean_v1/results.csv
runs/tobacco_clean_v1/confusion_matrix.png
runs/tobacco_clean_v1/confusion_matrix_normalized.png
```

### 验收标准

- 训练正常完成或早停。
- `runs/tobacco_clean_v1/weights/best.pt` 存在。
- `results.csv` 和混淆矩阵存在。
- 训练过程没有 CUDA out of memory 或数据损坏错误。

## 阶段三：模型评估与问题分析

### 目标

评估正式模型在验证集和测试集上的表现，判断是否可以接入后端。

### 执行命令

验证集评估：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split val --name tobacco_clean_v1_val
```

测试集评估：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split test --name tobacco_clean_v1_test
```

### 重点查看

查看以下文件：

```text
runs/tobacco_clean_v1/results.csv
runs/tobacco_clean_v1/confusion_matrix.png
runs/tobacco_clean_v1_val/
runs/tobacco_clean_v1_test/
```

重点判断：

- 整体 `mAP50`。
- 整体 `mAP50-95`。
- 每个类别的 Precision 和 Recall。
- 类别混淆是否严重。
- 少样本类别是否几乎不可识别。
- 健康类是否和病害类混淆。

### 初步通过标准

首轮模型建议至少满足：

- 整体 `mAP50` 明显高于 smoke 训练结果。
- 核心高频类别有可用 Recall。
- `Healthy` 类不要大量误检为病害。
- 前端实际上传测试图片时能返回合理检测框。

如果指标不达标，不急着接入后端，先进入“数据和训练优化”。

## 阶段四：正式权重接入后端

### 目标

把正式训练出的 `best.pt` 导出到后端固定读取位置，完成真实检测闭环。

### 执行命令

导出正式模型：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt
```

如果已有旧模型且确认覆盖：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt --force
```

启动后端和前端：

```powershell
.\scripts\start-backend.ps1
.\scripts\start-frontend.ps1
```

检查模型状态：

```text
http://127.0.0.1:8000/api/model/info
```

预期：

```json
{
  "loaded": true,
  "status": "loaded",
  "model_name": "best.pt"
}
```

### 验收标准

- `models/best.pt` 存在。
- `/api/model/info` 返回 `loaded=true`。
- 前端上传图片后返回 `status=completed`。
- 检测记录中 `boxes` 有数据或明确为空。
- 如果有检测框，`outputs/` 中生成结果图。
- 前端详情页优先显示结果图。

## 阶段五：系统验收

### 后端验收

运行：

```powershell
.\scripts\smoke-backend.ps1
```

人工验证：

- 上传 jpg/png/webp/bmp 正常。
- 上传非图片返回 400。
- 检测历史可读取。
- 检测详情可读取。
- `uploads/` 和 `outputs/` 文件可访问。

### 前端验收

运行：

```powershell
cd frontend
npm run build
```

人工验证：

- 模型状态显示已加载。
- 上传图片后按钮 loading 正常。
- 检测结果状态显示完成。
- 历史记录刷新后仍存在。
- 详情页显示检测框表格。
- 有 `output_url` 时显示结果图。

### 端到端验收

准备 10 到 20 张未参与训练的烟叶图片，覆盖：

- 健康叶片。
- 单一病害。
- 多病斑图片。
- 背景复杂图片。
- 光照偏暗或偏亮图片。
- 手机拍摄图片。

记录：

- 是否能成功上传。
- 是否能完成推理。
- 检测框是否大致合理。
- 类别是否明显错误。
- 推理耗时是否可接受。

## 可选优化计划

### 数据优化

如果正式模型效果不稳定，优先处理数据：

- 复核 `docs/DATASET_CLEAN_AUDIT.md` 中记录的问题。
- 检查混淆严重的类别图片。
- 补充少样本类别。
- 统一类别命名，例如后续把 `brown sport` 修正为更规范的病害名。
- 对健康类和背景图做更严格复核。

### 训练优化

可尝试：

```powershell
.\scripts\train-yolo.ps1 --model yolo11s.pt --batch 4 --device 0 --name tobacco_clean_v1_yolo11s
```

或调整：

- `epochs=120`
- `patience=30`
- `batch=4`
- `imgsz=768`

注意：8GB 显存下，`imgsz=768` 或更大模型可能需要降低 batch。

### 后端优化

模型可用后再考虑：

- 增加置信度阈值配置。
- 增加按检测状态筛选历史记录。
- 增加删除检测记录和文件清理功能。
- 增加模型热加载或重启加载说明。
- 增加推理失败日志。

### 前端优化

模型可用后再考虑：

- 在预览图上叠加检测框。
- 增加类别筛选。
- 增加置信度显示和排序。
- 增加模型信息面板。
- 增加批量上传。

## 风险与注意事项

- smoke 权重只验证链路，不代表正式模型。
- `models/best.pt` 只能放正式模型。
- Roboflow 数据存在类别不均衡，正式训练后可能需要第二轮清洗。
- 训练环境里 `roboflow` 与新版 OpenCV 有依赖提示，目前不影响 YOLO 训练；如果后续下载数据受影响，可拆分下载环境和训练环境。
- Ultralytics 使用 AGPL-3.0 许可；如果后续要闭源商用，需要重新评估部署方案。

## 推荐下一步

建议下一步直接执行正式训练：

```powershell
.\scripts\train-yolo.ps1
```

训练结束后先不要导出到后端，先执行：

```powershell
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split val --name tobacco_clean_v1_val
.\scripts\evaluate-yolo.ps1 --weights runs\tobacco_clean_v1\weights\best.pt --split test --name tobacco_clean_v1_test
```

确认指标和实际图片检测效果后，再导出：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt
```
