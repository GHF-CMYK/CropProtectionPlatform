import axios, { AxiosError, type AxiosRequestConfig } from 'axios'
import type { ApiEnvelope, ApiErrorBody } from '@/types/api'

export class HttpError extends Error {
  readonly status: number
  readonly detail: unknown

  constructor(message: string, status = 0, detail: unknown = null) {
    super(message)
    this.name = 'HttpError'
    this.status = status
    this.detail = detail
  }
}

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  timeout: 30_000,
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers = config.headers ?? {}
    ;(config.headers as Record<string, string>)['X-Auth-Token'] = token
  }
  return config
})

function notifyAuthExpired(): void {
  localStorage.removeItem('token')
  window.dispatchEvent(new Event('auth:expired'))
}

http.interceptors.response.use(
  (response) => {
    if (response.config.responseType === 'blob') {
      return response
    }
    const payload = response.data as ApiEnvelope<unknown> | undefined
    if (payload && typeof payload === 'object' && 'success' in payload) {
      if (!payload.success) {
        throw new HttpError(payload.message || '请求失败。', response.status, payload.detail)
      }
      return payload.data as unknown as never
    }
    return response.data as unknown as never
  },
  (error: AxiosError<ApiErrorBody>) => {
    const status = error.response?.status ?? 0
    if (status === 401) {
      notifyAuthExpired()
    }
    const body = error.response?.data
    const detail = body?.detail
    const message =
      (typeof body?.message === 'string' && body.message) ||
      (typeof detail === 'string' && detail) ||
      (error.code === 'ECONNABORTED' ? '请求超时，请稍后重试。' : '') ||
      (status ? `请求失败（${status}）。` : '网络连接失败，请检查后端服务。')
    return Promise.reject(new HttpError(message, status, detail ?? null))
  },
)

export async function request<T>(config: AxiosRequestConfig): Promise<T> {
  const result = await http.request(config)
  return result as unknown as T
}

export async function downloadBlob(
  url: string,
  config: AxiosRequestConfig = {},
): Promise<Blob> {
  const response = await http.get(url, { ...config, responseType: 'blob' })
  const value = response as unknown as { data?: Blob } | Blob
  return value instanceof Blob ? value : (value.data as Blob)
}

export default http
