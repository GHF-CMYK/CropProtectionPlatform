import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { adminApi } from '@/api/admin'
import type {
  AdminConsoleData,
  AdminUploadAugmentationPayload,
  AdminUploadDatasetPayload,
  AdminUploadModelPayload,
} from '@/types/admin'
import type { UserProfile } from '@/types/auth'
import type { AnnotationClassesData } from '@/types/dataset'

export const useAdminStore = defineStore('admin', () => {
  const consoleData = ref<AdminConsoleData | null>(null)
  const users = ref<UserProfile[]>([])
  const loading = ref(false)
  const usersLoading = ref(false)
  const error = ref('')

  const managedModels = computed(() => consoleData.value?.managed_models ?? [])
  const managedDatasets = computed(() => consoleData.value?.managed_datasets ?? [])
  const managedScripts = computed(() => consoleData.value?.managed_augmentation_scripts ?? [])
  const builtinScriptItem = computed(() => consoleData.value?.builtin_augmentation_item ?? null)
  const activeScript = computed(() => consoleData.value?.active_augmentation_script ?? '')
  const currentModel = computed(() => consoleData.value?.current_model ?? null)

  async function loadConsole(): Promise<AdminConsoleData> {
    loading.value = true
    error.value = ''
    try {
      consoleData.value = await adminApi.console()
      return consoleData.value
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载管理台失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function loadUsers(): Promise<void> {
    usersLoading.value = true
    try {
      const data = await adminApi.users()
      users.value = data.users
    } finally {
      usersLoading.value = false
    }
  }

  async function refreshAll(): Promise<void> {
    await Promise.all([loadConsole(), loadUsers()])
  }

  async function uploadModel(payload: AdminUploadModelPayload): Promise<void> {
    consoleData.value = await adminApi.uploadModel(payload)
  }

  async function uploadDataset(
    payload: AdminUploadDatasetPayload,
  ): Promise<AnnotationClassesData> {
    const data = await adminApi.uploadDataset(payload)
    await loadConsole()
    return data
  }

  async function uploadAugmentation(payload: AdminUploadAugmentationPayload): Promise<void> {
    consoleData.value = await adminApi.uploadAugmentation(payload)
  }

  async function selectAugmentation(scriptName: string | null): Promise<void> {
    consoleData.value = await adminApi.selectAugmentation(scriptName)
  }

  async function deleteAugmentation(scriptName: string): Promise<void> {
    consoleData.value = await adminApi.deleteAugmentation(scriptName)
  }

  async function setDisabled(userId: number, value: boolean): Promise<void> {
    const data = await adminApi.setDisabled(userId, value)
    users.value = data.users
  }

  async function setFlagged(userId: number, value: boolean): Promise<void> {
    const data = await adminApi.setFlagged(userId, value)
    users.value = data.users
  }

  async function deleteUser(userId: number): Promise<void> {
    const data = await adminApi.deleteUser(userId)
    users.value = data.users
  }

  return {
    consoleData,
    users,
    loading,
    usersLoading,
    error,
    managedModels,
    managedDatasets,
    managedScripts,
    builtinScriptItem,
    activeScript,
    currentModel,
    loadConsole,
    loadUsers,
    refreshAll,
    uploadModel,
    uploadDataset,
    uploadAugmentation,
    selectAugmentation,
    deleteAugmentation,
    setDisabled,
    setFlagged,
    deleteUser,
  }
})
