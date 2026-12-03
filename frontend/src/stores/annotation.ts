import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { datasetApi } from '@/api/datasets'
import type { AnnotationBox, SaveAnnotationData, SourceImageDetail } from '@/types/annotation'

function makeId(): string {
  return `box_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`
}

export const useAnnotationStore = defineStore('annotation', () => {
  const detail = ref<SourceImageDetail | null>(null)
  const imageUrl = ref('')
  const boxes = ref<AnnotationBox[]>([])
  const selectedIndex = ref<number | null>(null)
  const currentImage = ref('')
  const dirty = ref(false)
  const loading = ref(false)
  const error = ref('')

  const selectedBox = computed(() =>
    selectedIndex.value !== null ? boxes.value[selectedIndex.value] ?? null : null,
  )

  function revokeUrl(): void {
    if (imageUrl.value.startsWith('blob:')) {
      URL.revokeObjectURL(imageUrl.value)
    }
    imageUrl.value = ''
  }

  function clear(): void {
    revokeUrl()
    detail.value = null
    boxes.value = []
    selectedIndex.value = null
    currentImage.value = ''
    dirty.value = false
    error.value = ''
  }

  async function loadImage(datasetName: string, imageName: string): Promise<void> {
    loading.value = true
    error.value = ''
    try {
      const [detailData, blob] = await Promise.all([
        datasetApi.imageDetail(datasetName, imageName),
        datasetApi.imageBlob(datasetName, imageName),
      ])
      revokeUrl()
      detail.value = detailData
      currentImage.value = detailData.image_name
      boxes.value = detailData.annotations.map((item) => ({
        id: makeId(),
        label: item.label,
        x1: item.x1,
        y1: item.y1,
        x2: item.x2,
        y2: item.y2,
        source: item.source || 'manual',
      }))
      selectedIndex.value = null
      imageUrl.value = URL.createObjectURL(blob)
      dirty.value = false
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载图片标注失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  function addBox(rect: { x1: number; y1: number; x2: number; y2: number }, label: string): void {
    if (!label) {
      return
    }
    boxes.value.push({
      id: makeId(),
      label,
      x1: rect.x1,
      y1: rect.y1,
      x2: rect.x2,
      y2: rect.y2,
      source: 'manual',
    })
    selectedIndex.value = boxes.value.length - 1
    dirty.value = true
  }

  function select(index: number | null): void {
    selectedIndex.value = index
  }

  function deleteSelected(): void {
    if (selectedIndex.value === null) {
      return
    }
    boxes.value.splice(selectedIndex.value, 1)
    selectedIndex.value = null
    dirty.value = true
  }

  function clearBoxes(): void {
    boxes.value = []
    selectedIndex.value = null
    dirty.value = true
  }

  async function save(datasetName: string): Promise<SaveAnnotationData> {
    if (!currentImage.value) {
      throw new Error('请先选择一张图片。')
    }
    loading.value = true
    error.value = ''
    try {
      const saved = await datasetApi.saveAnnotation({
        datasetName,
        sourceFilename: currentImage.value,
        annotations: boxes.value,
      })
      dirty.value = false
      return saved
    } catch (err) {
      error.value = err instanceof Error ? err.message : '保存标注失败。'
      throw err
    } finally {
      loading.value = false
    }
  }

  return {
    detail,
    imageUrl,
    boxes,
    selectedIndex,
    selectedBox,
    currentImage,
    dirty,
    loading,
    error,
    loadImage,
    addBox,
    select,
    deleteSelected,
    clearBoxes,
    save,
    clear,
  }
})
