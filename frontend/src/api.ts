import axios from "axios";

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
