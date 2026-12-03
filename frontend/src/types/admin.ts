import type { UserProfile } from './auth'
import type { ManagedModelItem } from './model'

export interface ManagedDatasetItem {
  name: string
  uploaded_at?: string | null
  is_public: boolean
  is_official: boolean
  can_manage: boolean
  owner_username?: string | null
  owner_display_name?: string | null
}

export interface ManagedAugmentationItem {
  name: string
  size_bytes: number
  uploaded_at?: string | null
  is_active: boolean
  is_builtin: boolean
  display_name?: string | null
  version?: string | null
  description?: string | null
  dataset_types: string[]
  author?: string | null
}

export interface AdminConsoleData {
  current_user: UserProfile
  current_model?: string | null
  available_models: string[]
  managed_models: ManagedModelItem[]
  managed_datasets: ManagedDatasetItem[]
  builtin_augmentation_script?: string | null
  active_augmentation_script?: string | null
  builtin_augmentation_item?: ManagedAugmentationItem | null
  managed_augmentation_scripts: ManagedAugmentationItem[]
}

export interface UsersData {
  current_user: UserProfile
  users: UserProfile[]
}

export interface AdminUploadModelPayload {
  file: File
  labels?: File | null
  metadata?: File | null
  activate: boolean
  isPublic: boolean
  displayName?: string | null
}

export interface AdminUploadDatasetPayload {
  file: File
  datasetName?: string | null
  isPublic: boolean
}

export interface AdminUploadAugmentationPayload {
  file: File
  activate: boolean
  displayName?: string | null
  version?: string | null
  datasetTypes?: string | null
  description?: string | null
  author?: string | null
}
