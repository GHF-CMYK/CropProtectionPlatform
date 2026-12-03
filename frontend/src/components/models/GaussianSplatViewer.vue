<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

type Vec3 = [number, number, number]

const props = withDefaults(
  defineProps<{
    src: string
    height?: number
    cameraUp?: Vec3
    cameraPosition?: Vec3
    cameraLookAt?: Vec3
  }>(),
  {
    height: 300,
    cameraUp: () => [0, -1, 0],
    cameraPosition: () => [0.5, -0.3, 1.2],
    cameraLookAt: () => [0, 0.03, 0],
  },
)

const host = ref<HTMLDivElement | null>(null)
const loading = ref(true)
const failed = ref(false)

let viewer: import('@mkkellogg/gaussian-splats-3d').Viewer | null = null
let cancelled = false

onMounted(async () => {
  if (!host.value) {
    return
  }

  try {
    const GaussianSplats3D = await import('@mkkellogg/gaussian-splats-3d')
    if (cancelled || !host.value) {
      return
    }

    const instance = new GaussianSplats3D.Viewer({
      rootElement: host.value,
      cameraUp: [...props.cameraUp],
      initialCameraPosition: [...props.cameraPosition],
      initialCameraLookAt: [...props.cameraLookAt],
      useBuiltInControls: true,
      selfDrivenMode: true,
      sharedMemoryForWorkers: false,
      gpuAcceleratedSort: false,
    })

    await instance.addSplatScene(props.src, {
      splatAlphaRemovalThreshold: 5,
      showLoadingUI: false,
    })

    if (cancelled) {
      void instance.dispose()
      return
    }

    instance.start()
    viewer = instance
    loading.value = false
  } catch (err) {
    failed.value = true
    loading.value = false
    console.error('[GaussianSplatViewer] failed to load scene', err)
  }
})

onBeforeUnmount(() => {
  cancelled = true
  const instance = viewer
  viewer = null
  if (instance) {
    void instance.dispose().catch(() => undefined)
  }
})
</script>

<template>
  <div
    ref="host"
    class="splat-viewer"
    :style="{ height: `${props.height}px` }"
    role="img"
    aria-label="3D 高斯泼溅植株模型，可拖动旋转查看"
  >
    <div v-if="loading" class="splat-overlay">
      <span class="splat-spinner" aria-hidden="true"></span>
      <span>正在加载 3D 植株…</span>
    </div>
    <div v-else-if="failed" class="splat-overlay splat-failed">3D 预览加载失败</div>
  </div>
</template>

<style scoped>
.splat-viewer {
  position: relative;
  width: 100%;
  overflow: hidden;
  border-radius: 16px;
  background:
    radial-gradient(circle at 50% 30%, rgba(255, 255, 255, 0.94), rgba(223, 234, 229, 0.92) 68%),
    #e7efec;
  cursor: grab;
  touch-action: none;
}

.splat-viewer:active {
  cursor: grabbing;
}

.splat-viewer :deep(canvas) {
  display: block;
}

.splat-overlay {
  position: absolute;
  inset: 0;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  background: rgba(231, 239, 236, 0.86);
  color: var(--text-soft);
  font-size: 13px;
  backdrop-filter: blur(2px);
}

.splat-spinner {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: 2px solid rgba(85, 123, 121, 0.25);
  border-top-color: var(--color-focus);
  animation: splat-spin 0.9s linear infinite;
}

.splat-failed {
  color: #b04a4a;
}

@keyframes splat-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
