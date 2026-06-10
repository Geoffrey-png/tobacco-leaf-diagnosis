# 数据集目录

本项目主数据集固定为 Roboflow Universe 的 `test-m3lcq/tobacco-plant`，版本 `11`。

## 数据集信息

- 来源：https://universe.roboflow.com/test-m3lcq/tobacco-plant
- Workspace：`test-m3lcq`
- Project：`tobacco-plant`
- Version：`11`
- 任务类型：Object Detection
- 许可证：CC BY 4.0
- 本地目录：`datasets/roboflow_tobacco_plant_v11/`

## 下载

先在项目根目录复制 `.env.example` 为 `.env`，填入 Roboflow API key：

```powershell
Copy-Item .env.example .env
notepad .env
```

然后运行：

```powershell
.\scripts\setup-training.ps1
.\scripts\download-dataset.ps1
```

下载完成后会生成：

- `datasets/roboflow_tobacco_plant_v11/`
- `training/dataset.yaml`

## 审查

```powershell
.\scripts\audit-dataset.ps1
```

审查报告会写入：

```text
docs/DATASET_AUDIT.md
```
