<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import SideNav from '@/components/layout/SideNav.vue'
import { useAuthStore } from '@/stores/auth'
import type { SideNavItem } from '@/types/nav'

const auth = useAuthStore()
const router = useRouter()

const navItems = computed<SideNavItem[]>(() => {
  const items: SideNavItem[] = [
    { to: '/recognize', label: '病害识别', desc: '上传、摄像头、录屏' },
    { to: '/annotation', label: '标注与训练', desc: '数据集、框标注、增强与训练' },
    { to: '/models', label: '模型资产', desc: '模型上传、切换、下载与删除' },
  ]
  if (auth.isAdmin) {
    items.push({ to: '/admin', label: '平台管理', desc: '用户、资源与增强脚本治理' })
  }
  return items
})

const username = computed(
  () => auth.user?.display_name || auth.user?.username || '未登录用户',
)

async function handleLogout(): Promise<void> {
  await auth.logout()
  await router.replace('/login')
}
</script>

<template>
  <div class="layout-shell">
    <SideNav
      :items="navItems"
      :username="username"
      :is-admin="auth.isAdmin"
      @logout="handleLogout"
    />

    <section class="main-area">
      <main class="view-area">
        <router-view />
      </main>
    </section>
  </div>
</template>

<style scoped>
.layout-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  width: 100%;
  overflow-x: hidden;
  align-items: stretch;
}

.main-area {
  padding: 14px 20px;
  min-width: 0;
}

.view-area {
  padding-top: 0;
  min-width: 0;
}

@media (max-width: 1080px) {
  .layout-shell {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .main-area {
    padding: 10px 12px 24px;
  }
}
</style>
