<template>
  <view class="page">
    <!-- 列表 -->
    <view v-if="records.length" class="list">
      <view
        v-for="item in records"
        :key="item.id"
        class="card"
        @tap="goDetail(item.id)"
      >
        <image
          v-if="thumbMap[item.id]"
          :src="thumbMap[item.id]"
          mode="aspectFill"
          class="thumb"
        />
        <view v-else class="thumb-placeholder">
          <text class="placeholder-text">…</text>
        </view>
        <view class="info">
          <view class="info-top">
            <text class="filename">{{ item.original_filename }}</text>
            <text :class="['badge', `risk-${item.risk_level}`]">
              {{ riskLabel(item.risk_level) }}
            </text>
          </view>
          <text class="meta">
            {{ item.boxes?.length ?? 0 }} 个目标 · {{ formatTime(item.created_at) }}
          </text>
          <text class="status-msg">{{ item.message }}</text>
        </view>
        <text class="arrow">›</text>
      </view>
    </view>

    <!-- 空状态 -->
    <view v-else-if="!loading" class="empty">
      <text class="empty-icon">📋</text>
      <text class="empty-text">暂无检测记录</text>
      <text class="empty-sub">完成一次检测后将自动保存到这里</text>
    </view>

    <!-- 加载态 -->
    <view v-if="loading" class="loading">
      <text class="loading-text">加载中…</text>
    </view>
  </view>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { fetchDetections, type DetectionRecord } from '@/api'

const records = ref<DetectionRecord[]>([])
const loading = ref(false)
const thumbMap = ref<Record<number, string>>({})

async function loadData() {
  loading.value = true
  try {
    const data = await fetchDetections(50, 0)
    records.value = data.items
    // 并行下载所有缩略图到本地
    await downloadThumbs(data.items)
  } catch {
    // api 层已 toast
  } finally {
    loading.value = false
  }
}

/** 批量下载缩略图到本地临时路径 */
async function downloadThumbs(items: DetectionRecord[]) {
  const promises = items.map((item) => {
    const url = item.output_url || item.image_url
    if (!url) return Promise.resolve()
    return new Promise<void>((resolve) => {
      uni.downloadFile({
        url,
        success: (res) => {
          if (res.statusCode === 200) {
            thumbMap.value[item.id] = res.tempFilePath
          }
          resolve()
        },
        fail: () => resolve(),
      })
    })
  })
  await Promise.all(promises)
}

/** 下拉刷新 */
onPullDownRefresh(async () => {
  await loadData()
  uni.stopPullDownRefresh()
})

/** 每次页面显示时刷新 */
onShow(() => {
  loadData()
})

function goDetail(id: number) {
  uni.navigateTo({ url: `/pages/detail/detail?id=${id}` })
}

function riskLabel(level: string): string {
  const map: Record<string, string> = {
    none: '健康',
    attention: '需关注',
    danger: '严重',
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
  padding: 20rpx;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}

.card {
  display: flex;
  align-items: center;
  background: #fff;
  border-radius: 16rpx;
  padding: 20rpx;
  box-shadow: 0 2rpx 12rpx rgba(0, 0, 0, 0.05);
}

.thumb {
  width: 140rpx;
  height: 140rpx;
  border-radius: 12rpx;
  flex-shrink: 0;
}

.thumb-placeholder {
  width: 140rpx;
  height: 140rpx;
  border-radius: 12rpx;
  flex-shrink: 0;
  background: #eee;
  display: flex;
  align-items: center;
  justify-content: center;
}
.placeholder-text {
  font-size: 48rpx;
  color: #ccc;
}

.info {
  flex: 1;
  margin-left: 24rpx;
  overflow: hidden;
}

.info-top {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-bottom: 8rpx;
}

.filename {
  font-size: 28rpx;
  font-weight: 500;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.badge {
  font-size: 22rpx;
  padding: 4rpx 12rpx;
  border-radius: 16rpx;
  color: #fff;
  flex-shrink: 0;
}
.risk-none { background: #4caf50; }
.risk-attention { background: #ff9800; }
.risk-danger { background: #f44336; }

.meta {
  font-size: 24rpx;
  color: #999;
  margin-bottom: 4rpx;
}

.status-msg {
  font-size: 24rpx;
  color: #666;
}

.arrow {
  font-size: 36rpx;
  color: #ccc;
  margin-left: 12rpx;
}

.empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding-top: 200rpx;
  gap: 16rpx;
}
.empty-icon { font-size: 80rpx; }
.empty-text { font-size: 32rpx; color: #666; }
.empty-sub { font-size: 26rpx; color: #999; }

.loading {
  text-align: center;
  padding: 40rpx;
}
.loading-text {
  font-size: 26rpx;
  color: #999;
}
</style>
