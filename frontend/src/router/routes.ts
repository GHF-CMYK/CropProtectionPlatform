import type { RouteRecordRaw } from 'vue-router'

export const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '登录' },
  },
  {
    path: '/recognize-popout',
    name: 'recognize-popout',
    component: () => import('@/views/RecognizePopoutView.vue'),
    meta: { title: '识别画面' },
  },
  {
    path: '/',
    component: () => import('@/views/WorkbenchView.vue'),
    redirect: '/recognize',
    meta: { requiresAuth: true },
    children: [
      {
        path: 'recognize',
        name: 'recognize',
        component: () => import('@/views/RecognizeView.vue'),
        meta: { requiresAuth: true, title: '病害识别' },
      },
      {
        path: 'annotation',
        name: 'annotation',
        component: () => import('@/views/AnnotationView.vue'),
        meta: { requiresAuth: true, title: '标注与训练' },
      },
      {
        path: 'models',
        name: 'models',
        component: () => import('@/views/ModelsView.vue'),
        meta: { requiresAuth: true, title: '模型资产' },
      },
      {
        path: 'admin',
        name: 'admin',
        component: () => import('@/views/AdminView.vue'),
        meta: { requiresAuth: true, requiresAdmin: true, title: '平台管理' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/recognize',
  },
]
