<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAdminStore } from '@/stores/admin'
import type { UserProfile } from '@/types/auth'
import { errorMessage } from '@/utils/format'

const store = useAdminStore()
const search = ref('')

const currentUserId = computed(() => store.consoleData?.current_user.id ?? -1)
const filtered = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  if (!keyword) {
    return store.users
  }
  return store.users.filter(
    (user) =>
      user.username.toLowerCase().includes(keyword) ||
      (user.display_name || '').toLowerCase().includes(keyword),
  )
})

async function toggleDisabled(user: UserProfile): Promise<void> {
  try {
    await store.setDisabled(user.id, !user.is_disabled)
    ElMessage.success(user.is_disabled ? `已启用用户：${user.username}` : `已禁用用户：${user.username}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function toggleFlagged(user: UserProfile): Promise<void> {
  try {
    await store.setFlagged(user.id, !user.is_flagged)
    ElMessage.success(
      user.is_flagged ? `已取消重点关注：${user.username}` : `已标记重点关注：${user.username}`,
    )
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}

async function removeUser(user: UserProfile): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除用户「${user.username}」？`, '删除用户', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await store.deleteUser(user.id)
    ElMessage.success(`已删除用户：${user.username}`)
  } catch (err) {
    ElMessage.error(errorMessage(err))
  }
}
</script>

<template>
  <el-card v-loading="store.usersLoading" shadow="never">
    <template #header>
      <div class="card-header">
        <span>用户管理</span>
        <el-input
          v-model="search"
          class="search-input"
          placeholder="搜索用户名"
          clearable
        />
      </div>
    </template>

    <el-table :data="filtered" style="width: 100%">
      <el-table-column label="用户" min-width="160">
        <template #default="{ row }">
          <div class="user-name">{{ row.display_name || row.username }}</div>
          <div class="user-id">@{{ row.username }} · ID {{ row.id }}</div>
        </template>
      </el-table-column>

      <el-table-column label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'warning' : 'info'" size="small" effect="plain">
            {{ row.role === 'admin' ? '管理员' : '用户' }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column label="数据集 / 模型" width="140">
        <template #default="{ row }">{{ row.dataset_count }} / {{ row.model_count }}</template>
      </el-table-column>

      <el-table-column label="状态" width="160">
        <template #default="{ row }">
          <div class="status-row">
            <el-tag v-if="row.is_disabled" size="small" type="danger" effect="plain">已禁用</el-tag>
            <el-tag v-if="row.is_flagged" size="small" type="warning" effect="plain">重点关注</el-tag>
            <span v-if="!row.is_disabled && !row.is_flagged" class="status-ok">正常</span>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="操作" min-width="250" align="right">
        <template #default="{ row }">
          <el-button
            size="small"
            :disabled="row.role === 'admin' || row.id === currentUserId"
            @click="toggleDisabled(row)"
          >
            {{ row.is_disabled ? '启用' : '禁用' }}
          </el-button>
          <el-button size="small" @click="toggleFlagged(row)">
            {{ row.is_flagged ? '取消重点' : '标记重点' }}
          </el-button>
          <el-button
            size="small"
            type="danger"
            plain
            :disabled="row.role === 'admin' || row.id === currentUserId"
            @click="removeUser(row)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!filtered.length" description="没有匹配的用户" />
  </el-card>
</template>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.search-input {
  width: 220px;
}

.user-name {
  font-weight: 700;
  color: var(--text);
}

.user-id {
  margin-top: 2px;
  font-size: 12px;
  color: var(--text-soft);
}

.status-row {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.status-ok {
  font-size: 12px;
  color: var(--text-soft);
}
</style>
