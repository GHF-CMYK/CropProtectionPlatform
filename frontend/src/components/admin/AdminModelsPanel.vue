<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { modelApi } from '@/api/models'
import { useAdminStore } from '@/stores/admin'
import { errorMessage, formatBytes, formatDateTime } from '@/utils/format'

const store = useAdminStore()

const uploadVisible = ref(false)
const displayName = ref('')
const modelFile = ref<File | null>(null)
const labelsFile = ref<File | null>(null)
const metadataFile = ref<File | null>(null)
const isPublic = ref(true)
const activate = ref(false)
const uploading = ref(false)
const uploadError = ref('')

const modelInput = ref<HTMLInputElement | null>(null)
const labelsInput = ref<HTMLInputElement | null>(null)
const metadataInput = ref<HTMLInputElement | null>(null)

function pick(target: 'model' | 'labels' | 'metadata'): void {
  const inputs = { model: modelInput, labels: labelsInput, metadata: metadataInput }
  inputs[target].value?.click()
}

function onModelChange(event: Event): void {
  modelFile.value = (event.target as HTMLInputElement).files?.[0] ?? null
}

function onLabelsChange(event: Event): void {
  labelsFile.value = (event.target as HTMLInputElement).files?.[0] ?? null
}

function onMetadataChange(event: Event): void {
  metadataFile.value = (event.target as HTMLInputElement).files?.[0] ?? null
}

async function submitUpload(): Promise<void> {
  uploadError.value = ''
  if (!modelFile.value) {
    uploadError.value = '请选择 .onnx 模型文件。'
    return
  }
  uploading.value = true
  try {
    await store.uploadModel({
      file: modelFile.value,
      labels: labelsFile.value,
      metadata: metadataFile.value,
      activate: activate.value,
      isPublic: isPublic.value,
      displayName: displayName.value.trim() || null,
    })
    ElMessage.success('平台模型已上传')
    uploadVisible.value = false
  } catch (err) {
    uploadError.value = errorMessage(err, '上传失败。')
  } finally {
    uploading.value = false
  }
}

async function selectModel(name: string): Promise<void> {
  try {
    await modelApi.select(name)
    await store.loadConsole()
    ElMessage.success(`已切换当前模型：${name}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function downloadModel(name: string): Promise<void> {
  try {
    const blob = await modelApi.download(name)
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `${name.replace(/\.onnx$/i, '')}_model.zip`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1500)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function deleteModel(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除模型「${name}」？`, '删除模型', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await modelApi.remove(name)
    await store.loadConsole()
    ElMessage.success(`已删除模型：${name}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}
</script>

<template>
  <el-card v-loading="store.loading" shadow="never">
    <template #header>
      <div class="card-header">
        <span>平台模型</span>
        <el-button type="primary" @click="uploadVisible = true">上传平台模型</el-button>
      </div>
    </template>

    <el-table :data="store.managedModels" style="width: 100%">
      <el-table-column label="模型" min-width="200">
        <template #default="{ row }">
          <div class="model-name">{{ row.display_name || row.name }}</div>
          <div class="model-file">{{ row.name }}</div>
        </template>
      </el-table-column>
      <el-table-column label="大小" width="100">
        <template #default="{ row }">{{ formatBytes(row.size_bytes) }}</template>
      </el-table-column>
      <el-table-column label="元数据" width="140">
        <template #default="{ row }">
          <div class="tag-row">
            <el-tag v-if="row.has_labels" size="small" effect="plain">标签</el-tag>
            <el-tag v-if="row.has_metadata" size="small" effect="plain">元数据</el-tag>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="属性" width="140">
        <template #default="{ row }">
          <div class="tag-row">
            <el-tag v-if="row.is_active" size="small" type="success" effect="dark">当前</el-tag>
            <el-tag size="small" effect="plain">{{ row.is_public ? '公开' : '私有' }}</el-tag>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="所有者 / 时间" min-width="180">
        <template #default="{ row }">
          <div>{{ row.owner_display_name || row.owner_username || '-' }}</div>
          <div class="muted">{{ formatDateTime(row.uploaded_at) }}</div>
        </template>
      </el-table-column>
      <el-table-column label="操作" min-width="220" align="right">
        <template #default="{ row }">
          <el-button size="small" :disabled="row.is_active" @click="selectModel(row.name)">
            {{ row.is_active ? '已启用' : '切换' }}
          </el-button>
          <el-button size="small" @click="downloadModel(row.name)">下载</el-button>
          <el-button size="small" type="danger" plain @click="deleteModel(row.name)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!store.managedModels.length" description="暂无平台模型" />

    <el-dialog v-model="uploadVisible" title="上传平台模型" width="560px">
      <el-form label-position="top" @submit.prevent>
        <el-form-item label="显示名称">
          <el-input v-model="displayName" placeholder="不填则使用文件名" />
        </el-form-item>
        <el-form-item label="模型文件（.onnx）" required>
          <input ref="modelInput" class="hidden-input" type="file" accept=".onnx" @change="onModelChange" />
          <el-button @click="pick('model')">选择文件</el-button>
          <span class="file-name">{{ modelFile?.name || '未选择' }}</span>
        </el-form-item>
        <el-form-item label="标签文件（可选）">
          <input ref="labelsInput" class="hidden-input" type="file" accept=".json" @change="onLabelsChange" />
          <el-button @click="pick('labels')">选择文件</el-button>
          <span class="file-name">{{ labelsFile?.name || '未选择' }}</span>
        </el-form-item>
        <el-form-item label="元数据文件（可选）">
          <input ref="metadataInput" class="hidden-input" type="file" accept=".json" @change="onMetadataChange" />
          <el-button @click="pick('metadata')">选择文件</el-button>
          <span class="file-name">{{ metadataFile?.name || '未选择' }}</span>
        </el-form-item>
        <div class="switch-row"><el-switch v-model="isPublic" /><span>公开模型</span></div>
        <div class="switch-row"><el-switch v-model="activate" /><span>上传后设为当前模型</span></div>
        <el-alert v-if="uploadError" :title="uploadError" type="error" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">上传</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.model-name {
  font-weight: 700;
}

.model-file,
.muted {
  margin-top: 2px;
  font-size: 12px;
  color: var(--text-soft);
}

.tag-row {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}

.hidden-input {
  display: none;
}

.file-name {
  margin-left: 10px;
  color: var(--text-soft);
  font-size: 13px;
  word-break: break-all;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 6px 0 14px;
  color: var(--text-muted);
}
</style>
