import { ref } from "vue";
import type { DetectionBox } from "../api";

/** Per-class bounding-box colours (consistent palette for the 15 tobacco classes). */
const CLASS_COLORS: Record<string, string> = {
  "Black Spot": "#E53935",
  "Early Blight": "#FB8C00",
  Healthy: "#43A047",
  "Late Blight": "#8E24AA",
  "Leaf Miner": "#1E88E5",
  "Leaf Mold": "#00ACC1",
  "Leaf Spot": "#FFB300",
  "Mosaic Virus": "#3949AB",
  "Powdery Mildew": "#D81B60",
  Septoria_Blight: "#00897B",
  "Spider Mites": "#F4511E",
  "Tobacco leaf curl disease -TLCD-": "#6D4C41",
  "Tobacco mosaic virus -TMV-": "#5E35B1",
  "Yellow Leaf Curl Virus": "#FDD835",
  "brown sport": "#795548",
};

const DEFAULT_COLOR = "#FF9800";

function pickColor(label: string): string {
  return CLASS_COLORS[label] ?? DEFAULT_COLOR;
}

export function useDetectionCanvas() {
  const canvasRef = ref<HTMLCanvasElement | null>(null);

  /** Draw detection boxes overlaid on the <img> element. */
  function drawBoxes(imageEl: HTMLImageElement, boxes: DetectionBox[]) {
    const canvas = canvasRef.value;
    if (!canvas || !imageEl.complete) return;

    const naturalW = imageEl.naturalWidth || 640;
    const naturalH = imageEl.naturalHeight || 640;

    // Get the rendered position & size of the image within its container
    const rect = imageEl.getBoundingClientRect();
    const displayW = rect.width;
    const displayH = rect.height;

    if (displayW === 0 || displayH === 0) return;

    // Offset: the image may not fill the entire container (object-fit: contain)
    const containerRect = imageEl.parentElement?.getBoundingClientRect();
    const offsetX = containerRect ? rect.left - containerRect.left : 0;
    const offsetY = containerRect ? rect.top - containerRect.top : 0;

    const scaleX = displayW / naturalW;
    const scaleY = displayH / naturalH;

    // Set canvas to match the container size (not just the image)
    const containerW = containerRect?.width ?? displayW;
    const containerH = containerRect?.height ?? displayH;

    canvas.width = containerW;
    canvas.height = containerH;
    canvas.style.width = `${containerW}px`;
    canvas.style.height = `${containerH}px`;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.clearRect(0, 0, containerW, containerH);

    for (const box of boxes) {
      const x = offsetX + box.x * scaleX;
      const y = offsetY + box.y * scaleY;
      const w = Math.max(box.width * scaleX, 2);
      const h = Math.max(box.height * scaleY, 2);
      const color = pickColor(box.label);

      // Semi-transparent fill
      ctx.fillStyle = color + "18";
      ctx.fillRect(x, y, w, h);

      // Solid border with rounded corners
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, 4);
      ctx.stroke();

      // Label pill
      const conf = Math.round(box.confidence * 100);
      const label = `${box.label} ${conf}%`;
      ctx.font = "bold 13px 'Microsoft YaHei', 'PingFang SC', sans-serif";
      const textMetrics = ctx.measureText(label);
      const textW = textMetrics.width + 12;
      const textH = 22;
      const labelY = y - textH - 4 > 0 ? y - textH - 4 : y + 4;

      // Pill background
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.roundRect(x, labelY, textW, textH, 4);
      ctx.fill();

      // Label text
      ctx.fillStyle = "#ffffff";
      ctx.textBaseline = "middle";
      ctx.fillText(label, x + 6, labelY + textH / 2);
    }
  }

  /** Clear all drawings. */
  function clear() {
    const canvas = canvasRef.value;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  return { canvasRef, drawBoxes, clear };
}