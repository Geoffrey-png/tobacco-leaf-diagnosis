import axios, { type AxiosError } from "axios";

export interface DetectionBox {
  label: string;
  confidence: number;
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface DetectionRecord {
  id: number;
  original_filename: string;
  stored_filename: string;
  content_type: string;
  image_url: string;
  output_url: string | null;
  status: "pending_model" | "completed" | "failed";
  message: string;
  risk_level: string;
  result_code: string;
  boxes: DetectionBox[];
  inference_ms: number | null;
  created_at: string;
  updated_at: string;
}

export interface DetectionList {
  items: DetectionRecord[];
  total: number;
}

export interface ModelInfo {
  loaded: boolean;
  status: string;
  model_name: string | null;
  classes: string[];
  message: string;
}

export const api = axios.create({
  baseURL: "/api",
  timeout: 30000,
});

// --- H-6: Unified error interceptor — extracts meaningful messages per scenario ---
api.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string }>) => {
    const augmented = error as AxiosError<{ detail?: string }> & {
      userMessage?: string;
    };

    if (error.response?.data?.detail) {
      augmented.userMessage = error.response.data.detail;
    } else if (error.code === "ECONNABORTED") {
      augmented.userMessage = "请求超时，请检查网络连接。";
    } else if (!error.response) {
      augmented.userMessage = "无法连接后端服务，请确认服务已启动。";
    } else if (error.response.status === 413) {
      augmented.userMessage = "文件大小超过限制（最大 20 MB）。";
    } else if (error.response.status === 400) {
      augmented.userMessage = error.response.data?.detail || "请求参数有误。";
    } else if (error.response.status >= 500) {
      augmented.userMessage = "服务器内部错误，请稍后重试。";
    } else {
      augmented.userMessage = "请求失败，请稍后重试。";
    }

    return Promise.reject(augmented);
  }
);

export async function fetchModelInfo(): Promise<ModelInfo> {
  const response = await api.get<ModelInfo>("/model/info");
  return response.data;
}

export async function fetchDetections(): Promise<DetectionList> {
  const response = await api.get<DetectionList>("/detections", {
    params: { limit: 50, offset: 0 },
  });
  return response.data;
}

export async function uploadDetection(file: File): Promise<DetectionRecord> {
  const form = new FormData();
  form.append("file", file);
  const response = await api.post<DetectionRecord>("/detect", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}
