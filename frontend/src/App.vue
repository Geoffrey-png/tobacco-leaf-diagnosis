<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="brand-icon">
          <el-icon><DataAnalysis /></el-icon>
        </span>
        <div>
          <h1>烟叶病虫害检测系统</h1>
          <p>本地检测管理台</p>
        </div>
      </div>

      <el-alert
        :title="modelInfo.loaded ? '模型已加载' : '模型未加载'"
        :description="modelInfo.message || '正在读取模型状态。'"
        :type="modelInfo.loaded ? 'success' : 'warning'"
        :closable="false"
        show-icon
      />

      <el-upload
        class="upload-box"
        drag
        :auto-upload="false"
        :show-file-list="false"
        accept="image/jpeg,image/png,image/webp,image/bmp"
        :on-change="handleFileChange"
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="upload-text">拖入或选择烟叶图片</div>
        <template #tip>
          <div class="upload-tip">支持 jpg、png、webp、bmp，首版只保存记录，不做假检测。</div>
        </template>
      </el-upload>

      <el-button
        class="detect-button"
        type="primary"
        size="large"
        :loading="uploading"
        :disabled="!selectedFile"
        @click="submitDetection"
      >
        上传并创建检测记录
      </el-button>
    </aside>

    <main class="workspace">
      <section class="preview-panel">
        <div class="panel-head">
          <div>
            <h2>检测工作台</h2>
            <p>{{ selectedFile ? selectedFile.name : "请选择一张烟叶图片" }}</p>
          </div>
          <el-tag :type="lastRecord ? statusTagType(lastRecord.status) : 'info'">
            {{ lastRecord ? statusText(lastRecord.status) : "等待上传" }}
          </el-tag>
        </div>

        <div class="preview-stage">
          <img v-if="previewUrl" :src="previewUrl" alt="待检测烟叶图片" />
          <div v-else class="empty-state">
            <el-icon><Picture /></el-icon>
            <strong>暂无图片</strong>
          </div>
        </div>

        <div class="result-strip">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="检测状态">
              {{ lastRecord ? statusText(lastRecord.status) : "未创建记录" }}
            </el-descriptions-item>
            <el-descriptions-item label="结果代码">
              {{ lastRecord?.result_code || "-" }}
            </el-descriptions-item>
            <el-descriptions-item label="风险等级">
              {{ lastRecord?.risk_level || "-" }}
            </el-descriptions-item>
            <el-descriptions-item label="检测框数量">
              {{ lastRecord?.boxes.length ?? 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="说明" :span="2">
              {{ lastRecord?.message || "模型训练完成后，这里会展示真实检测结果。" }}
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </section>

      <section class="history-panel">
        <div class="panel-head">
          <div>
            <h2>检测历史</h2>
            <p>共 {{ total }} 条记录</p>
          </div>
          <el-button :icon="Refresh" @click="loadDetections">刷新</el-button>
        </div>

        <el-table :data="records" stripe height="360">
          <el-table-column prop="id" label="ID" width="76" />
          <el-table-column prop="original_filename" label="图片" min-width="180" />
          <el-table-column label="状态" width="130">
            <template #default="{ row }">
              <el-tag :type="statusTagType(row.status)">{{ statusText(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="result_code" label="结果代码" width="160" />
          <el-table-column prop="message" label="说明" min-width="260" />
          <el-table-column label="时间" width="190">
            <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="操作" width="110" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openDetail(row)">详情</el-button>
            </template>
          </el-table-column>
        </el-table>
      </section>
    </main>

    <el-drawer v-model="detailVisible" title="检测详情" size="520px">
      <template v-if="selectedDetail">
        <div class="detail-stack">
          <el-image
            class="detail-image"
            :src="detailImageUrl"
            fit="contain"
            :preview-src-list="[detailImageUrl]"
          />
          <el-descriptions :column="1" border>
            <el-descriptions-item label="图片">{{ selectedDetail.original_filename }}</el-descriptions-item>
            <el-descriptions-item label="状态">{{ statusText(selectedDetail.status) }}</el-descriptions-item>
            <el-descriptions-item label="结果代码">{{ selectedDetail.result_code }}</el-descriptions-item>
            <el-descriptions-item label="说明">{{ selectedDetail.message }}</el-descriptions-item>
          </el-descriptions>

          <div class="boxes-head">
            <strong>检测框</strong>
            <span>真实模型接入后自动填充</span>
          </div>
          <el-table :data="selectedDetail.boxes" empty-text="暂无检测框">
            <el-table-column prop="label" label="类别" />
            <el-table-column label="置信度" width="100">
              <template #default="{ row }">{{ Math.round(row.confidence * 100) }}%</template>
            </el-table-column>
            <el-table-column prop="x" label="X" width="80" />
            <el-table-column prop="y" label="Y" width="80" />
          </el-table>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { ElMessage, type UploadFile } from "element-plus";
import { DataAnalysis, Picture, Refresh, UploadFilled } from "@element-plus/icons-vue";
import {
  fetchDetections,
  fetchModelInfo,
  uploadDetection,
  type DetectionRecord,
  type ModelInfo,
} from "./api";

const selectedFile = ref<File | null>(null);
const previewUrl = ref("");
const uploading = ref(false);
const records = ref<DetectionRecord[]>([]);
const total = ref(0);
const lastRecord = ref<DetectionRecord | null>(null);
const detailVisible = ref(false);
const selectedDetail = ref<DetectionRecord | null>(null);
const detailImageUrl = computed(() => {
  if (!selectedDetail.value) return "";
  return selectedDetail.value.output_url || selectedDetail.value.image_url;
});
const modelInfo = ref<ModelInfo>({
  loaded: false,
  status: "loading",
  model_name: null,
  classes: [],
  message: "正在读取模型状态。",
});

function handleFileChange(uploadFile: UploadFile) {
  const raw = uploadFile.raw;
  if (!raw) return;
  selectedFile.value = raw;
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
  previewUrl.value = URL.createObjectURL(raw);
  lastRecord.value = null;
}

async function submitDetection() {
  if (!selectedFile.value) return;
  uploading.value = true;
  try {
    const record = await uploadDetection(selectedFile.value);
    lastRecord.value = record;
    ElMessage.success("检测记录已创建");
    await loadDetections();
  } catch (error) {
    ElMessage.error("上传失败，请确认后端服务已启动且文件格式正确。");
  } finally {
    uploading.value = false;
  }
}

async function loadModelInfo() {
  try {
    modelInfo.value = await fetchModelInfo();
  } catch {
    modelInfo.value = {
      loaded: false,
      status: "api_unavailable",
      model_name: null,
      classes: [],
      message: "后端服务不可用，请先启动 FastAPI。",
    };
  }
}

async function loadDetections() {
  try {
    const data = await fetchDetections();
    records.value = data.items;
    total.value = data.total;
  } catch {
    records.value = [];
    total.value = 0;
  }
}

function statusText(status: DetectionRecord["status"]) {
  const map = {
    pending_model: "待模型检测",
    completed: "已完成",
    failed: "失败",
  };
  return map[status];
}

function statusTagType(status: DetectionRecord["status"]) {
  if (status === "completed") return "success";
  if (status === "failed") return "danger";
  return "warning";
}

function formatTime(value: string) {
  return new Date(value).toLocaleString("zh-CN", { hour12: false });
}

function openDetail(record: DetectionRecord) {
  selectedDetail.value = record;
  detailVisible.value = true;
}

onMounted(async () => {
  await Promise.all([loadModelInfo(), loadDetections()]);
});
</script>
