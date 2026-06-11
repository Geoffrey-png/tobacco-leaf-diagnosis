# 故障排查

本文记录当前项目常见问题和处理方式。

## PowerShell 显示中文乱码

现象：

- `Get-Content README.md` 显示乱码。
- 但 VS Code 打开文件是正常中文。

原因：

- Windows PowerShell 默认控制台编码可能不是 UTF-8。
- 文件本身通常仍是 UTF-8。

处理：

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutputEncoding = [System.Text.Encoding]::UTF8
```

也可以直接用 VS Code 查看 Markdown 文件。

## training/.venv 启动失败

现象：

```text
Unable to create process using ...
```

原因：

- 训练虚拟环境由旧 Python 创建。
- 系统上的旧 Python 路径已经不存在。

处理：

```powershell
python -m venv --upgrade training\.venv
```

然后重新检查：

```powershell
.\training\.venv\Scripts\python.exe --version
.\scripts\train-yolo.ps1 --dry-run
```

## CUDA 不可用

现象：

```text
cuda_available: false
```

处理：

1. 确认显卡驱动：

```powershell
nvidia-smi
```

2. 安装 GPU 训练环境：

```powershell
.\scripts\setup-training-gpu.ps1
```

3. 再次检查：

```powershell
.\scripts\check-training-env.ps1 -RequireCuda
```

如果仍不可用，不要直接跑正式训练。先处理 PyTorch CUDA wheel、驱动版本或 Python 版本问题。

## Ultralytics 访问用户目录失败

现象：

```text
PermissionError: AppData\Roaming\Ultralytics\settings.json
```

原因：

- Ultralytics 默认想把配置写入用户目录。
- 当前项目要求本地环境文件都放在项目目录内。

当前处理：

- `training/check_training_env.py`
- `training/train_yolo.py`
- `training/evaluate_yolo.py`

这些脚本会把 `YOLO_CONFIG_DIR` 指向：

```text
training/.ultralytics
```

如果仍报错，先确认该目录存在：

```powershell
Get-ChildItem training\.ultralytics -Force
```

## NumPy 或 Pillow 二进制扩展导入失败

现象：

```text
Importing the numpy C-extensions failed
ImportError: cannot import name '_imaging' from 'PIL'
```

原因：

- 虚拟环境从旧 Python 原地升级后，残留了旧 Python 版本的二进制 wheel。

处理：

```powershell
.\training\.venv\Scripts\python.exe -m pip install --force-reinstall numpy Pillow opencv-python opencv-python-headless scipy matplotlib --cache-dir training\.pip-cache
```

然后检查：

```powershell
.\scripts\check-training-env.ps1 -RequireCuda
```

## roboflow 和 OpenCV 版本提示

现象：

```text
roboflow 1.1.50 requires opencv-python-headless==4.10.0.84
```

说明：

- `roboflow` 固定要求旧版 `opencv-python-headless`。
- Ultralytics 训练链路可以使用新版 OpenCV。
- 当前已经完成训练和评估验证，这个提示不影响 YOLO 训练。

建议：

- 下载数据集时使用 `download_roboflow.py`。
- 训练时以 Ultralytics 可用为主。
- 如果后续频繁下载数据和训练互相影响，可以把“下载环境”和“训练环境”拆成两个虚拟环境。

## train-yolo-smoke.ps1 不启动 CPU 训练

现象：

```text
CUDA is not available in the training environment.
```

原因：

- smoke 脚本使用 `--require-cuda`。
- 如果 CUDA 不可用，它会停止。

这是预期行为。CPU 训练会非常慢，容易误以为系统卡死。

## models/best.pt 不存在

现象：

```text
GET /api/model/info -> not_loaded
POST /api/detect -> model_not_ready
```

原因：

- 正式模型还没有导出到 `models/best.pt`。

处理：

完成正式训练后执行：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt
```

如果要覆盖旧模型：

```powershell
.\scripts\export-best-model.ps1 --source runs\tobacco_clean_v1\weights\best.pt --force
```

## 不要误用 smoke 权重

smoke 权重路径：

```text
runs/tobacco_clean_v1_smoke/weights/best.pt
```

它只训练 2 epoch，目的是验证训练链路。不要复制到：

```text
models/best.pt
```

正式模型应来自：

```text
runs/tobacco_clean_v1/weights/best.pt
```

## 小程序图片显示黑屏

现象：

- 检测结果页或历史页图片区域全黑，无法显示。

原因：

- 微信小程序的 `<image>` 组件和 `previewImage` API 不支持直接加载 `http://` 协议的远程 URL。

处理：

- 使用 `uni.downloadFile` 先将远程图片下载到本地临时路径。
- 再用本地路径绑定 `<image>` 的 `src` 或传给 `previewImage`。
- 已在详情页、历史页、首页全部实现该方案。

## 真机调试无法上传/连接后端

现象：

- 手机扫码后，上传照片失败或无法加载数据。

原因：

- 小程序 API 地址配置为 `127.0.0.1`，手机无法访问电脑本地回环。

处理：

1. 后端启动脚本使用 `--host 0.0.0.0` 监听所有网卡。
2. 修改 `miniprogram/src/api/index.ts` 中的 `BASE_URL` 为电脑局域网 IP。
3. 确保手机和电脑在同一 WiFi 网络。
4. 如果仍无法连接，检查 Windows 防火墙是否放行了 8000 端口。

## 微信开发者工具找不到 app.json

现象：

```text
在项目根目录未找到 app.json
```

原因：

- 导入了源码目录而非编译产物。

处理：

- 微信开发者工具导入时选择 `miniprogram/dist/build/mp-weixin` 目录，不是 `miniprogram` 或 `miniprogram/src`。
