<script setup lang="ts">
import UserCard from './UserCard.vue'
import type { SideNavItem } from '@/types/nav'

defineProps<{
  items: SideNavItem[]
  username: string
  isAdmin: boolean
}>()

defineEmits<{
  logout: []
}>()
</script>

<template>
  <aside class="sidebar">
    <div class="brand-block">
      <p class="brand-kicker">Plant Desk</p>
      <h1>植物病害识别</h1>
    </div>

    <nav class="nav-list">
      <router-link v-for="item in items" :key="item.to" :to="item.to" class="nav-item">
        <span class="nav-copy">
          <span class="nav-title">{{ item.label }}</span>
          <small>{{ item.desc }}</small>
        </span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <UserCard :username="username" :is-admin="isAdmin" @logout="$emit('logout')" />
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  left: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  padding: 28px 24px 24px;
  background: linear-gradient(180deg, #dfece7 0%, #e9f1ed 48%, #f0f4f1 100%);
  color: var(--brand-green);
  border: 0;
  border-right: 1px solid rgba(32, 41, 41, 0.08);
  border-radius: 0;
  box-shadow: none;
  min-width: 236px;
  max-width: 272px;
  width: 250px;
  align-self: stretch;
}

.brand-block {
  padding: 0 4px 18px;
  border-bottom: 1px solid rgba(32, 41, 41, 0.12);
}

.brand-kicker {
  margin: 0 0 10px;
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  color: var(--color-focus);
}

.brand-block h1 {
  margin: 0 0 18px;
  font-size: 28px;
  font-weight: 600;
  line-height: 1.18;
  letter-spacing: -0.035em;
  white-space: nowrap;
  font-family: var(--font-sans);
  color: var(--text);
}

.nav-list {
  flex: 0 0 auto;
  display: grid;
  margin: 26px 0 0;
  gap: 4px;
  align-content: start;
}

.nav-item {
  position: relative;
  display: grid;
  align-items: center;
  padding: 13px 14px;
  border-radius: 999px;
  text-decoration: none;
  color: var(--text);
  background: transparent;
  transition:
    background 110ms ease,
    color 110ms ease,
    transform 420ms var(--ease-liquid);
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.58);
}

.nav-item:active {
  transform: scale(0.98);
}

.nav-item.router-link-active {
  background: linear-gradient(160deg, #25414a, #1d343b);
  color: #ffffff;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 8px 20px rgba(19, 37, 41, 0.14);
}

.nav-item.router-link-active small {
  color: rgba(255, 255, 255, 0.7);
}

.nav-item.router-link-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 4px;
  height: 56%;
  border-radius: 999px;
  background: var(--color-glass-mist);
}

.nav-copy {
  display: grid;
  gap: 4px;
  min-width: 0;
}

.nav-title {
  display: block;
  font-size: 18px;
  font-weight: 600;
}

.nav-item small {
  display: -webkit-box;
  line-height: 1.5;
  color: var(--text-soft);
  font-size: 13px;
  overflow: hidden;
  -webkit-box-orient: vertical;
}

.sidebar-footer {
  margin-top: auto;
  display: grid;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid rgba(32, 41, 41, 0.1);
}

@media (max-width: 1080px) {
  .sidebar {
    position: static;
    min-height: auto;
    height: auto;
    width: 100%;
    max-width: none;
    border-right: 0;
    border-bottom: 1px solid rgba(32, 41, 41, 0.08);
  }

  .nav-list {
    margin: 16px 0;
  }
}

@media (max-width: 720px) {
  .sidebar {
    padding: 12px 14px 10px;
  }

  .brand-block {
    padding-bottom: 10px;
  }

  .brand-kicker {
    display: none;
  }

  .brand-block h1 {
    margin: 0;
    font-size: 20px;
  }

  .nav-list {
    display: flex;
    gap: 6px;
    margin: 10px 0;
    padding-bottom: 2px;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .nav-list::-webkit-scrollbar {
    display: none;
  }

  .nav-item {
    flex: 0 0 auto;
    padding: 8px 14px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.5);
  }

  .nav-item.router-link-active::before {
    display: none;
  }

  .nav-title {
    font-size: 14px;
  }

  .nav-item small {
    display: none;
  }

  .sidebar-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding-top: 8px;
  }

  .sidebar-footer :deep(.user-card) {
    padding: 0;
  }

  .sidebar-footer :deep(.user-card p) {
    margin: 0;
    font-size: 14px;
  }

  .sidebar-footer :deep(.user-card span) {
    display: none;
  }

  .sidebar-footer :deep(.logout-btn) {
    width: auto;
    min-height: 36px;
    padding: 6px 14px;
  }
}
</style>
