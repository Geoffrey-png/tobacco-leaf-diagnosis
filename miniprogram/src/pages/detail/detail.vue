<template>
  <view class="page">
    <view v-if="loading" class="loading">
      <text class="loading-text">加载中…</text>
    </view>

    <view v-else-if="record" class="content">
      <!-- 标注结果图 -->
      <view class="image-section">
        <image
          v-if="localOutputUrl"
          :src="localOutputUrl"
          mode="widthFix"
          class="result-image"
          @tap="onPreviewImage"
        />
        <view v-else class="image-loading">
          <text class="loading-text">图片加载中…</text>
        </view>
      </view>

      <!-- 基本信息 -->
      <view class="card">
        <view class="card-title">基本信息</view>
        <view class="info-row">
          <text class="label">文件名</text>
          <text class="value">{{ record.original_filename }}</text>
        </view>
        <view class="info-row">
          <text class="label">状态</text>
          <text :class="['status-text', `status-${record.status}`]">
            {{ statusLabel(record.status) }}
          </text>
        </view>
        <view class="info-row">
          <text class="label">风险等级</text>
          <text :class="['badge', `risk-${record.risk_level}`]">
            {{ riskLabel(record.risk_level) }}
          </text>
        </view>
        <view v-if="record.inference_ms" class="info-row">
          <text class="label">推理耗时</text>
          <text class="value">{{ record.inference_ms.toFixed(0) }} ms</text>
        </view>
        <view class="info-row">
          <text class="label">检测时间</text>
          <text class="value">{{ formatTime(record.created_at) }}</text>
        </view>
        <view class="info-row">
          <text class="label">说明</text>
          <text class="value">{{ record.message }}</text>
        </view>
      </view>

      <!-- 检测目标列表 -->
      <view class="card">
        <view class="card-title">
          检测目标 ({{ record.boxes?.length ?? 0 }})
        </view>
        <view v-if="record.boxes?.length" class="box-list">
          <view v-for="(box, i) in record.boxes" :key="i" class="box-row">
            <view class="box-index">{{ i + 1 }}</view>
            <view class="box-info">
              <text class="box-label">{{ box.label }}</text>
              <text class="box-pos">
                ({{ box.x.toFixed(0) }}, {{ box.y.toFixed(0) }})
                {{ box.width.toFixed(0) }}×{{ box.height.toFixed(0) }}
              </text>
            </view>
            <view class="box-conf-bar">
              <view class="conf-fill" :style="{ width: `${box.confidence * 100}%` }" />
            </view>
            <text class="box-conf">{{ (box.confidence * 100).toFixed(1) }}%</text>
          </view>
        </view>
        <view v-else class="no-boxes">
          <text>未检测到目标</text>
        </view>
      </view>

      <!-- 原始图 vs 标注图 对比 -->
      <view v-if="record.output_url && record.image_url" class="card">
        <view class="card-title">图片对比</view>
        <view class="compare">
          <view class="compare-item" @tap="previewOriginal">
            <image v-if="localImageUrl" :src="localImageUrl" mode="aspectFill" class="compare-img" />
            <text class="compare-label">原图</text>
          </view>
          <view class="compare-item" @tap="previewOutput">
            <image v-if="localOutputUrl" :src="localOutputUrl" mode="aspectFill" class="compare-img" />
            <text class="compare-label">标注图</text>
          </view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { fetchDetectionById, type DetectionRecord } from '@/api'

const record = ref<DetectionRecord | null>(null)
const loading = ref(true)
const localOutputUrl = ref('')
const localImageUrl = ref('')

onLoad(async (query) => {
  const id = Number(query?.id)
  if (!id) {
    uni.showToast({ title: '缺少记录ID', icon: 'none' })
    return
  }
  try {
    record.value = await fetchDetectionById(id)
    // 下载图片到本地路径，让 <image> 组件能正常显示
    await downloadImagesToRecord()
  } catch {
    uni.showToast({ title: '加载失败', icon: 'none' })
  } finally {
    loading.value = false
  }
})

/** 将远程图片下载到本地临时路径 */
async function downloadImagesToRecord() {
  if (!record.value) return
  const tasks: Promise<void>[] = []

  if (record.value.output_url) {
    tasks.push(
      downloadToLocal(record.value.output_url).then((p) => { localOutputUrl.value = p }).catch(() => {})
    )
  }
  if (record.value.image_url) {
    tasks.push(
      downloadToLocal(record.value.image_url).then((p) => { localImageUrl.value = p }).catch(() => {})
    )
  }
  if (tasks.length) await Promise.all(tasks)
}

