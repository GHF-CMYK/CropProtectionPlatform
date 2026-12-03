import { onBeforeUnmount, ref, shallowRef } from 'vue'
import { predictionApi } from '@/api/prediction'
import type { AiAdviceData, AttentionSnapshotData, PredictData, PredictionItem } from '@/types/prediction'

export interface PopoutPayload {
  image: string | null
  detections: PredictionItem[]
  heatmap: boolean
  label: string
  confidence: number
}

const POPOUT_CHANNEL = 'plant-recognize-popout'

function fileToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result ?? ''))
    reader.onerror = () => reject(new Error('读取图片失败。'))
    reader.readAsDataURL(file)
  })
}

export function useRecognition() {
  const modelName = ref('')
  const confidence = ref(0.25)
  const heatmap = ref(false)
  const file = shallowRef<File | null>(null)
  const imageUrl = ref('')
  const result = shallowRef<PredictData | null>(null)
  const advice = shallowRef<AiAdviceData | null>(null)
  const attention = shallowRef<AttentionSnapshotData | null>(null)
  const loading = ref(false)
  const error = ref('')

  let channel: BroadcastChannel | null = null
  let lastPayload: PopoutPayload | null = null

  function ensureChannel(): BroadcastChannel {
    if (!channel) {
      channel = new BroadcastChannel(POPOUT_CHANNEL)
      channel.onmessage = (event) => {
        if (event.data && event.data.type === 'hello' && lastPayload) {
          channel?.postMessage(lastPayload)
        }
      }
    }
    return channel
  }

  function broadcast(image: string | null, data: PredictData): void {
    lastPayload = {
      image,
      detections: data.detections,
      heatmap: heatmap.value,
      label: data.predicted_class,
      confidence: data.confidence,
    }
    ensureChannel().postMessage(lastPayload)
  }

  function setFile(next: File | null): void {
    if (imageUrl.value.startsWith('blob:')) {
      URL.revokeObjectURL(imageUrl.value)
    }
    file.value = next
    imageUrl.value = next ? URL.createObjectURL(next) : ''
    result.value = null
    advice.value = null
    attention.value = null
    error.value = ''
  }

  async function recognize(
    source?: File | null,
    snapshot?: () => string | null,
  ): Promise<void> {
    const target = source ?? file.value
    if (!target) {
      error.value = '请先选择图片，或启动摄像头/屏幕共享。'
      return
    }
    loading.value = true
    error.value = ''
    try {
      const data = await predictionApi.predict(target, {
        modelName: modelName.value || null,
        confidenceThreshold: confidence.value,
        includeAiAdvice: true,
      })
      result.value = data
      advice.value = data.ai_advice ?? null
      const image = snapshot?.() ?? (await fileToDataUrl(target))
      broadcast(image, data)
    } catch (err) {
      error.value = err instanceof Error ? err.message : '识别失败，请稍后重试。'
    } finally {
      loading.value = false
    }
  }

  async function runAttention(source?: File | null): Promise<void> {
    const target = source ?? file.value
    if (!target) {
      error.value = '请先选择图片，或启动摄像头/屏幕共享。'
      return
    }
    loading.value = true
    error.value = ''
    try {
      attention.value = await predictionApi.attentionSnapshot(target, {
        modelName: modelName.value || null,
        confidenceThreshold: confidence.value,
      })
    } catch (err) {
      error.value = err instanceof Error ? err.message : '注意力快照生成失败。'
    } finally {
      loading.value = false
    }
  }

  function openPopout(): void {
    ensureChannel()
    window.open('/recognize-popout', 'plant-recognize-popout', 'width=1024,height=768')
    if (lastPayload) {
      window.setTimeout(() => channel?.postMessage(lastPayload), 400)
    }
  }

  onBeforeUnmount(() => {
    channel?.close()
    channel = null
    if (imageUrl.value.startsWith('blob:')) {
      URL.revokeObjectURL(imageUrl.value)
    }
  })

  return {
    modelName,
    confidence,
    heatmap,
    file,
    imageUrl,
    result,
    advice,
    attention,
    loading,
    error,
    setFile,
    recognize,
    runAttention,
    openPopout,
  }
}
