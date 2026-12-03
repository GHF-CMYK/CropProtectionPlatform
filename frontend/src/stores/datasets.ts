import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { datasetApi } from '@/api/datasets'
import type {
  AnnotationClassesData,
  AugmentData,
  AugmentPayload,
  CreateDatasetPayload,
} from '@/types/dataset'

export const useDatasetStore = defineStore('datasets', () => {
  const data = ref<AnnotationClassesData | null>(null)
  const loading = ref(false)
  const error = ref('')

  const datasets = computed(() => data.value?.available_dataset_items ?? [])
  const writableDatasets = computed(() => datasets.value.filter((item) => item.can_write))
  const classes = computed(() => data.value?.classes ?? [])
  const templates = computed(() => data.value?.class_templates ?? [])
  const classAdvices = computed(() => data.value?.class_advices ?? [])
  const sourceImages = computed(() => data.value?.source_images ?? [])
  const selected = computed(() => data.value?.selected_dataset ?? '')
  const selectedItem = computed(
    () => datasets.value.find((item) => item.name === selected.value) ?? null,
  )
  const canWrite = computed(() => Boolean(data.value?.selected_dataset_can_write))

  async function load(dataset?: string | null): Promise<AnnotationClassesData> {
    loading.value = true
    error.value = ''
    try {
      data.value = await datasetApi.classes(dataset ?? (data.value?.selected_dataset || null))
      return data.value
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载数据集失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function refresh(): Promise<AnnotationClassesData> {
    return load(data.value?.selected_dataset || null)
  }

  async function create(payload: CreateDatasetPayload): Promise<AnnotationClassesData> {
    data.value = await datasetApi.create(payload)
    return data.value
  }

  async function remove(datasetName: string): Promise<AnnotationClassesData> {
    data.value = await datasetApi.remove(datasetName)
    return data.value
  }

  async function addClass(className: string): Promise<void> {
    if (!data.value) {
      throw new Error('尚未选择数据集。')
    }
    data.value = await datasetApi.addClass(data.value.selected_dataset, className)
  }

  async function deleteClass(className: string): Promise<void> {
    if (!data.value) {
      throw new Error('尚未选择数据集。')
    }
    data.value = await datasetApi.deleteClass(data.value.selected_dataset, className)
  }

  async function uploadImages(files: File[]): Promise<void> {
    if (!data.value) {
      throw new Error('尚未选择数据集。')
    }
    data.value = await datasetApi.uploadImages(data.value.selected_dataset, files)
  }

  async function deleteImage(imageName: string): Promise<void> {
    if (!data.value) {
      throw new Error('尚未选择数据集。')
    }
    data.value = await datasetApi.deleteImage(data.value.selected_dataset, imageName)
  }

  async function augment(payload: AugmentPayload): Promise<AugmentData> {
    return datasetApi.augment(payload)
  }

  async function download(datasetName: string): Promise<Blob> {
    return datasetApi.downloadDataset(datasetName)
  }

  return {
    data,
    loading,
    error,
    datasets,
    writableDatasets,
    classes,
    templates,
    classAdvices,
    sourceImages,
    selected,
    selectedItem,
    canWrite,
    load,
    refresh,
    create,
    remove,
    addClass,
    deleteClass,
    uploadImages,
    deleteImage,
    augment,
    download,
  }
})
