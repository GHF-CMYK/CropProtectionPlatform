<script setup lang="ts">
import type { PropType } from 'vue'
import type { ModelAccessItem } from '@/types/model'

defineProps({
  models: { type: Array as PropType<ModelAccessItem[]>, default: () => [] },
  modelName: { type: String, default: '' },
  confidence: { type: Number, default: 0.25 },
  heatmap: { type: Boolean, default: false },
  realtime: { type: Boolean, default: false },
  recording: { type: Boolean, default: false },
  fps: { type: Number, default: 2 },
  loading: { type: Boolean, default: false },
  hasSource: { type: Boolean, default: false },
  canRealtime: { type: Boolean, default: false },
})

const emit = defineEmits<{
  'update:modelName': [value: string]
  'update:confidence': [value: number]
  'update:heatmap': [value: boolean]
  'update:fps': [value: number]
  recognize: []
  attention: []
  'toggle-realtime': []
  'toggle-recording': []
  popout: []
}>()

function onModel(value: string): void {
  emit('update:modelName', value)
}

function onConfidence(value: number | number[]): void {
  emit('update:confidence', Array.isArray(value) ? value[0] : value)
}

function onSwitch(value: string | number | boolean): void {
  emit('update:heatmap', Boolean(value))
}

function onFps(value: number | number[]): void {
  emit('update:fps', Array.isArray(value) ? value[0] : value)
}
</script>

<template>
  <div class="controls">
    <label class="field">
      <span>识别模型</span>
      <el-select
        :model-value="modelName"
        :disabled="!models.length"
        placeholder="暂无可用模型"
        style="width: 100%"
        @update:model-value="onModel"
      >
        <el-option
          v-for="item in models"
          :key="item.name"
          :label="item.display_name || item.name"
          :value="item.name"
        />
      </el-select>
    </label>

    <div class="field">
      <span>置信度 {{ Math.round(confidence * 100) }}%</span>
      <el-slider
        :model-value="confidence"
        :min="0.05"
        :max="0.95"
        :step="0.05"
        @update:model-value="onConfidence"
      />
    </div>

    <div class="switch-row">
      <el-switch :model-value="heatmap" size="large" @update:model-value="onSwitch" />
      <span>热力图叠加</span>
    </div>

    <div v-if="canRealtime" class="field">
      <span>目标帧率 {{ fps }} FPS</span>
      <el-slider
        :model-value="fps"
        :min="1"
        :max="8"
        :step="1"
        @update:model-value="onFps"
      />
    </div>

    <div class="button-grid">
      <el-button type="primary" :loading="loading" :disabled="!hasSource" @click="emit('recognize')">
        开始识别
      </el-button>
      <el-button :loading="loading" :disabled="!hasSource" @click="emit('attention')">
        注意力快照
      </el-button>
      <el-button
        v-if="canRealtime"
        :type="realtime ? 'danger' : 'success'"
        plain
        @click="emit('toggle-realtime')"
      >
        {{ realtime ? '停止实时' : '开始实时' }}
      </el-button>
      <el-button
        v-if="canRealtime"
        :type="recording ? 'danger' : 'info'"
        plain
        @click="emit('toggle-recording')"
      >
        {{ recording ? '停止录制' : '开始录制' }}
      </el-button>
      <el-button plain @click="emit('popout')">独立窗口</el-button>
    </div>
  </div>
</template>

<style scoped>
.controls {
  display: grid;
  gap: 10px;
}

.controls :deep(.el-select__wrapper) {
  min-height: 40px;
  font-size: 15px;
  border-radius: 12px;
}

.controls :deep(.el-select__selected-item),
.controls :deep(.el-select__placeholder) {
  font-size: 15px;
}

.field {
  display: grid;
  gap: 7px;
  padding: 0 2px;
  font-size: 15px;
  color: var(--text-soft);
}

.field > span {
  font-weight: 600;
  color: var(--text);
}

.field :deep(.el-slider) {
  --el-slider-height: 6px;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 2px;
  color: var(--text-soft);
  font-size: 15px;
}

.button-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 2px;
  --el-button-size: 42px;
}

.button-grid :deep(.el-button) {
  margin-left: 0;
  width: 100%;
  font-size: 15px;
  border-radius: 14px;
}

.button-grid :deep(.el-button--primary) {
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.2), inset 0 1px 0 rgba(255, 255, 255, 0.28);
}

.button-grid :deep(.el-button:last-child) {
  grid-column: 1 / -1;
}
</style>
