<template>
  <div class="app-shell">
    <!-- Mobile sidebar toggle -->
    <button class="sidebar-toggle" @click="sidebarOpen = !sidebarOpen">
      <el-icon><component :is="sidebarOpen ? Close : Menu" /></el-icon>
      {{ sidebarOpen ? '收起面板' : '检测面板' }}
    </button>

    <aside class="sidebar" :class="{ 'sidebar--open': sidebarOpen }">
      <UploadPanel
        :model-info="modelInfo"
        :uploading="uploading"
        :selected-file="selectedFile"
        @file-change="onFileChange"
        @submit="submitDetection"
      />
    </aside>

    <main class="workspace">
      <PreviewPanel
        :preview-url="previewUrl"
        :file-name="selectedFile?.name ?? null"
        :last-record="lastRecord"
      />

      <HistoryPanel
        :records="records"
        :total="total"
        @refresh="loadDetections"
        @view-detail="openDetail"
      />
    </main>

    <DetectionDetail
      :visible="detailVisible"
      :record="selectedDetail"
      @close="detailVisible = false"
    />
  </div>
</template>

<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import { Close, Menu } from "@element-plus/icons-vue";
import UploadPanel from "./components/UploadPanel.vue";
import PreviewPanel from "./components/PreviewPanel.vue";
import HistoryPanel from "./components/HistoryPanel.vue";
import DetectionDetail from "./components/DetectionDetail.vue";
import {
  fetchDetections,
  fetchModelInfo,
  uploadDetection,
  type DetectionRecord,
  type ModelInfo,
} from "./api";

// --- Mobile sidebar state ---
const sidebarOpen = ref(false);

// Close sidebar on mobile after successful detection
watch(side => {
  // noop — just to register the ref
}, { flush: 'sync' });

// --- State ---
const selectedFile = ref<File | null>(null);
const previewUrl = ref("");
const uploading = ref(false);
const records = ref<DetectionRecord[]>([]);
const total = ref(0);
const lastRecord = ref<DetectionRecord | null>(null);
const detailVisible = ref(false);
const selectedDetail = ref<DetectionRecord | null>(null);
const modelInfo = ref<ModelInfo>({
  loaded: false,
  status: "loading",
  model_name: null,
  classes: [],
  message: "正在读取模型状态…",
});

// --- Handlers ---
function onFileChange(raw: File) {
  selectedFile.value = raw;
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value);
  previewUrl.value = URL.createObjectURL(raw);
  lastRecord.value = null;
  // Auto-close sidebar on mobile after selecting file
  sidebarOpen.value = false;
}

async function submitDetection() {
  if (!selectedFile.value) return;
  uploading.value = true;
  try {
    const record = await uploadDetection(selectedFile.value);
    lastRecord.value = record;
    ElMessage.success({
      message: `检测完成 — 发现 ${record.boxes?.length ?? 0} 个目标`,
      duration: 3000,
    });
    await loadDetections();
    // Auto-close sidebar on mobile after detection
    sidebarOpen.value = false;
  } catch (error: any) {
    ElMessage.error(error.userMessage || "检测失败，请确认后端服务已启动且文件格式正确。");
  } finally {
    uploading.value = false;
  }
}

async function loadModelInfo() {
  try {
    modelInfo.value = await fetchModelInfo();
  } catch {
    console.error("Failed to fetch model info");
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
    console.error("Failed to load detections");
    records.value = [];
    total.value = 0;
  }
}

function openDetail(record: DetectionRecord) {
  selectedDetail.value = record;
  detailVisible.value = true;
}

// --- Lifecycle ---
onMounted(async () => {
  await Promise.all([loadModelInfo(), loadDetections()]);
});

onBeforeUnmount(() => {
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value);
    previewUrl.value = "";
  }
});
</script>

<style scoped>
/* Mobile sidebar toggle button */
.sidebar-toggle {
  display: none; /* hidden on desktop, shown on mobile via styles.css */
  position: fixed;
  top: 12px;
  left: 12px;
  z-index: 1000;
  padding: 8px 14px;
  border: none;
  border-radius: 8px;
  background: var(--green);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
  align-items: center;
  gap: 6px;
  box-shadow: 0 4px 12px rgba(46,139,87,.3);
  transition: all .25s ease;
}

.sidebar-toggle:hover {
  background: var(--green-dk);
}

@media (max-width: 768px) {
  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100vh;
    z-index: 900;
    transform: translateX(-100%);
    transition: transform .3s cubic-bezier(.4,0,.2,1);
    overflow-y: auto;
  }

  .sidebar--open {
    transform: translateX(0);
  }
}
</style>