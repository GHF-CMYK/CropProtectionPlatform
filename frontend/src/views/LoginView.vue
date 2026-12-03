<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()

const isLogin = ref(true)
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

const heading = computed(() => (isLogin.value ? '登录工作台' : '创建新账号'))
const description = computed(() =>
  isLogin.value ? '可使用现有账号进行体验' : '注册后将自动进入识别工作区。',
)

function switchMode(value: boolean): void {
  isLogin.value = value
  error.value = ''
}

async function handleSubmit(): Promise<void> {
  error.value = ''
  const account = username.value.trim()
  if (!account || !password.value) {
    error.value = '请输入用户名和密码。'
    return
  }

  loading.value = true
  try {
    if (isLogin.value) {
      await auth.login(account, password.value)
    } else {
      await auth.register(account, password.value)
    }
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/recognize'
    await router.replace(redirect)
  } catch (err) {
    error.value = err instanceof Error ? err.message : '提交失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <section class="login-shell">
      <section class="auth-panel">
        <div class="panel-header">
          <p class="eyebrow">欢迎回来</p>
          <h2>{{ heading }}</h2>
          <p>{{ description }}</p>
        </div>

        <div class="tab-row">
          <button :class="{ active: isLogin }" type="button" @click="switchMode(true)">登录</button>
          <button :class="{ active: !isLogin }" type="button" @click="switchMode(false)">注册</button>
        </div>

        <form class="auth-form" autocomplete="off" @submit.prevent="handleSubmit">
          <label>
            <span>用户名</span>
            <el-input
              v-model="username"
              size="large"
              placeholder="请输入用户名"
              autocomplete="username"
            />
          </label>

          <label>
            <span>密码</span>
            <el-input
              v-model="password"
              size="large"
              type="password"
              show-password
              placeholder="请输入密码"
              autocomplete="current-password"
            />
          </label>

          <el-alert
            v-if="error"
            class="message"
            :title="error"
            type="error"
            :closable="false"
            show-icon
          />

          <el-button
            class="submit-btn"
            type="primary"
            size="large"
            native-type="submit"
            :loading="loading"
          >
            {{ loading ? '正在处理...' : isLogin ? '进入工作台' : '创建并进入' }}
          </el-button>
        </form>
      </section>
    </section>
  </div>
</template>

<style scoped>
.login-page {
  position: relative;
  isolation: isolate;
  min-height: 100svh;
  width: 100%;
  display: grid;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  overflow: hidden;
  background:
    radial-gradient(circle at 18% 18%, rgba(85, 123, 121, 0.12), transparent 30%),
    radial-gradient(circle at 86% 76%, rgba(37, 65, 74, 0.1), transparent 32%),
    var(--color-paper);
}

.login-page::before,
.login-page::after {
  content: '';
  position: absolute;
  z-index: -1;
  border-radius: 999px;
  background: rgba(228, 239, 235, 0.5);
  filter: blur(2px);
}

.login-page::before {
  width: 440px;
  height: 440px;
  left: -160px;
  bottom: -180px;
}

.login-page::after {
  width: 300px;
  height: 300px;
  right: -90px;
  top: -110px;
}

.login-shell {
  width: 900px;
  max-width: 100%;
  display: grid;
  border-radius: 24px;
  border: 1px solid rgba(32, 41, 41, 0.1);
  overflow: hidden;
  background: var(--panel);
  box-shadow: 0 16px 40px rgba(19, 37, 41, 0.18), inset 0 1px 0 rgba(255, 255, 255, 0.78);
}

.auth-panel {
  position: relative;
  overflow: hidden;
  display: grid;
  align-content: center;
  padding: clamp(54px, 6.5vw, 108px);
  background: var(--panel);
}

.eyebrow {
  margin: 0 0 12px;
  font-size: 15px;
  font-weight: 500;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  color: var(--color-focus);
}

.panel-header h2 {
  margin: 0 0 12px;
  font-size: clamp(38px, 4.2vw, 56px);
  font-weight: 500;
  letter-spacing: -0.045em;
  color: var(--text);
}

.panel-header p:last-child {
  margin: 0 0 30px;
  font-size: 17px;
  color: var(--text-muted);
  line-height: 1.7;
}

.tab-row {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  padding: 8px;
  border-radius: 999px;
  background: rgba(85, 123, 121, 0.1);
  margin-bottom: 32px;
  border: 1px solid rgba(85, 123, 121, 0.14);
}

.tab-row button {
  border: 0;
  background: transparent;
  color: var(--text-muted);
  border-radius: 999px;
  padding: 17px 20px;
  font-size: 16px;
  transition: background 110ms ease, color 110ms ease, transform 110ms ease;
}

.tab-row button:active {
  transform: scale(0.96);
}

.tab-row button.active {
  background: rgba(255, 255, 255, 0.86);
  color: var(--text);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.78);
}

.auth-form {
  display: grid;
  gap: 22px;
}

.auth-form label span {
  display: block;
  margin-bottom: 10px;
  font-size: 16px;
  color: var(--text-muted);
}

.auth-form :deep(.el-input__wrapper) {
  padding: 16px 22px;
  border-radius: 16px;
  background: #ffffff;
}

.auth-form :deep(.el-input__inner) {
  font-size: 17px;
}

.submit-btn {
  margin-top: 10px;
  width: 100%;
  border-radius: 999px;
  padding: 24px 20px;
  font-weight: 600;
  font-size: 18px;
}

.message {
  margin-top: 2px;
}

@media (max-width: 860px) {
  .login-page {
    padding: 22px;
    overflow-y: auto;
  }
}

@media (max-width: 560px) {
  .login-page {
    padding: 14px;
  }

  .login-shell {
    border-radius: 28px;
  }

  .auth-panel {
    padding: 34px 22px;
  }
}
</style>
