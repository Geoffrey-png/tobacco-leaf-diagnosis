<template>
  <section class="preview-panel">
    <div class="panel-head">
      <div>
        <h2>检测工作台</h2>
        <p>{{ fileName || '请选择一张烟叶图片' }}</p>
      </div>
      <el-tag :type="statusTagType(lastRecord?.status || 'pending_model')" effect="dark" round>
        {{ lastRecord ? statusText(lastRecord.status) : '等待上传' }}
      </el-tag>
    </div>

    <!-- Stat Badges -->
    <div v-if="lastRecord" class="stat-row">
      <div class="stat-badge">
        <span class="stat-badge-icon">
          <el-icon><DataAnalysis /></el-icon>
        </span>
        <div>
          <div class="stat-badge-value">{{ lastRecord.boxes?.length ?? 0 }}</div>
          <div class="stat-badge-label">检测框</div>
        </div>
      </div>
      <div class="stat-badge">
        <span class="stat-badge-icon">
          <el-icon><Timer /></el-icon>
        </span>
        <div>
          <div class="stat-badge-value">
            {{ lastRecord.inference_ms != null ? `${lastRecord.inference_ms}` : '-' }}
          </div>
          <div class="stat-badge-label">推理(ms)</div>
        </div>
      </div>
      <div class="stat-badge">
        <span class="stat-badge-icon">
          <el-icon><Warning /></el-icon>
        </span>
        <div>
          <div class="stat-badge-value">
            <el-tag v-if="lastRecord.risk_level" :type="riskTag(lastRecord.risk_level)" size="small" effect="dark">
              {{ riskLabel(lastRecord.risk_level) }}
            </el-tag>
            <span v-else>-</span>
          </div>
          <div class="stat-badge-label">风险等级</div>
        </div>
      </div>
    </div>

    <!-- Preview Stage -->
    <div class="preview-stage">
      <img
        v-if="previewUrl"
        ref="imageRef"
        :src="previewUrl"
        alt="待检测烟叶图片"
        @load="onImageLoad"
      />
      <canvas ref="canvasRef" class="detection-overlay" />
      <div v-if="!previewUrl" class="empty-state">
        <el-icon><Picture /></el-icon>
        <strong>暂无图片</strong>
        <span>请在左侧上传一张烟叶照片</span>
      </div>
    </div>

    <!-- Result Strip (only visible when there's a record) -->
    <div v-if="lastRecord" class="result-strip">
      <el-descriptions :column="2" border size="small">
        <el-descriptions-item label="结果代码">
          {{ lastRecord.result_code || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="说明" :span="2">
          {{ lastRecord.message || '-' }}
        </el-descriptions-item>
      </el-descriptions>
    </div>
  </section>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from "vue";
import { DataAnalysis, Picture, Timer, Warning } from "@element-plus/icons-vue";
import type { DetectionRecord } from "../api";
import { useDetectionCanvas } from "../composables/useDetectionCanvas";
import { statusText, statusTagType } from "../utils";

const props = defineProps<{
  previewUrl: string;
  fileName: string | null;
  lastRecord: DetectionRecord | null;
}>();

const { canvasRef, drawBoxes, clear } = useDetectionCanvas();
const imageRef = ref<HTMLImageElement | null>(null);

function onImageLoad() {
  nextTick(redraw);
}

function redraw() {
  const img = imageRef.value;
  if (!img) return;
  const boxes = props.lastRecord?.boxes ?? [];
  if (boxes.length > 0) {
    drawBoxes(img, boxes);
  } else {
    clear();
  }
}

function riskTag(level: string) {
  if (level === "high") return "danger";
  if (level === "attention") return "warning";
  return "info";
}

function riskLabel(level: string) {
  if (level === "high") return "高风险";
  if (level === "attention") return "需关注";
  if (level === "low") return "低风险";
  return level;
}

watch(
  () => props.lastRecord,
  () => { nextTick(redraw); },
  { deep: true },
);
</script>

<style scoped>
/* Override canvas positioning to align with actual image bounds */
.preview-stage {
  position: relative;
}

.detection-overlay {
  position: absolute;
}
</style>