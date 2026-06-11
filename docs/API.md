# API 说明

后端默认地址：

```text
http://127.0.0.1:8000
```

前端开发环境通过 Vite 代理访问 `/api`。后端接口统一前缀为 `/api`。

### base_url 配置

后端 `config.py` 中的 `base_url` 字段可控制图片 URL 前缀：

- 默认空字符串：返回相对路径 `/api/files/uploads/xxx.jpg`
- 设置为 `http://10.3.49.34:8000`：返回完整 URL `http://10.3.49.34:8000/api/files/uploads/xxx.jpg`

微信小程序需要完整 URL，真机调试时设置 `base_url` 为局域网 IP。

## 数据结构

### ModelInfo

```json
{
  "loaded": false,
  "status": "not_loaded",
  "model_name": null,
  "classes": [],
  "message": "模型权重尚未放入 models/best.pt，当前系统只保存上传记录。"
}
```

字段说明：

- `loaded`：模型是否已成功加载。
- `status`：模型状态。常见值：`not_loaded`、`loaded`、`load_failed`。
- `model_name`：当前权重文件名。没有权重时为 `null`。
- `classes`：模型类别列表。
- `message`：给前端展示的人类可读说明。

### DetectionBox

```json
{
  "label": "Leaf Spot",
  "confidence": 0.91,
  "x": 120.5,
  "y": 80.0,
  "width": 64.2,
  "height": 52.4
}
```

字段说明：

- `label`：类别名称。
- `confidence`：置信度，范围 0 到 1。
- `x`、`y`：检测框左上角像素坐标。
- `width`、`height`：检测框像素宽高。

### DetectionRecord

```json
{
  "id": 1,
  "original_filename": "leaf.png",
  "stored_filename": "uuid.png",
  "content_type": "image/png",
  "image_url": "/uploads/uuid.png",
  "output_url": "/outputs/uuid_detected.jpg",
  "status": "completed",
  "message": "检测完成，共返回 3 个检测框。",
  "risk_level": "attention",
  "result_code": "detected",
  "boxes": [],
  "inference_ms": 45.32,
  "created_at": "2026-06-09T00:00:00",
  "updated_at": "2026-06-09T00:00:00"
}
```

字段说明：

- `image_url`：上传原图访问路径。
- `output_url`：检测结果图访问路径。无模型时为 `null`。
- `status`：检测状态。取值：`pending_model`、`completed`、`failed`。
- `result_code`：结果代码。常见值：`model_not_ready`、`detected`、`model_load_failed`、`inference_failed`。
- `risk_level`：风险等级。当前取值主要为 `unknown`、`none`、`attention`。
- `boxes`：检测框数组。
- `inference_ms`：推理耗时，单位毫秒。无推理时为 `null`。

## GET /api/health

服务健康检查。

响应示例：

```json
{
  "status": "ok",
  "service": "tobacco-detection-api"
}
```

## GET /api/model/info

查询模型加载状态。

### 无正式权重时

当 `models/best.pt` 不存在时：

```json
{
  "loaded": false,
  "status": "not_loaded",
  "model_name": null,
  "classes": [],
  "message": "模型权重尚未放入 models/best.pt，当前系统只保存上传记录。"
}
```

### 已加载正式权重时

```json
{
  "loaded": true,
  "status": "loaded",
  "model_name": "best.pt",
  "classes": [
    "Black Spot",
    "Early Blight",
    "Healthy"
  ],
  "message": "YOLO 模型已加载，置信度阈值 0.25。"
}
```

## POST /api/detect

上传单张图片并创建检测记录。

请求：

```text
multipart/form-data
file: jpg/png/webp/bmp
```

限制：

- 支持类型：`image/jpeg`、`image/png`、`image/webp`、`image/bmp`。
- 默认大小上限：20MB。
- 非图片或超限文件返回 400。

### 无正式权重时响应

```json
{
  "id": 1,
  "original_filename": "leaf.png",
  "stored_filename": "uuid.png",
  "content_type": "image/png",
  "image_url": "/uploads/uuid.png",
  "output_url": null,
  "status": "pending_model",
  "message": "图片已保存，模型权重尚未放入 models/best.pt，等待后续模型检测。",
  "risk_level": "unknown",
  "result_code": "model_not_ready",
  "boxes": [],
  "inference_ms": null,
  "created_at": "2026-06-09T00:00:00",
  "updated_at": "2026-06-09T00:00:00"
}
```

### 已加载正式权重时响应

```json
{
  "id": 2,
  "original_filename": "leaf.png",
  "stored_filename": "uuid.png",
  "content_type": "image/png",
  "image_url": "/uploads/uuid.png",
  "output_url": "/outputs/uuid_detected.jpg",
  "status": "completed",
  "message": "检测完成，共返回 2 个检测框。",
  "risk_level": "attention",
  "result_code": "detected",
  "boxes": [
    {
      "label": "Leaf Spot",
      "confidence": 0.91,
      "x": 120.5,
      "y": 80.0,
      "width": 64.2,
      "height": 52.4
    }
  ],
  "inference_ms": 45.32,
  "created_at": "2026-06-09T00:00:00",
  "updated_at": "2026-06-09T00:00:00"
}
```

## GET /api/detections

检测历史列表。

查询参数：

- `limit`：默认 20，范围 1 到 100。
- `offset`：默认 0。

响应示例：

```json
{
  "items": [],
  "total": 0
}
```

## GET /api/detections/{id}

检测详情。

不存在时返回 404。

响应结构与 `DetectionRecord` 一致。

## 静态文件

后端挂载两个静态目录：

```text
/api/files/uploads/{filename}
/api/files/outputs/{filename}
```

说明：

- `/uploads` 返回上传原图。
- `/outputs` 返回 YOLO 结果图。
- 没有正式模型时不会生成 `output_url`。

## 错误情况

常见错误：

- 上传非图片：400。
- 上传图片超过大小限制：400。
- 检测记录不存在：404。
- 模型权重存在但加载失败：检测记录状态为 `failed`，`result_code=model_load_failed`。
- 推理过程失败：检测记录状态为 `failed`，`result_code=inference_failed`。
