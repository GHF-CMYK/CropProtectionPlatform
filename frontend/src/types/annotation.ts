export interface AnnotationBoxItem {
  label: string
  x1: number
  y1: number
  x2: number
  y2: number
  source: string
}

export interface AnnotationBox extends AnnotationBoxItem {
  id: string
}

export interface SourceImageDetail {
  dataset_name: string
  image_name: string
  has_annotation: boolean
  annotation_count: number
  image_path: string
  label_path: string
  annotations: AnnotationBoxItem[]
}

export interface SaveAnnotationPayload {
  datasetName: string
  sourceFilename?: string | null
  file?: File | null
  annotations: AnnotationBoxItem[]
}

export interface SaveAnnotationData {
  dataset_name: string
  filename: string
  image_path: string
  label_path: string
  annotation_count: number
  saved_classes: string[]
}
