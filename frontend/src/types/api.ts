export interface ApiEnvelope<T> {
  success: boolean
  message: string
  data: T | null
  detail?: unknown
}

export interface ApiErrorBody {
  success?: boolean
  message?: string
  detail?: unknown
  data?: null
}

export interface PageResult<T> {
  items: T[]
  total: number
  page: number
  pageSize: number
}
