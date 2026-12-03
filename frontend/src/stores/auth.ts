import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { authApi } from '@/api/auth'
import type { AuthSessionData, UserProfile } from '@/types/auth'

const TOKEN_KEY = 'token'
export type AuthStatus = 'idle' | 'loading' | 'authenticated' | 'anonymous'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(localStorage.getItem(TOKEN_KEY) ?? '')
  const user = ref<UserProfile | null>(null)
  const status = ref<AuthStatus>('idle')

  const isAuthenticated = computed(() => Boolean(token.value && user.value))
  const isAdmin = computed(() => user.value?.role === 'admin')

  function setToken(value: string): void {
    token.value = value
    if (value) {
      localStorage.setItem(TOKEN_KEY, value)
    } else {
      localStorage.removeItem(TOKEN_KEY)
    }
  }

  function setAuth(data: AuthSessionData): void {
    if (!data.token) {
      throw new Error('登录响应缺少 token。')
    }
    setToken(data.token)
    user.value = data.user
    status.value = 'authenticated'
  }

  function reset(): void {
    setToken('')
    user.value = null
    status.value = 'anonymous'
  }

  async function hydrate(): Promise<boolean> {
    if (!token.value) {
      status.value = 'anonymous'
      return false
    }
    status.value = 'loading'
    try {
      const data = await authApi.session()
      user.value = data.user
      status.value = 'authenticated'
      return true
    } catch {
      reset()
      return false
    }
  }

  async function login(username: string, password: string): Promise<UserProfile> {
    const data = await authApi.login(username, password)
    setAuth(data)
    return data.user
  }

  async function register(username: string, password: string): Promise<UserProfile> {
    const data = await authApi.register(username, password)
    setAuth(data)
    return data.user
  }

  async function logout(): Promise<void> {
    try {
      await authApi.logout()
    } finally {
      reset()
    }
  }

  return {
    token,
    user,
    status,
    isAuthenticated,
    isAdmin,
    setAuth,
    reset,
    hydrate,
    login,
    register,
    logout,
  }
})
