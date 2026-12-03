import { downloadBlob, request } from './http'
import type {
  AnnotationClassesData,
  AugmentData,
  AugmentPayload,
  CreateDatasetPayload,
} from '@/types/dataset'
import type {
  AnnotationBoxItem,
  SaveAnnotationData,
  SaveAnnotationPayload,
  SourceImageDetail,
} from '@/types/annotation'

export const datasetApi = {
  classes(dataset?: string | null): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: '/annotation/classes',
      method: 'get',
      params: { dataset: dataset || undefined },
    })
  },

  create(payload: CreateDatasetPayload): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: '/annotation/datasets',
      method: 'post',
      data: payload,
    })
  },

  remove(datasetName: string): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: '/annotation/datasets/delete',
      method: 'post',
      data: { dataset_name: datasetName },
    })
  },

  addClass(datasetName: string, className: string): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: '/annotation/classes',
      method: 'post',
      data: { dataset_name: datasetName, class_name: className },
    })
  },

  deleteClass(datasetName: string, className: string): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: '/annotation/classes/delete',
      method: 'post',
      data: { dataset_name: datasetName, class_name: className },
    })
  },

  uploadImages(datasetName: string, files: File[]): Promise<AnnotationClassesData> {
    const form = new FormData()
    form.append('dataset_name', datasetName)
    files.forEach((file) => form.append('files', file))
    return request<AnnotationClassesData>({
      url: '/annotation/source-images/upload',
      method: 'post',
      data: form,
      timeout: 5 * 60 * 1000,
    })
  },

  deleteImage(datasetName: string, imageName: string): Promise<AnnotationClassesData> {
    return request<AnnotationClassesData>({
      url: `/annotation/source-images/${encodeURIComponent(datasetName)}/${encodeURIComponent(imageName)}/delete`,
      method: 'post',
    })
  },

  imageDetail(datasetName: string, imageName: string): Promise<SourceImageDetail> {
    return request<SourceImageDetail>({
      url: `/annotation/source-images/${encodeURIComponent(datasetName)}/${encodeURIComponent(imageName)}/detail`,
      method: 'get',
    })
  },

  imageBlob(datasetName: string, imageName: string): Promise<Blob> {
    return downloadBlob(
      `/annotation/source-images/${encodeURIComponent(datasetName)}/${encodeURIComponent(imageName)}`,
    )
  },

  saveAnnotation(payload: SaveAnnotationPayload): Promise<SaveAnnotationData> {
    const form = new FormData()
    form.append('annotations', JSON.stringify(payload.annotations))
    form.append('dataset_name', payload.datasetName)
    if (payload.sourceFilename) {
      form.append('source_filename', payload.sourceFilename)
    }
    if (payload.file) {
      form.append('file', payload.file)
    }
    return request<SaveAnnotationData>({
      url: '/annotation/save',
      method: 'post',
      data: form,
      timeout: 2 * 60 * 1000,
    })
  },

  augment(payload: AugmentPayload): Promise<AugmentData> {
    return request<AugmentData>({
      url: '/annotation/augment',
      method: 'post',
      data: payload,
      timeout: 30 * 60 * 1000,
    })
  },

  downloadDataset(datasetName: string): Promise<Blob> {
    return downloadBlob(
      `/annotation/datasets/${encodeURIComponent(datasetName)}/download`,
      { timeout: 5 * 60 * 1000 },
    )
  },

  toItems(boxes: AnnotationBoxItem[]): AnnotationBoxItem[] {
    return boxes.map((box) => ({
      label: box.label,
      x1: box.x1,
      y1: box.y1,
      x2: box.x2,
      y2: box.y2,
      source: box.source,
    }))
  },
}
