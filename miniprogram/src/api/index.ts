import type { DetectionList, DetectionRecord, ModelInfo } from '@/types'

// ---- 配置 ----
// 真机调试 / 局域网模式：使用电脑局域网 IP
// 生产环境替换为 HTTPS 域名
const BASE_URL = 'http://10.3.49.34:8000/api'
const SERVER_ORIGIN = BASE_URL.replace(/\/api\/?$/, '') // http://10.3.49.34:8000

// ---- URL 规范化：将相对路径补全为完整 URL ----
function fixUrl(url: string | null): string | null {
  if (!url) return url
  if (url.startsWith('http://') || url.startsWith('https://')) return url
  return `${SERVER_ORIGIN}${url}`
}
function normalizeRecord(r: DetectionRecord): DetectionRecord {
  r.image_url = fixUrl(r.image_url)!
  r.output_url = fixUrl(r.output_url)
  return r
}

// ---- 通用请求封装 ----
function request<T>(options: {
  url: string
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  data?: any
  header?: Record<string, string>
}): Promise<T> {
  return new Promise((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method ?? 'GET',
      data: options.data,
      header: {
        'Content-Type': 'application/json',
        ...options.header,
      },
      timeout: 30000,
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(res.data as T)
        } else {
          const detail = (res.data as any)?.detail ?? '请求失败'
          uni.showToast({ title: detail, icon: 'none', duration: 2500 })
          reject(new Error(detail))
        }
      },
      fail: (err) => {
        uni.showToast({ title: '网络连接失败，请检查网络', icon: 'none' })
        reject(err)
      },
    })
  })
}

// ---- 文件上传封装 ----
export function uploadDetection(filePath: string): Promise<DetectionRecord> {
  return new Promise((resolve, reject) => {
    uni.showLoading({ title: '检测中…', mask: true })
    const uploadTask = uni.uploadFile({
      url: `${BASE_URL}/detect`,
      filePath,
      name: 'file',
      timeout: 60000,
      success: (res) => {
        uni.hideLoading()
        if (res.statusCode === 201 || res.statusCode === 200) {
          try {
            const data = normalizeRecord(JSON.parse(res.data) as DetectionRecord)
            resolve(data)
          } catch {
            uni.showToast({ title: '解析检测结果失败', icon: 'none' })
            reject(new Error('JSON parse error'))
          }
        } else {
          let msg = '检测失败'
          try {
            msg = JSON.parse(res.data)?.detail ?? msg
          } catch { /* ignore */ }
          uni.showToast({ title: msg, icon: 'none', duration: 2500 })
          reject(new Error(msg))
        }
      },
      fail: (err) => {
        uni.hideLoading()
        uni.showToast({ title: '上传失败，请检查网络', icon: 'none' })
        reject(err)
      },
    })
    // 可选：监听上传进度
    uploadTask.onProgressUpdate?.((progress) => {
      if (progress.progress < 100) {
        uni.showLoading({ title: `上传 ${progress.progress}%`, mask: true })
      }
    })
  })
}

// ---- 业务 API ----
export function fetchModelInfo(): Promise<ModelInfo> {
  return request<ModelInfo>({ url: '/model/info' })
}

export function fetchDetections(limit = 50, offset = 0): Promise<DetectionList> {
  return request<DetectionList>({
    url: `/detections?limit=${limit}&offset=${offset}`,
  }).then((data) => {
    data.items = data.items.map(normalizeRecord)
    return data
  })
}

export function fetchDetectionById(id: number): Promise<DetectionRecord> {
  return request<DetectionRecord>({ url: `/detections/${id}` }).then(normalizeRecord)
}
