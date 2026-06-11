/** 检测框结果 */
export interface DetectionBox {
  label: string
  confidence: number
  x: number
  y: number
  width: number
  height: number
}

/** 检测记录 */
export interface DetectionRecord {
  id: number
  original_filename: string
  stored_filename: string
  content_type: string
  image_url: string
  output_url: string | null
  status: 'pending_model' | 'completed' | 'failed'
  message: string
  risk_level: string
  result_code: string
  boxes: DetectionBox[]
  inference_ms: number | null
  created_at: string
  updated_at: string
}

/** 检测列表 */
export interface DetectionList {
  items: DetectionRecord[]
  total: number
}

/** 模型信息 */
export interface ModelInfo {
  loaded: boolean
  status: string
  model_name: string | null
  classes: string[]
  message: string
}
