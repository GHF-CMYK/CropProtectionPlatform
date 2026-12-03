<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { datasetApi } from '@/api/datasets'
import { useAdminStore } from '@/stores/admin'
import { errorMessage, formatDateTime } from '@/utils/format'

const store = useAdminStore()

const uploadVisible = ref(false)
const datasetFile = ref<File | null>(null)
const datasetName = ref('')
const isPublic = ref(true)
const uploading = ref(false)
const uploadError = ref('')
const fileInput = ref<HTMLInputElement | null>(null)

function pick(): void {
  fileInput.value?.click()
}

function onFileChange(event: Event): void {
  datasetFile.value = (event.target as HTMLInputElement).files?.[0] ?? null
}

async function submitUpload(): Promise<void> {
  uploadError.value = ''
  if (!datasetFile.value) {
    uploadError.value = '请选择 .zip 数据集压缩包。'
    return
  }
  uploading.value = true
  try {
    const data = await store.uploadDataset({
      file: datasetFile.value,
      datasetName: datasetName.value.trim() || null,
      isPublic: isPublic.value,
    })
    ElMessage.success(`已导入数据集：${data.selected_dataset}`)
    uploadVisible.value = false
  } catch (err) {
    uploadError.value = errorMessage(err, '导入数据集失败。')
  } finally {
    uploading.value = false
  }
}

async function downloadDataset(name: string): Promise<void> {
  try {
    const blob = await datasetApi.downloadDataset(name)
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `${name}_dataset.zip`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1500)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function deleteDataset(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除数据集「${name}」？`, '删除数据集', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await datasetApi.remove(name)
    await store.loadConsole()
    ElMessage.success(`已删除数据集：${name}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}
</script>

<template>
  <el-card v-loading="store.loading" shadow="never">
    <template #header>
      <div class="card-header">
        <span>平台数据集</span>
        <el-button type="primary" @click="uploadVisible = true">导入 ZIP 数据集</el-button>
      </div>
    </template>

    <el-table :data="store.managedDatasets" style="width: 100%">
      <el-table-column label="数据集" min-width="180">
        <template #default="{ row }">
          <div class="dataset-name">{{ row.name }}</div>
        </template>
      </el-table-column>
      <el-table-column label="属性" width="160">
        <template #default="{ row }">
          <div class="tag-row">
            <el-tag v-if="row.is_official" size="small" type="warning" effect="plain">官方</el-tag>
            <el-tag size="small" effect="plain">{{ row.is_public ? '公开' : '私有' }}</el-tag>
          </div>
        </template>
      </el-table-column>
      <el-table-column label="所有者" min-width="140">
        <template #default="{ row }">
          {{ row.owner_display_name || row.owner_username || '-' }}
        </template>
      </el-table-column>
      <el-table-column label="上传时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.uploaded_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" min-width="180" align="right">
        <template #default="{ row }">
          <el-button size="small" @click="downloadDataset(row.name)">下载</el-button>
          <el-button size="small" type="danger" plain @click="deleteDataset(row.name)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!store.managedDatasets.length" description="暂无平台数据集" />

    <el-dialog v-model="uploadVisible" title="导入 ZIP 数据集" width="520px">
      <el-form label-position="top" @submit.prevent>
        <el-form-item label="数据集压缩包（.zip）" required>
          <input ref="fileInput" class="hidden-input" type="file" accept=".zip" @change="onFileChange" />
          <el-button @click="pick">选择文件</el-button>
          <span class="file-name">{{ datasetFile?.name || '未选择' }}</span>
        </el-form-item>
        <el-form-item label="数据集名称（可选）">
          <el-input v-model="datasetName" placeholder="不填则使用压缩包名" />
        </el-form-item>
        <div class="switch-row"><el-switch v-model="isPublic" /><span>公开数据集</span></div>
        <el-alert v-if="uploadError" :title="uploadError" type="error" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">导入</el-button>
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

.dataset-name {
  font-weight: 700;
  color: var(--brand-green);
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