/** 下载远程图片到本地 */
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

async function previewLocal(url: string) {
  try {
    uni.showLoading({ title: '加载中…' })
    const local = await downloadToLocal(url)
    uni.hideLoading()
    uni.previewImage({ urls: [local] })
  } catch {
    uni.hideLoading()
    uni.showToast({ title: '图片加载失败', icon: 'none' })
  }
}

function onPreviewImage() {
  // 优先用已下载的本地路径，避免重复下载
  const url = localOutputUrl.value || localImageUrl.value
  if (url) {
    uni.previewImage({ urls: [url] })
  } else if (record.value?.output_url) {
    previewLocal(record.value.output_url)
  }
}

function previewOriginal() {
  if (localImageUrl.value) {
    uni.previewImage({ urls: [localImageUrl.value] })
  } else if (record.value?.image_url) {
    previewLocal(record.value.image_url)
  }
}

function previewOutput() {
  if (localOutputUrl.value) {
    uni.previewImage({ urls: [localOutputUrl.value] })
  } else if (record.value?.output_url) {
    previewLocal(record.value.output_url)
  }
}

function statusLabel(status: string): string {
  const map: Record<string, string> = {
    completed: '已完成',
    pending_model: '等待模型',
    failed: '失败',
  }
  return map[status] ?? status
}

function riskLabel(level: string): string {
  const map: Record<string, string> = {
    none: '✅ 健康',
    attention: '⚠️ 需关注',
    danger: '🔴 严重',
  }
  return map[level] ?? '未知'
}

function formatTime(iso: string): string {
  try {
    const d = new Date(iso)
    const pad = (n: number) => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  } catch {
    return iso
  }
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f7fa;
  padding-bottom: env(safe-area-inset-bottom);
}

.loading {
  display: flex;
  justify-content: center;
  padding-top: 200rpx;
}
.loading-text { font-size: 28rpx; color: #999; }

.image-loading {
  background: #1a1a1a;
  min-height: 400rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.image-loading .loading-text {
  color: #aaa;
}

.content {
  display: flex;
  flex-direction: column;
}

.image-section {
  background: #000;
  display: flex;
  justify-content: center;
}
.result-image {
  width: 100%;
}

.card {
  margin: 20rpx;
  background: #fff;
  border-radius: 16rpx;
  padding: 30rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.05);
}
.card-title {
  font-size: 30rpx;
  font-weight: 600;
  color: #333;
  margin-bottom: 20rpx;
  padding-bottom: 16rpx;
  border-bottom: 1rpx solid #eee;
}

.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12rpx 0;
}
.label {
  font-size: 26rpx;
  color: #999;
  flex-shrink: 0;
}
.value {
  font-size: 26rpx;
  color: #333;
  text-align: right;
  flex: 1;
  margin-left: 20rpx;
}

.status-text {
  font-size: 26rpx;
}
.status-completed { color: #4caf50; }
.status-pending_model { color: #ff9800; }
.status-failed { color: #f44336; }

.badge {
  font-size: 24rpx;
  padding: 4rpx 12rpx;
  border-radius: 16rpx;
  color: #fff;
}
.risk-none { background: #4caf50; }
.risk-attention { background: #ff9800; }
.risk-danger { background: #f44336; }

.box-list {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}
.box-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.box-index {
  width: 48rpx;
  height: 48rpx;
  background: #e8f5e9;
  color: #2e7d32;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24rpx;
  font-weight: 600;
  flex-shrink: 0;
}
.box-info {
  flex: 1;
}
.box-label {
  font-size: 28rpx;
  font-weight: 500;
  color: #333;
}
.box-pos {
  font-size: 22rpx;
  color: #999;
  margin-top: 4rpx;
  display: block;
}
.box-conf-bar {
  width: 100rpx;
  height: 12rpx;
  background: #e0e0e0;
  border-radius: 6rpx;
  overflow: hidden;
}
.conf-fill {
  height: 100%;
  background: linear-gradient(90deg, #4caf50, #2e7d32);
  border-radius: 6rpx;
}
.box-conf {
  font-size: 24rpx;
  color: #666;
  width: 80rpx;
  text-align: right;
}

.no-boxes {
  text-align: center;
  padding: 30rpx;
  color: #999;
  font-size: 28rpx;
}

.compare {
  display: flex;
  gap: 20rpx;
}
.compare-item {
  flex: 1;
  text-align: center;
}
.compare-img {
  width: 100%;
  height: 240rpx;
  border-radius: 12rpx;
}
.compare-label {
  font-size: 24rpx;
  color: #666;
  margin-top: 8rpx;
}
</style>
