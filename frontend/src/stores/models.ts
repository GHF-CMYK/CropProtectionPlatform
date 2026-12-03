import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { modelApi } from '@/api/models'
import type { ModelsData, TrainingBasesData, UploadModelPayload } from '@/types/model'

const EMPTY: ModelsData = {
  current_model: null,
  available_models: [],
  available_model_items: [],
}

export const useModelStore = defineStore('models', () => {
  const data = ref<ModelsData>({ ...EMPTY })
  const trainingBases = ref<TrainingBasesData>({
    models: [],
    default_model: 'yolov8n.pt',
  })
  const loading = ref(false)
  const error = ref('')

  const currentModel = computed(() => data.value.current_model)
  const items = computed(() => data.value.available_model_items)

  async function refresh(): Promise<ModelsData> {
    loading.value = true
    error.value = ''
    try {
      data.value = await modelApi.list()
      return data.value
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载模型列表失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function refreshTrainingBases(): Promise<TrainingBasesData> {
    trainingBases.value = await modelApi.trainingBases()
    return trainingBases.value
  }

  async function select(modelName: string): Promise<void> {
    data.value = await modelApi.select(modelName)
  }

  async function upload(payload: UploadModelPayload): Promise<void> {
    data.value = await modelApi.upload(payload)
  }

  async function remove(modelName: string): Promise<void> {
    data.value = await modelApi.remove(modelName)
  }

  return {
    data,
    trainingBases,
    loading,
    error,
    currentModel,
    items,
    refresh,
    refreshTrainingBases,
    select,
    upload,
    remove,
  }
})
