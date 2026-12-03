export type UserRole = 'admin' | 'user'

export interface UserProfile {
  id: number
  username: string
  display_name: string
  role: UserRole
  dataset_count: number
  model_count: number
  is_disabled: boolean
  is_flagged: boolean
}

export interface AuthSessionData {
  token: string | null
  user: UserProfile
}
