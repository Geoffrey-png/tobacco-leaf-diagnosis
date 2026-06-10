# Backend

FastAPI 后端服务，负责图片上传、检测记录保存和模型推理接口预留。

## 启动

```powershell
cd ..
.\scripts\setup-backend.ps1
.\scripts\start-backend.ps1
```

## API

- `GET /api/health`
- `GET /api/model/info`
- `POST /api/detect`
- `GET /api/detections`
- `GET /api/detections/{id}`
