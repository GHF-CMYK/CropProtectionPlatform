import { request } from './http'
import type {
  AiAdviceData,
  AttentionSnapshotData,
  PredictData,
  PredictOptions,
  RecommendationPayload,
} from '@/types/prediction'

export const predictionApi = {
  predict(file: File, options: PredictOptions = {}): Promise<PredictData> {
    const form = new FormData()
    form.append('file', file)
    return request<PredictData>({
      url: '/predict',
      method: 'post',
      data: form,
      timeout: 2 * 60 * 1000,
      params: {
        model_name: options.modelName || undefined,
        include_ai_advice: options.includeAiAdvice ?? true,
        dataset_name: options.datasetName || undefined,
        confidence_threshold: options.confidenceThreshold ?? undefined,
        realtime_mode: options.realtimeMode ?? false,
      },
    })
  },

  recommendation(payload: RecommendationPayload): Promise<AiAdviceData> {
    return request<AiAdviceData>({
      url: '/ai/recommendation',
      method: 'post',
      data: payload,
      timeout: 60 * 1000,
    })
  },

  attentionSnapshot(
    file: File,
    options: Pick<PredictOptions, 'modelName' | 'datasetName' | 'confidenceThreshold'> = {},
  ): Promise<AttentionSnapshotData> {
    const form = new FormData()
    form.append('file', file)
    return request<AttentionSnapshotData>({
      url: '/attention/snapshot',
      method: 'post',
      data: form,
      timeout: 2 * 60 * 1000,
      params: {
        model_name: options.modelName || undefined,
        dataset_name: options.datasetName || undefined,
        confidence_threshold: options.confidenceThreshold ?? undefined,
      },
    })
  },
}
