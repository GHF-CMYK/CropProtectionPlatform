import { request } from './http'
import type {
  AdminConsoleData,
  AdminUploadAugmentationPayload,
  AdminUploadDatasetPayload,
  AdminUploadModelPayload,
  UsersData,
} from '@/types/admin'
import type { AnnotationClassesData } from '@/types/dataset'

export const adminApi = {
  console(): Promise<AdminConsoleData> {
    return request<AdminConsoleData>({ url: '/admin/console', method: 'get' })
  },

  users(): Promise<UsersData> {
    return request<UsersData>({ url: '/users', method: 'get' })
  },

  setDisabled(userId: number, value: boolean): Promise<UsersData> {
    return request<UsersData>({
      url: `/admin/users/${userId}/disabled`,
      method: 'post',
      data: { value },
    })
  },

  setFlagged(userId: number, value: boolean): Promise<UsersData> {
    return request<UsersData>({
      url: `/admin/users/${userId}/flagged`,
      method: 'post',
      data: { value },
    })
  },

  deleteUser(userId: number): Promise<UsersData> {
    return request<UsersData>({
      url: `/admin/users/${userId}`,
      method: 'delete',
    })
  },

  uploadModel(payload: AdminUploadModelPayload): Promise<AdminConsoleData> {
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
    return request<AdminConsoleData>({
      url: '/admin/models/upload',
      method: 'post',
      data: form,
      timeout: 5 * 60 * 1000,
    })
  },

  uploadDataset(payload: AdminUploadDatasetPayload): Promise<AnnotationClassesData> {
    const form = new FormData()
    form.append('dataset_file', payload.file)
    form.append('is_public', String(payload.isPublic))
    if (payload.datasetName) {
      form.append('dataset_name', payload.datasetName)
    }
    return request<AnnotationClassesData>({
      url: '/admin/datasets/upload',
      method: 'post',
      data: form,
      timeout: 10 * 60 * 1000,
    })
  },

  uploadAugmentation(payload: AdminUploadAugmentationPayload): Promise<AdminConsoleData> {
    const form = new FormData()
    form.append('script_file', payload.file)
    form.append('activate', String(payload.activate))
    if (payload.displayName) {
      form.append('display_name', payload.displayName)
    }
    if (payload.version) {
      form.append('version', payload.version)
    }
    if (payload.datasetTypes) {
      form.append('dataset_types', payload.datasetTypes)
    }
    if (payload.description) {
      form.append('description', payload.description)
    }
    if (payload.author) {
      form.append('author', payload.author)
    }
    return request<AdminConsoleData>({
      url: '/admin/augmentations/upload',
      method: 'post',
      data: form,
      timeout: 5 * 60 * 1000,
    })
  },

  selectAugmentation(scriptName: string | null): Promise<AdminConsoleData> {
    return request<AdminConsoleData>({
      url: '/admin/augmentations/select',
      method: 'post',
      params: scriptName ? { script_name: scriptName } : undefined,
    })
  },

  deleteAugmentation(scriptName: string): Promise<AdminConsoleData> {
    return request<AdminConsoleData>({
      url: `/admin/augmentations/${encodeURIComponent(scriptName)}`,
      method: 'delete',
    })
  },
}
