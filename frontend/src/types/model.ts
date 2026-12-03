export interface ModelAccessItem {
  name: string
  display_name?: string | null
  is_active: boolean
  is_public: boolean
  is_official: boolean
  can_manage: boolean
  owner_username?: string | null
  owner_display_name?: string | null
}

export interface ModelsData {
  current_model: string | null
  available_models: string[]
  available_model_items: ModelAccessItem[]
}

export interface TrainingBaseModel {
  name: string
  label: string
  description: string
}

export interface TrainingBasesData {
  models: TrainingBaseModel[]
  default_model: string
}

export interface UploadModelPayload {
  file: File
  labels?: File | null
  metadata?: File | null
  activate: boolean
  isPublic: boolean
  displayName?: string | null
}

export interface ManagedModelItem {
  name: string
  display_name?: string | null
  size_bytes: number
  uploaded_at?: string | null
  has_labels: boolean
  has_metadata: boolean
  is_active: boolean
  is_public: boolean
  is_official: boolean
  can_manage: boolean
  owner_username?: string | null
  owner_display_name?: string | null
}
