export interface ClassAdviceData {
  class_name: string
  summary: string
  advice: string[]
  source: string
  detail?: string | null
  generated_at?: string | null
}

export interface AnnotationClassTemplate {
  key: string
  label: string
  description: string
  class_count: number
  classes: string[]
}

export interface AnnotationDatasetItem {
  name: string
  is_public: boolean
  is_official: boolean
  can_write: boolean
  image_count: number
  owner_username?: string | null
  owner_display_name?: string | null
}

export interface AnnotationSourceImageItem {
  name: string
  has_annotation: boolean
  annotation_count: number
  size_bytes: number
  updated_at?: string | null
}

export interface AnnotationClassesData {
  selected_dataset: string
  available_datasets: string[]
  available_dataset_items: AnnotationDatasetItem[]
  classes: string[]
  class_templates: AnnotationClassTemplate[]
  class_advices: ClassAdviceData[]
  dataset_dir: string
  images_dir: string
  labels_dir: string
  source_pair_count: number
  source_image_count: number
  annotated_source_count: number
  source_images: AnnotationSourceImageItem[]
  train_pair_count: number
  val_pair_count: number
  selected_dataset_template_key?: string | null
  selected_dataset_is_public: boolean
  selected_dataset_is_official: boolean
  selected_dataset_owner_username?: string | null
  selected_dataset_owner_display_name?: string | null
  selected_dataset_can_write: boolean
}

export interface CreateDatasetPayload {
  dataset_name: string
  source_dataset?: string | null
  is_public?: boolean
  class_template_key?: string | null
}

export interface AugmentPayload {
  dataset_name: string
  copies?: number | null
  train_ratio?: number | null
  seed?: number | null
}

export interface AugmentData {
  dataset_name: string
  source_count: number
  augmented_count: number
  total_count: number
  train_count: number
  val_count: number
  raw_images_dir: string
  train_images_dir: string
  val_images_dir: string
}
