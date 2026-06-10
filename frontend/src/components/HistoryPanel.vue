<template>
  <section class="history-panel">
    <div class="panel-head">
      <div>
        <h2>检测历史</h2>
        <p>共 {{ total }} 条记录</p>
      </div>
      <el-button :icon="Refresh" size="small" round @click="$emit('refresh')">
        刷新
      </el-button>
    </div>

    <!-- Desktop: Table View -->
    <div class="history-table-wrapper">
      <el-table :data="records" stripe height="320" v-loading="loading" size="small">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="original_filename" label="图片" min-width="140" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTagType(row.status)" size="small" effect="dark" round>
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="风险" width="90">
          <template #default="{ row }">
            <el-tag
              v-if="row.risk_level"
              :type="riskTag(row.risk_level)"
              size="small"
              effect="plain"
              round
            >
              {{ row.risk_level }}
            </el-tag>
            <span v-else style="color:var(--muted)">-</span>
          </template>
        </el-table-column>
        <el-table-column label="框数" width="70" align="center">
          <template #default="{ row }">
            {{ row.boxes?.length ?? 0 }}
          </template>
        </el-table-column>
        <el-table-column label="时间" width="160">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="70" fixed="right" align="center">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="$emit('viewDetail', row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Mobile: Card View -->
    <div class="history-cards" v-loading="loading">
      <div
        v-for="row in records"
        :key="row.id"
        class="history-card"
        @click="$emit('viewDetail', row)"
      >
        <div class="history-card-top">
          <span class="history-card-name">{{ row.original_filename }}</span>
          <el-tag :type="statusTagType(row.status)" size="small" effect="dark" round>
            {{ statusText(row.status) }}
          </el-tag>
        </div>
        <div class="history-card-bottom">
          <span>{{ row.boxes?.length ?? 0 }} 个检测框 · {{ riskTag(row.risk_level) === 'danger' ? '高风险' : riskTag(row.risk_level) === 'warning' ? '需关注' : '低风险' }}</span>
          <span>{{ formatTime(row.created_at) }}</span>
        </div>
      </div>
      <div v-if="records.length === 0 && !loading" class="empty-state">
        <el-icon><Document /></el-icon>
        <strong>暂无记录</strong>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { Document, Refresh } from "@element-plus/icons-vue";
import type { DetectionRecord } from "../api";
import { formatTime, statusTagType, statusText } from "../utils";

defineProps<{
  records: DetectionRecord[];
  total: number;
  loading?: boolean;
}>();

defineEmits<{
  refresh: [];
  viewDetail: [record: DetectionRecord];
}>();

function riskTag(level: string) {
  if (level === "high") return "danger";
  if (level === "attention") return "warning";
  return "info";
}
</script>