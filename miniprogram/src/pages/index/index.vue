<template>
  <view class="page">
    <!-- 顶部提示 -->
    <view class="tip-bar">
      <text class="tip-text">拍摄或选择烟叶照片，AI 自动识别病虫害</text>
    </view>

    <!-- 预览区域 -->
    <view class="preview-area">
      <image
        v-if="previewSrc"
        :src="previewSrc"
        mode="aspectFit"
        class="preview-img"
        @tap="onPreviewOriginal"
      />
      <view v-else class="placeholder">
        <text class="placeholder-icon">📷</text>
        <text class="placeholder-text">点击下方按钮选择图片</text>
      </view>
    </view>

    <!-- 检测结果摘要 -->
    <view v-if="lastRecord" class="result-card">
      <view class="result-header">
        <text class="result-title">检测结果</text>
        <text :class="['result-badge', `risk-${lastRecord.risk_level}`]">
          {{ riskLabel(lastRecord.risk_level) }}
        </text>
      </view>
      <text class="result-msg">{{ lastRecord.message }}</text>
      <view v-if="lastRecord.boxes?.length" class="box-list">
        <view v-for="(box, i) in lastRecord.boxes" :key="i" class="box-item">
          <text class="box-label">{{ box.label }}</text>
          <text class="box-conf">{{ (box.confidence * 100).toFixed(1) }}%</text>
        </view>
      </view>
      <view v-if="lastRecord.output_url" class="result-actions">
        <button class="btn-secondary" size="mini" @tap="onViewResult">
          查看标注图
        </button>
        <button class="btn-secondary" size="mini" @tap="onGoDetail">
          查看详情
        </button>
      </view>
    </view>

    <!-- 底部操作区 -->
    <view class="action-bar">
      <button class="btn-primary" :disabled="uploading" @tap="chooseFromAlbum">
        {{ uploading ? '检测中…' : '🖼 相册选图' }}
      </button>
      <button class="btn-primary btn-camera" :disabled="uploading" @tap="takePhoto">
        {{ uploading ? '检测中…' : '📷 拍照检测' }}
      </button>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { uploadDetection, type DetectionRecord } from '@/api'

const previewSrc = ref('')
const uploading = ref(false)
const lastRecord = ref<DetectionRecord | null>(null)

/** 从相册选择 */
function chooseFromAlbum() {
  uni.chooseMedia({
    count: 1,
    mediaType: ['image'],
    sourceType: ['album'],
    success: (res) => handleFile(res.tempFiles[0].tempFilePath),
  })
}

/** 拍照 */
function takePhoto() {
  uni.chooseMedia({
    count: 1,
    mediaType: ['image'],
    sourceType: ['camera'],
    success: (res) => handleFile(res.tempFiles[0].tempFilePath),
  })
}

/** 处理选中文件 */
async function handleFile(filePath: string) {
  previewSrc.value = filePath
  lastRecord.value = null
  uploading.value = true
  try {
    // 压缩图片减少上传时间
    const compressed = await compressImage(filePath)
    const record = await uploadDetection(compressed)
    lastRecord.value = record
    uni.showToast({
      title: `检测完成 — ${record.boxes?.length ?? 0} 个目标`,
      icon: 'success',
      duration: 2000,
    })
  } catch {
    // 错误已在 api 层 toast 显示
  } finally {
    uploading.value = false
  }
}

/** 压缩图片 */
function compressImage(src: string): Promise<string> {
  return new Promise((resolve) => {
    uni.compressImage({
      src,
      quality: 80,
      success: (res) => resolve(res.tempFilePath),
      fail: () => resolve(src), // 压缩失败使用原图
    })
  })
}

/** 预览原图 */
function onPreviewOriginal() {
  if (previewSrc.value) {
    uni.previewImage({ urls: [previewSrc.value] })
  }
}

/** 下载远程图片到本地临时路径 */
function downloadToLocal(url: string): Promise<string> {
  return new Promise((resolve, reject) => {
    uni.downloadFile({
      url,
      success: (res) => {
        if (res.statusCode === 200) resolve(res.tempFilePath)
        else reject(new Error(`下载失败: ${res.statusCode}`))
      },
      fail: reject,
    })
  })
}

/** 查看标注图（先下载到本地再预览） */
async function onViewResult() {
  if (!lastRecord.value?.output_url) return
  try {
    uni.showLoading({ title: '加载中…' })
    const localPath = await downloadToLocal(lastRecord.value.output_url)
    uni.hideLoading()
    uni.previewImage({ urls: [localPath] })
  } catch {
    uni.hideLoading()
    uni.showToast({ title: '加载标注图失败', icon: 'none' })
  }
}

/** 跳转详情页 */
function onGoDetail() {
  if (lastRecord.value) {
    uni.navigateTo({ url: `/pages/detail/detail?id=${lastRecord.value.id}` })
  }
}

/** 风险等级标签 */
function riskLabel(level: string): string {
  const map: Record<string, string> = {
    none: '✅ 健康',
    attention: '⚠️ 需关注',
    danger: '🔴 严重',
  }
  return map[level] ?? '未知'
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f7fa;
  display: flex;
  flex-direction: column;
  padding-bottom: env(safe-area-inset-bottom);
}

.tip-bar {
  background: #e8f5e9;
  padding: 20rpx 30rpx;
  text-align: center;
}
.tip-text {
  font-size: 26rpx;
  color: #2e7d32;
}

.preview-area {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 30rpx;
  min-height: 400rpx;
}
.preview-img {
  width: 100%;
  max-height: 600rpx;
  border-radius: 16rpx;
}
.placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20rpx;
}
.placeholder-icon {
  font-size: 80rpx;
}
.placeholder-text {
  font-size: 28rpx;
  color: #999;
}

.result-card {
  margin: 0 30rpx 20rpx;
  background: #fff;
  border-radius: 16rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.06);
}
.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16rpx;
}
.result-title {
  font-size: 32rpx;
  font-weight: 600;
  color: #333;
}
.result-badge {
  font-size: 24rpx;
  padding: 6rpx 16rpx;
  border-radius: 20rpx;
  color: #fff;
}
.risk-none { background: #4caf50; }
.risk-attention { background: #ff9800; }
.risk-danger { background: #f44336; }

.result-msg {
  font-size: 26rpx;
  color: #666;
  margin-bottom: 16rpx;
}

.box-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-bottom: 16rpx;
}
.box-item {
  display: flex;
  align-items: center;
  gap: 8rpx;
  background: #f0f5ff;
  padding: 8rpx 16rpx;
  border-radius: 8rpx;
}
.box-label {
  font-size: 24rpx;
  color: #1565c0;
  font-weight: 500;
}
.box-conf {
  font-size: 22rpx;
  color: #666;
}

.result-actions {
  display: flex;
  gap: 20rpx;
  justify-content: center;
}
.btn-secondary {
  background: #e8f5e9;
  color: #2e7d32;
  border: none;
  border-radius: 8rpx;
  font-size: 26rpx;
}

.action-bar {
  display: flex;
  gap: 20rpx;
  padding: 30rpx;
  background: #fff;
  box-shadow: 0 -2rpx 12rpx rgba(0, 0, 0, 0.04);
}
.btn-primary {
  flex: 1;
  background: #2e8b57;
  color: #fff;
  border: none;
  border-radius: 12rpx;
  font-size: 30rpx;
  font-weight: 600;
  padding: 24rpx 0;
}
.btn-primary[disabled] {
  background: #a5d6a7;
  color: #fff;
}
.btn-camera {
  background: #1b5e20;
}
</style>
