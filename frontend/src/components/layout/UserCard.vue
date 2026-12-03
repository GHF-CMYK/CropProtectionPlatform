<script setup lang="ts">
defineProps<{
  username: string
  isAdmin: boolean
}>()

defineEmits<{
  logout: []
}>()
</script>

<template>
  <div class="user-card">
    <p>{{ username }}</p>
    <span>{{ isAdmin ? '管理员身份已启用' : '普通用户工作区' }}</span>
  </div>
  <button class="logout-btn" type="button" @click="$emit('logout')">退出登录</button>
</template>

<style scoped>
.user-card {
  padding: 0 2px 8px;
}

.user-card p,
.user-card span {
  margin: 0;
}

.user-card p {
  font-weight: 600;
  margin-bottom: 6px;
}

.user-card span {
  font-size: 13px;
  color: var(--text-soft);
}

.logout-btn {
  width: 100%;
  min-height: 44px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.7);
  padding: 11px 14px;
  background: rgba(255, 255, 255, 0.66);
  color: var(--text);
  font-weight: 500;
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.78);
  backdrop-filter: blur(12px);
  transition:
    background 110ms ease,
    transform 110ms ease;
}

.logout-btn:hover {
  background: rgba(255, 255, 255, 0.9);
}

.logout-btn:active {
  transform: scale(0.96);
}
</style>
