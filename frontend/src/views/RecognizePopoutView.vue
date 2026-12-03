<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import RecognitionCanvas from '@/components/recognize/RecognitionCanvas.vue'
import type { PopoutPayload } from '@/composables/useRecognition'

const payload = ref<PopoutPayload | null>(null)
let channel: BroadcastChannel | null = null

onMounted(() => {
  channel = new BroadcastChannel('plant-recognize-popout')
  channel.onmessage = (event) => {
    const data = event.data
    if (data && typeof data === 'object' && !data.type) {
      payload.value = data as PopoutPayload
    }
  }
  channel.postMessage({ type: 'hello' })
})

onBeforeUnmount(() => {
  channel?.close()
  channel = null
})

function closeWindow(): void {
  window.close()
}
</script>

<template>
  <div class="popout">
    <header class="popout-header">
      <div>
        <p class="kicker">识别画面</p>
        <h1>{{ payload?.label || '等待识别' }}</h1>
      </div>
      <div class="header-right">
        <el-tag v-if="payload" type="success" effect="dark">
          {{ (payload.confidence * 100).toFixed(1) }}%
        </el-tag>
        <el-button size="small" @click="closeWindow">关闭</el-button>
      </div>
    </header>

    <RecognitionCanvas
      class="popout-canvas"
      fill
      :image-url="payload?.image ?? null"
      :detections="payload?.detections ?? []"
      :heatmap="payload?.heatmap ?? false"
    />

    <p v-if="!payload" class="hint">
      请回到工作台完成一次识别，或保持主窗口开启。
    </p>
  </div>
</template>

<style scoped>
.popout {
  height: 100vh;
  padding: 18px;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  gap: 12px;
  box-sizing: border-box;
  background: var(--color-glass-scene);
  color: rgba(255, 255, 255, 0.92);
}

.popout-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.kicker {
  margin: 0 0 4px;
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.6);
}

.popout-header h1 {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.025em;
  font-family: var(--font-sans);
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.popout-canvas {
  align-self: center;
  border-color: rgba(255, 255, 255, 0.16);
}

.hint {
  margin: 0;
  text-align: center;
  color: rgba(255, 255, 255, 0.6);
  font-size: 13px;
}
</style>
