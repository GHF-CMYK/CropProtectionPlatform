import { downloadBlob, request } from './http'
import type {
  ModelsData,
  TrainingBasesData,
  UploadModelPayload,
} from '@/types/model'

export const modelApi = {
  list(): Promise<ModelsData> {
    return request<ModelsData>({ url: '/models', method: 'get' })
  },

  trainingBases(): Promise<TrainingBasesData> {
    return request<TrainingBasesData>({ url: '/models/training-bases', method: 'get' })
  },

  upload(payload: UploadModelPayload): Promise<ModelsData> {
    const form = new FormData()
    form.append('model_file', payload.file)
    if (payload.labels) {
      form.append('labels_file', payload.labels)
    }
    if (payload.metadata) {
      form.append('metadata_file', payload.metadata)
    }
    form.append('activate', String(payload.activate))
    form.append('is_public', String(payload.isPublic))
    if (payload.displayName) {
      form.append('display_name', payload.displayName)
    }
    return request<ModelsData>({
      url: '/models/upload',
      method: 'post',
      data: form,
      timeout: 5 * 60 * 1000,
    })
  },

  select(modelName: string): Promise<ModelsData> {
    return request<ModelsData>({
      url: '/models/select',
      method: 'post',
      params: { model_name: modelName },
    })
  },

  remove(modelName: string): Promise<ModelsData> {
    return request<ModelsData>({
      url: '/models/delete',
      method: 'post',
      data: { model_name: modelName },
    })
  },

  download(modelName: string): Promise<Blob> {
    return downloadBlob(`/models/${encodeURIComponent(modelName)}/download`, {
      timeout: 5 * 60 * 1000,
    })
  },
}
