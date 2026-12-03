import type { Router } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

export function installGuards(router: Router): void {
  router.beforeEach(async (to) => {
    const auth = useAuthStore()

    if (auth.token && auth.status === 'idle') {
      await auth.hydrate()
    }

    if (to.path === '/recognize-popout') {
      document.title = '识别画面'
      return true
    }

    if (to.meta.requiresAuth && !auth.isAuthenticated) {
      return { path: '/login', query: { redirect: to.fullPath } }
    }

    if (to.path === '/login' && auth.isAuthenticated) {
      return '/recognize'
    }

    if (to.meta.requiresAdmin && !auth.isAdmin) {
      return '/recognize'
    }

    document.title = `植物病害识别平台 - ${String(to.meta.title ?? '首页')}`
    return true
  })
}
