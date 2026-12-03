<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import AdminUsersPanel from '@/components/admin/AdminUsersPanel.vue'
import AdminModelsPanel from '@/components/admin/AdminModelsPanel.vue'
import AdminDatasetsPanel from '@/components/admin/AdminDatasetsPanel.vue'
import AdminAugmentationPanel from '@/components/admin/AdminAugmentationPanel.vue'
import { useAdminStore } from '@/stores/admin'

const store = useAdminStore()
const activeTab = ref('users')

async function load(): Promise<void> {
  try {
    await store.refreshAll()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载管理台失败。')
  }
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader
      kicker="Admin Console"
      title="平台管理"
      subtitle="用户治理、平台模型、平台数据集与增强脚本管理。"
    >
      <template #actions>
        <el-button :loading="store.loading || store.usersLoading" @click="load">刷新</el-button>
      </template>
    </PageHeader>

    <div class="summary-grid">
      <el-card shadow="never">
        <span>当前模型</span>
        <strong>{{ store.currentModel || '未设置' }}</strong>
      </el-card>
      <el-card shadow="never">
        <span>用户</span>
        <strong>{{ store.users.length }}</strong>
      </el-card>
      <el-card shadow="never">
        <span>平台数据集</span>
        <strong>{{ store.managedDatasets.length }}</strong>
      </el-card>
      <el-card shadow="never">
        <span>生效增强脚本</span>
        <strong>{{ store.activeScript || '未设置' }}</strong>
      </el-card>
    </div>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="用户管理" name="users">
        <AdminUsersPanel />
      </el-tab-pane>
      <el-tab-pane label="平台模型" name="models">
        <AdminModelsPanel />
      </el-tab-pane>
      <el-tab-pane label="平台数据集" name="datasets">
        <AdminDatasetsPanel />
      </el-tab-pane>
      <el-tab-pane label="增强脚本" name="augmentations">
        <AdminAugmentationPanel />
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.page {
  display: grid;
  gap: 14px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 14px;
}

.summary-grid :deep(.el-card__body) {
  display: grid;
  gap: 6px;
}

.summary-grid span {
  font-size: 12px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--text-soft);
}

.summary-grid strong {
  font-size: 18px;
  color: var(--brand-green);
  word-break: break-all;
}
</style>
