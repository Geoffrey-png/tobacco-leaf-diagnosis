<template>
  <el-drawer
    :model-value="visible"
    @update:model-value="(v: boolean) => $emit('close')"
    title="检测详情"
    size="540px"
  >
    <template v-if="record">
      <div class="detail-stack">
        <el-image
          class="detail-image"
          :src="detailImageUrl"
          fit="contain"
          :preview-src-list="[detailImageUrl]"
        />

        <!-- Key Stats -->
        <div class="detail-stats">
          <div class="detail-stat">
            <span class="detail-stat-label">状态</span>
            <el-tag :type="statusTagType(record.status)" effect="dark" round>{{ statusText(record.status) }}</el-tag>
          </div>
          <div class="detail-stat">
            <span class="detail-stat-label">风险</span>
            <el-tag v-if="record.risk_level" :type="riskTag(record.risk_level)" effect="dark" round>{{ record.risk_level }}</el-tag>
            <span v-else>-</span>
          </div>
          <div class="detail-stat">
            <span class="detail-stat-label">耗时</span>
            <span class="detail-stat-value">{{ record.inference_ms != null ? `${record.inference_ms} ms` : '-' }}</span>
          </div>
        </div>

        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="图片">{{ record.original_filename }}</el-descriptions-item>
          <el-descriptions-item label="结果代码">{{ record.result_code }}</el-descriptions-item>
          <el-descriptions-item label="说明">{{ record.message }}</el-descriptions-item>
        </el-descriptions>

        <div class="boxes-head">
          <strong>检测框</strong>
          <span>{{ record.boxes.length ? `${record.boxes.length} 个检测框` : '暂无检测框' }}</span>
        </div>
        <el-table :data="record.boxes" empty-text="暂无检测框" size="small">
          <el-table-column prop="label" label="类别" min-width="100" />
          <el-table-column label="置信度" width="80" align="center">
            <template #default="{ row }">
              <el-progress
                :percentage="Math.round(row.confidence * 100)"
                :stroke-width="6"
                :color="confidenceColor(row.confidence)"
                style="width: 70px"
              />
            </template>
          </el-table-column>
          <el-table-column prop="width" label="W" width="60" align="center" />
          <el-table-column prop="height" label="H" width="60" align="center" />
        </el-table>
      </div>
    </template>
  </el-drawer>
</template>

<script setup lang="ts">
import { computed } from "vue";
import type { DetectionRecord } from "../api";
import { statusText, statusTagType } from "../utils";

const props = defineProps<{
  visible: boolean;
  record: DetectionRecord | null;
}>();

defineEmits<{ close: [] }>();

const detailImageUrl = computed(() => {
  if (!props.record) return "";
  return props.record.output_url || props.record.image_url;
});

function riskTag(level: string) {
  if (level === "high") return "danger";
  if (level === "attention") return "warning";
  return "info";
}

function confidenceColor(conf: number) {
  if (conf >= 0.7) return "#43a047";
  if (conf >= 0.4) return "#f9a825";
  return "#e53935";
}
</script>

<style scoped>
.detail-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.detail-stat {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px;
  border-radius: 8px;
  background: #f6f9f6;
  border: 1px solid var(--line);
}

.detail-stat-label {
  font-size: 12px;
  color: var(--muted);
}

.detail-stat-value {
  font-size: 15px;
  font-weight: 700;
}

@media (max-width: 480px) {
  .detail-stats {
    grid-template-columns: 1fr 1fr;
  }
}
</style>