<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import ModelBadges from '@/components/models/ModelBadges.vue'
import ModelUploadDialog from '@/components/models/ModelUploadDialog.vue'
import { modelApi } from '@/api/models'
import { useModelStore } from '@/stores/models'

const store = useModelStore()
const uploadVisible = ref(false)
const selecting = ref<string | null>(null)
const downloading = ref<string | null>(null)
const removing = ref<string | null>(null)

const models = computed(() => store.items)
const currentModel = computed(() => store.currentModel)

onMounted(() => {
  void store.refresh().catch(showError)
})

function showError(err: unknown): void {
  ElMessage.error(err instanceof Error ? err.message : '操作失败，请稍后重试。')
}

async function refresh(): Promise<void> {
  try {
    await store.refresh()
    ElMessage.success('模型列表已刷新')
  } catch (err) {
    showError(err)
  }
}

async function handleSelect(name: string): Promise<void> {
  selecting.value = name
  try {
    await store.select(name)
    ElMessage.success(`已切换当前模型：${name}`)
  } catch (err) {
    showError(err)
  } finally {
    selecting.value = null
  }
}

async function handleDownload(name: string): Promise<void> {
  downloading.value = name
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
    showError(err)
  } finally {
    downloading.value = null
  }
}

async function handleDelete(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除模型「${name}」？`, '删除模型', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }

  removing.value = name
  try {
    await store.remove(name)
    ElMessage.success(`已删除模型：${name}`)
  } catch (err) {
    showError(err)
  } finally {
    removing.value = null
  }
}

async function handleUploaded(): Promise<void> {
  uploadVisible.value = false
  try {
    await store.refresh()
  } catch (err) {
    showError(err)
  }
}
</script>

<template>
  <div class="page">
    <PageHeader
      kicker="Model Assets"
      title="模型资产"
      subtitle="上传 ONNX 模型、切换当前模型、下载或删除模型资产。"
    >
      <template #actions>
        <el-button :loading="store.loading" @click="refresh">刷新</el-button>
        <el-button type="primary" @click="uploadVisible = true">上传模型</el-button>
      </template>
    </PageHeader>

    <el-card shadow="never" class="summary-card">
      <div class="summary-item">
        <span class="summary-label">当前模型</span>
        <strong>{{ currentModel || '尚未选择' }}</strong>
      </div>
      <div class="summary-item">
        <span class="summary-label">可用模型</span>
        <strong>{{ models.length }}</strong>
      </div>
    </el-card>

    <el-card v-loading="store.loading" shadow="never" class="table-card">
      <el-table v-if="models.length" :data="models" style="width: 100%">
        <el-table-column label="模型" min-width="220">
          <template #default="{ row }">
            <div class="model-name">{{ row.display_name || row.name }}</div>
            <div class="model-file">{{ row.name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="属性" min-width="180">
          <template #default="{ row }">
            <ModelBadges :item="row" />
          </template>
        </el-table-column>
        <el-table-column label="所有者" min-width="130">
          <template #default="{ row }">
            {{ row.owner_display_name || row.owner_username || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" min-width="230" align="right">
          <template #default="{ row }">
            <el-button
              size="small"
              :disabled="row.is_active"
              :loading="selecting === row.name"
              @click="handleSelect(row.name)"
            >
              {{ row.is_active ? '已启用' : '切换' }}
            </el-button>
            <el-button
              size="small"
              :loading="downloading === row.name"
              @click="handleDownload(row.name)"
            >
              下载
            </el-button>
            <el-button
              size="small"
              type="danger"
              plain
              :loading="removing === row.name"
              @click="handleDelete(row.name)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-empty v-else description="暂无可用模型，先上传一个 .onnx 模型。" />
    </el-card>

    <ModelUploadDialog v-model="uploadVisible" @uploaded="handleUploaded" />
  </div>
</template>

<style scoped>
.page {
  display: grid;
  gap: 16px;
}

.summary-card :deep(.el-card__body) {
  display: flex;
  gap: 32px;
  flex-wrap: wrap;
}

.summary-item {
  display: grid;
  gap: 6px;
}

.summary-label {
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--text-soft);
}

.summary-item strong {
  font-size: 20px;
  color: var(--brand-green);
}

.table-card :deep(.el-card__body) {
  padding: 8px 6px;
}

.model-name {
  font-weight: 700;
  color: var(--text);
}

.model-file {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-soft);
}
</style>
