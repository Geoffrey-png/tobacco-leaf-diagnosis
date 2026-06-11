# 微信小程序

基于 uni-app + Vue 3 + TypeScript 的烟叶病虫害检测微信小程序。

## 目录结构

```text
src/
  api/          API 请求封装
  types/        TypeScript 类型定义
  pages/
    index/      首页 — 拍照/相册检测
    history/    历史记录列表
    detail/     检测详情页
  static/       TabBar 图标等静态资源
  App.vue       全局样式
  pages.json    页面路由与 TabBar 配置
  manifest.json 小程序配置
dist/
  build/
    mp-weixin/  编译产物，用微信开发者工具导入此目录
```

## 快速开始

安装依赖：

```powershell
cd miniprogram
npm install
```

编译微信小程序：

```powershell
npm run build:mp-weixin
```

用微信开发者工具导入 `miniprogram/dist/build/mp-weixin` 目录。

## API 配置

`src/api/index.ts` 中的 `BASE_URL` 控制后端地址：

- 模拟器调试：`http://127.0.0.1:8000/api`
- 真机调试：`http://<电脑局域网IP>:8000/api`
- 生产环境：`https://your-domain.com/api`

## 真机调试

1. 后端启动脚本已配置 `--host 0.0.0.0`，允许局域网访问。
2. 修改 `BASE_URL` 为电脑局域网 IP。
3. 重新编译：`npm run build:mp-weixin`。
4. 微信开发者工具点击「真机调试」，手机扫码。
5. 确保手机和电脑在同一 WiFi 网络。

## 图片加载

微信小程序的 `<image>` 组件和 `previewImage` API 不支持直接加载 `http://` 协议的远程 URL。

解决方案：使用 `uni.downloadFile` 将远程图片下载到本地临时路径后再显示。

- 详情页：加载时自动下载原图和标注图。
- 历史页：列表加载后并行下载所有缩略图。
- 预览图：点击查看时先下载再调用 `previewImage`。

## 后端配合

后端需做以下配置：

- CORS：`config.py` 中 `cors_origins` 设为 `["*"]`。
- base_url：如需返回完整 URL，在 `.env` 或配置中设置 `base_url=http://<IP>:8000`。

## 发布

正式版需申请微信小程序 AppID，填入 `src/manifest.json` 的 `mp-weixin.appid` 字段。

生产环境后端需配置 HTTPS，并将域名添加到小程序后台的「服务器域名」白名单。
