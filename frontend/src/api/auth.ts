import { request } from './http'
import type { AuthSessionData } from '@/types/auth'

export const authApi = {
  login(username: string, password: string): Promise<AuthSessionData> {
    return request<AuthSessionData>({
      url: '/auth/login',
      method: 'post',
      data: { username, password },
    })
  },

  register(username: string, password: string): Promise<AuthSessionData> {
    return request<AuthSessionData>({
      url: '/auth/register',
      method: 'post',
      data: { username, password },
    })
  },

  session(): Promise<AuthSessionData> {
    return request<AuthSessionData>({ url: '/auth/session', method: 'get' })
  },

  logout(): Promise<{ success: boolean }> {
    return request<{ success: boolean }>({ url: '/auth/logout', method: 'post' })
  },
}
