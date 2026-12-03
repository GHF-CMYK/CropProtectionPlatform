<script setup lang="ts">
import { ref, type Component, type PropType } from 'vue'
import { Monitor, PictureFilled, VideoCamera } from '@element-plus/icons-vue'
import type { SourceMode } from '@/types/recognition'

const props = defineProps({
  mode: { type: String as PropType<SourceMode>, default: 'upload' },
  fileName: { type: String as PropType<string | null>, default: null },
})

const emit = defineEmits<{
  'update:mode': [value: SourceMode]
  file: [value: File]
}>()

const fileInput = ref<HTMLInputElement | null>(null)

const modes: { value: SourceMode; label: string; hint: string; icon: Component }[] = [
  { value: 'upload', label: '上传图片', hint: '本地叶片图片', icon: PictureFilled },
  { value: 'camera', label: '摄像头', hint: '实时拍摄识别', icon: VideoCamera },
  { value: 'screen', label: '屏幕共享', hint: '识别屏幕画面', icon: Monitor },
]

function select(mode: SourceMode): void {
  emit('update:mode', mode)
  if (mode === 'upload') {
    fileInput.value?.click()
  }
}

function onChange(event: Event): void {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) {
    emit('file', file)
  }
  input.value = ''
}

function chooseFile(): void {
  fileInput.value?.click()
}
</script>

<template>
  <div class="source-picker">
    <div class="mode-grid">
      <button
        v-for="item in modes"
        :key="item.value"
        type="button"
        class="mode-button"
        :class="{ active: props.mode === item.value }"
        @click="select(item.value)"
      >
        <span class="mode-icon">
          <el-icon><component :is="item.icon" /></el-icon>
        </span>
        <strong>{{ item.label }}</strong>
        <small>{{ item.hint }}</small>
      </button>
    </div>

    <input ref="fileInput" class="hidden-input" type="file" accept="image/*" @change="onChange" />

    <div v-if="mode === 'upload'" class="file-row">
      <el-button class="file-button" @click="chooseFile">选择图片</el-button>
      <span class="file-name">{{ fileName || '未选择图片' }}</span>
    </div>
    <p v-else class="hint">
      点击上方按钮启动{{ mode === 'camera' ? '摄像头' : '屏幕共享' }}，然后在画面就绪后开始识别。
    </p>
  </div>
</template>

<style scoped>
.source-picker {
  display: grid;
  gap: 12px;
}

.mode-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
}

.mode-button {
  position: relative;
  display: grid;
  justify-items: center;
  gap: 4px;
  padding: 10px 6px 8px;
  border: 1px solid transparent;
  border-radius: 16px;
  background: transparent;
  text-align: center;
  color: var(--text-muted);
  transition: transform 0.22s ease, box-shadow 0.22s ease, background 0.22s ease;
}

.mode-button:hover {
  background: rgba(85, 123, 121, 0.07);
}

.mode-button:active {
  transform: scale(0.96);
}

.mode-icon {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 11px;
  background: rgba(85, 123, 121, 0.12);
  color: var(--color-focus);
  font-size: 18px;
  transition: background 110ms ease, color 110ms ease;
}

.mode-button strong {
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.mode-button small {
  font-size: 11.5px;
  color: var(--text-soft);
  line-height: 1.35;
}

.mode-button.active {
  border-color: rgba(255, 255, 255, 0.14);
  background: linear-gradient(160deg, #25414a, #1b323a);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.24);
}

.mode-button.active .mode-icon {
  background: rgba(255, 255, 255, 0.14);
  color: #ffffff;
}

.mode-button.active strong {
  color: #ffffff;
}

.mode-button.active small {
  color: rgba(255, 255, 255, 0.7);
}

.hidden-input {
  display: none;
}

.file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 0 2px;
}

.file-button {
  --el-button-size: 34px;
  font-size: 14px;
}

.file-name {
  font-size: 14px;
  color: var(--text-soft);
  word-break: break-all;
}

.hint {
  margin: 0;
  padding: 0 2px;
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-soft);
}
</style>
