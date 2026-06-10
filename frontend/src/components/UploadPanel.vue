<template>
  <div class="brand">
    <span class="brand-icon">
      <el-icon><DataAnalysis /></el-icon>
    </span>
    <div>
      <h1>烟叶病虫害检测</h1>
      <p>AI 视觉识别管理台</p>
    </div>
  </div>

  <el-alert
    :title="modelInfo.loaded ? '模型就绪' : '模型未加载'"
    :description="modelInfo.message || '正在读取模型状态…'"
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
      <div class="upload-tip">支持 jpg / png / webp / bmp，上传后自动执行病虫害检测</div>
    </template>
  </el-upload>

  <el-button
    class="detect-button"
    type="primary"
    size="large"
    :loading="uploading"
    :disabled="!selectedFile"
    @click="$emit('submit')"
  >
    {{ uploading ? '正在检测…' : '开始检测' }}
  </el-button>

  <div v-if="modelInfo.loaded && modelInfo.classes.length" class="model-classes">
    <div class="classes-label">可识别病虫害</div>
    <div class="classes-grid">
      <el-tag
        v-for="cls in modelInfo.classes"
        :key="cls"
        size="small"
        type="info"
        effect="plain"
      >
        {{ cls }}
      </el-tag>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { UploadFile } from "element-plus";
import { DataAnalysis, UploadFilled } from "@element-plus/icons-vue";
import type { ModelInfo } from "../api";

defineProps<{
  modelInfo: ModelInfo;
  uploading: boolean;
  selectedFile: File | null;
}>();

const emit = defineEmits<{
  fileChange: [raw: File];
  submit: [];
}>();

function handleFileChange(uploadFile: UploadFile) {
  const raw = uploadFile.raw;
  if (!raw) return;
  emit("fileChange", raw);
}
</script>

<style scoped>
.model-classes {
  margin-top: 4px;
}

.classes-label {
  font-size: 12px;
  color: #a0b8a8;
  margin-bottom: 8px;
}

.classes-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.classes-grid .el-tag {
  font-size: 11px;
  border-radius: 4px;
}
</style>