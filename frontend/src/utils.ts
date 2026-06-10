import type { DetectionRecord } from "./api";

/** Human-readable status labels. */
export function statusText(status: DetectionRecord["status"]): string {
  const map: Record<string, string> = {
    pending_model: "待模型检测",
    completed: "已完成",
    failed: "失败",
  };
  return map[status] ?? status;
}

/** Element-Plus tag type for each detection status. */
export function statusTagType(
  status: DetectionRecord["status"],
): "success" | "danger" | "warning" | "info" {
  if (status === "completed") return "success";
  if (status === "failed") return "danger";
  if (status === "pending_model") return "warning";
  return "info";
}

/** Safe ISO → locale string conversion. */
export function formatTime(value: string | null | undefined): string {
  if (!value) return "-";
  try {
    const date = new Date(value);
    if (isNaN(date.getTime())) return value;
    return date.toLocaleString("zh-CN", { hour12: false });
  } catch {
    return value;
  }
}
