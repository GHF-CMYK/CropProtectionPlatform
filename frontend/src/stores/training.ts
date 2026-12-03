import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { datasetApi } from '@/api/datasets'
import { trainingApi } from '@/api/training'
import { TRAIN_TERMINAL_STATUSES, type TrainStartPayload, type TrainTask } from '@/types/job'
import type { AugmentData, AugmentPayload } from '@/types/dataset'
import type { TrainingBaseModel } from '@/types/model'

export const useTrainingStore = defineStore('training', () => {
  const bases = ref<TrainingBaseModel[]>([])
  const defaultBase = ref('')
  const task = ref<TrainTask | null>(null)
  const augmentResult = ref<AugmentData | null>(null)
  const loading = ref(false)
  const error = ref('')

  let timer: number | null = null

  const isTraining = computed(
    () => task.value?.status === 'queued' || task.value?.status === 'running',
  )

  async function loadBases(): Promise<void> {
    const data = await trainingApi.bases()
    bases.value = data.models
    defaultBase.value = data.default_model
  }

  async function start(payload: TrainStartPayload): Promise<TrainTask> {
    loading.value = true
    error.value = ''
    try {
      task.value = await trainingApi.start(payload)
      startPolling()
      return task.value
    } catch (err) {
      error.value = err instanceof Error ? err.message : '启动训练失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  function startPolling(): void {
    stopPolling()
    timer = window.setInterval(async () => {
      if (!task.value) {
        return
      }
      try {
        task.value = await trainingApi.status(task.value.task_id)
        if (TRAIN_TERMINAL_STATUSES.includes(task.value.status)) {
          stopPolling()
        }
      } catch {
        /* transient errors should not stop the polling loop */
      }
    }, 1500)
  }

  function stopPolling(): void {
    if (timer !== null) {
      window.clearInterval(timer)
      timer = null
    }
  }

  async function runAugment(payload: AugmentPayload): Promise<AugmentData> {
    loading.value = true
    error.value = ''
    try {
      augmentResult.value = await datasetApi.augment(payload)
      return augmentResult.value
    } catch (err) {
      error.value = err instanceof Error ? err.message : '数据增强失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  return {
    bases,
    defaultBase,
    task,
    augmentResult,
    loading,
    error,
    isTraining,
    loadBases,
    start,
    stopPolling,
    runAugment,
  }
})
