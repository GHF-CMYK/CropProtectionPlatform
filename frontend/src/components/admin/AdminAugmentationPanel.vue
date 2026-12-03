<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAdminStore } from '@/stores/admin'
import { errorMessage, formatBytes, formatDateTime } from '@/utils/format'

const store = useAdminStore()

const uploadVisible = ref(false)
const scriptFile = ref<File | null>(null)
const displayName = ref('')
const version = ref('')
const author = ref('')
const datasetTypes = ref('')
const description = ref('')
const activate = ref(true)
const uploading = ref(false)
const uploadError = ref('')
const fileInput = ref<HTMLInputElement | null>(null)

function pick(): void {
  fileInput.value?.click()
}

function onFileChange(event: Event): void {
  scriptFile.value = (event.target as HTMLInputElement).files?.[0] ?? null
}

async function submitUpload(): Promise<void> {
  uploadError.value = ''
  if (!scriptFile.value) {
    uploadError.value = '请选择 .py 增强脚本。'
    return
  }
  uploading.value = true
  try {
    await store.uploadAugmentation({
      file: scriptFile.value,
      activate: activate.value,
      displayName: displayName.value.trim() || null,
      version: version.value.trim() || null,
      author: author.value.trim() || null,
      datasetTypes: datasetTypes.value.trim() || null,
      description: description.value.trim() || null,
    })
    ElMessage.success('增强脚本已上传')
    uploadVisible.value = false
  } catch (err) {
    uploadError.value = errorMessage(err, '上传增强脚本失败。')
  } finally {
    uploading.value = false
  }
}

async function activateScript(name: string): Promise<void> {
  try {
    await store.selectAugmentation(name)
    ElMessage.success(`已切换当前增强算法：${name}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function resetBuiltin(): Promise<void> {
  try {
    await store.selectAugmentation(null)
    ElMessage.success('已切回内置增强算法')
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function deleteScript(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除增强脚本「${name}」？`, '删除增强脚本', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await store.deleteAugmentation(name)
    ElMessage.success(`已删除增强脚本：${name}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}
</script>

<template>
  <div class="aug-panel">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>当前生效脚本</span>
          <el-tag size="small" effect="plain">{{ store.activeScript || '未设置' }}</el-tag>
        </div>
      </template>

      <div v-if="store.builtinScriptItem" class="builtin-block">
        <div>
          <strong>{{ store.builtinScriptItem.display_name || '内置基础增强' }}</strong>
          <p>{{ store.builtinScriptItem.description }}</p>
          <p class="meta">
            版本 {{ store.builtinScriptItem.version || 'builtin' }} ·
            作者 {{ store.builtinScriptItem.author || '系统内置' }}
          </p>
        </div>
        <el-button
          size="small"
          :disabled="store.activeScript === store.builtinScriptItem.name"
          @click="resetBuiltin"
        >
          使用内置
        </el-button>
      </div>
    </el-card>

    <el-card v-loading="store.loading" shadow="never">
      <template #header>
        <div class="card-header">
          <span>增强脚本管理</span>
          <el-button type="primary" @click="uploadVisible = true">上传增强脚本</el-button>
        </div>
      </template>

      <el-table :data="store.managedScripts" style="width: 100%">
        <el-table-column label="脚本" min-width="180">
          <template #default="{ row }">
            <div class="script-name">{{ row.display_name || row.name }}</div>
            <div class="script-file">{{ row.name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="版本 / 作者" min-width="150">
          <template #default="{ row }">
            <div>{{ row.version || '-' }}</div>
            <div class="muted">{{ row.author || '-' }}</div>
          </template>
        </el-table-column>
        <el-table-column label="适用类型" min-width="150">
          <template #default="{ row }">
            <div class="tag-row">
              <el-tag v-for="item in row.dataset_types" :key="item" size="small" effect="plain">
                {{ item }}
              </el-tag>
              <span v-if="!row.dataset_types.length" class="muted">未标注</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="大小 / 上传" min-width="160">
          <template #default="{ row }">
            <div>{{ formatBytes(row.size_bytes) }}</div>
            <div class="muted">{{ formatDateTime(row.uploaded_at) }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.is_active" size="small" type="success" effect="dark">生效中</el-tag>
            <span v-else class="muted">未启用</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="160" align="right">
          <template #default="{ row }">
            <el-button size="small" :disabled="row.is_active" @click="activateScript(row.name)">
              启用
            </el-button>
            <el-button size="small" type="danger" plain @click="deleteScript(row.name)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-if="!store.managedScripts.length" description="暂无上传的增强脚本" />
    </el-card>

    <el-dialog v-model="uploadVisible" title="上传增强脚本" width="560px">
      <el-form label-position="top" @submit.prevent>
        <el-form-item label="脚本文件（.py）" required>
          <input ref="fileInput" class="hidden-input" type="file" accept=".py" @change="onFileChange" />
          <el-button @click="pick">选择文件</el-button>
          <span class="file-name">{{ scriptFile?.name || '未选择' }}</span>
        </el-form-item>
        <el-form-item label="显示名称">
          <el-input v-model="displayName" placeholder="例如 注意力增强" />
        </el-form-item>
        <div class="two-column">
          <el-form-item label="版本">
            <el-input v-model="version" placeholder="1.0" />
          </el-form-item>
          <el-form-item label="作者">
            <el-input v-model="author" placeholder="默认当前管理员" />
          </el-form-item>
        </div>
        <el-form-item label="适用类型（逗号分隔）">
          <el-input v-model="datasetTypes" placeholder="通用, 叶片病害" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="description" type="textarea" :rows="3" />
        </el-form-item>
        <div class="switch-row"><el-switch v-model="activate" /><span>上传后立即生效</span></div>
        <el-alert v-if="uploadError" :title="uploadError" type="error" :closable="false" show-icon />
      </el-form>
      <template #footer>
        <el-button @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="submitUpload">上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.aug-panel {
  display: grid;
  gap: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.builtin-block {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.builtin-block p {
  margin: 6px 0 0;
  color: var(--text-muted);
  line-height: 1.6;
}

.builtin-block .meta {
  font-size: 12px;
  color: var(--text-soft);
}

.script-name {
  font-weight: 700;
}

.script-file,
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

.two-column {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 6px 0 14px;
  color: var(--text-muted);
}
</style>
