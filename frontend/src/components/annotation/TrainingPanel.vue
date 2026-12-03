<script setup lang="ts">
import { computed, ref, watch, type PropType } from 'vue'
import { ElMessage } from 'element-plus'
import type { TrainStartPayload, TrainTask } from '@/types/job'
import type { TrainingBaseModel } from '@/types/model'

const props = defineProps({
  bases: { type: Array as PropType<TrainingBaseModel[]>, default: () => [] },
  defaultBase: { type: String, default: '' },
  datasetName: { type: String, default: '' },
  task: { type: Object as PropType<TrainTask | null>, default: null },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits<{
  start: [payload: TrainStartPayload]
}>()

const baseModel = ref('')
const modelName = ref('')
const epochs = ref(30)
const imgsz = ref(640)
const trainRatio = ref(0.8)

watch(
  () => props.defaultBase,
  (value) => {
    if (!baseModel.value && value) {
      baseModel.value = value
    }
  },
  { immediate: true },
)

watch(
  () => props.bases,
  (list) => {
    if (!baseModel.value && list.length) {
      baseModel.value = props.defaultBase || list[0].name
    }
  },
  { immediate: true, deep: true },
)

const isRunning = computed(
  () => props.task?.status === 'queued' || props.task?.status === 'running',
)

const statusMeta = computed<{ label: string; type: 'success' | 'warning' | 'danger' | 'info' }>(
  () => {
    const status = props.task?.status ?? ''
    const map: Record<string, { label: string; type: 'success' | 'warning' | 'danger' | 'info' }> = {
      queued: { label: '排队中', type: 'info' },
      running: { label: '训练中', type: 'warning' },
      completed: { label: '已完成', type: 'success' },
      failed: { label: '失败', type: 'danger' },
      cancelled: { label: '已取消', type: 'info' },
      interrupted: { label: '已中断', type: 'danger' },
    }
    return map[status] ?? { label: status || '未开始', type: 'info' }
  },
)

const progressStatus = computed<'success' | 'exception' | undefined>(() => {
  if (props.task?.status === 'completed') {
    return 'success'
  }
  if (props.task?.status === 'failed') {
    return 'exception'
  }
  return undefined
})

function start(): void {
  if (!props.datasetName) {
    ElMessage.warning('请先选择数据集。')
    return
  }
  emit('start', {
    dataset_name: props.datasetName,
    base_model: baseModel.value || null,
    model_name: modelName.value.trim() || null,
    epochs: epochs.value,
    imgsz: imgsz.value,
    train_ratio: trainRatio.value,
  })
}

function formatMetric(value: number | null | undefined): string {
  if (value == null) {
    return '-'
  }
  return `${(value * 100).toFixed(1)}%`
}
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="panel-card">
    <template #header>
      <div class="card-header">
        <span>模型训练</span>
        <el-tag v-if="task" size="small" :type="statusMeta.type" effect="plain">
          {{ statusMeta.label }}
        </el-tag>
      </div>
    </template>

    <div class="form-grid">
      <label class="field">
        <span>基础模型</span>
        <el-select v-model="baseModel" style="width: 100%" :disabled="isRunning">
          <el-option
            v-for="item in bases"
            :key="item.name"
            :label="item.label"
            :value="item.name"
          />
        </el-select>
      </label>

      <label class="field">
        <span>输出模型名称（可选）</span>
        <el-input v-model="modelName" placeholder="留空则自动命名" :disabled="isRunning" />
      </label>

      <label class="field">
        <span>训练轮数</span>
        <el-input-number v-model="epochs" :min="1" :max="300" :disabled="isRunning" />
      </label>

      <label class="field">
        <span>图片尺寸</span>
        <el-input-number v-model="imgsz" :min="32" :max="1280" :step="32" :disabled="isRunning" />
      </label>

      <div class="field span-2">
        <span>训练集比例 {{ Math.round(trainRatio * 100) }}%</span>
        <el-slider v-model="trainRatio" :min="0.5" :max="0.95" :step="0.05" :disabled="isRunning" />
      </div>

      <el-button
        class="span-2"
        type="primary"
        :loading="loading"
        :disabled="isRunning || !datasetName"
        @click="start"
      >
        开始训练
      </el-button>
    </div>

    <template v-if="task">
      <el-divider />
      <div class="progress-block">
        <el-progress
          :percentage="Math.round(task.progress * 100)"
          :status="progressStatus"
          :stroke-width="12"
        />
        <div class="progress-meta">
          <span>{{ task.stage }}</span>
          <span v-if="task.current_epoch != null">
            Epoch {{ task.current_epoch }} / {{ task.total_epochs ?? '-' }}
          </span>
          <span v-if="task.eta_seconds != null">预计剩余 {{ task.eta_seconds }} 秒</span>
        </div>
        <p class="message">{{ task.message }}</p>
        <el-alert v-if="task.error" :title="task.error" type="error" :closable="false" show-icon />
      </div>

      <div v-if="task.result" class="result-block">
        <div class="metrics-grid">
          <div><span>precision</span><strong>{{ formatMetric(task.result.precision) }}</strong></div>
          <div><span>recall</span><strong>{{ formatMetric(task.result.recall) }}</strong></div>
          <div><span>mAP50</span><strong>{{ formatMetric(task.result.map50) }}</strong></div>
          <div><span>mAP50-95</span><strong>{{ formatMetric(task.result.map50_95) }}</strong></div>
          <div><span>训练 / 验证</span><strong>{{ task.result.train_count }} / {{ task.result.val_count }}</strong></div>
        </div>
        <p v-if="task.result.training_summary" class="summary">
          {{ task.result.training_summary }}
        </p>
        <ol v-if="task.result.training_advice.length" class="advice-list">
          <li v-for="(item, index) in task.result.training_advice" :key="index">{{ item }}</li>
        </ol>
      </div>
    </template>
  </el-card>
</template>

<style scoped>
.panel-card {
  min-height: 320px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  align-items: end;
}

.span-2 {
  grid-column: span 2;
}

.field {
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--text-soft);
}

.progress-block {
  display: grid;
  gap: 10px;
}

.progress-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12px;
  color: var(--text-soft);
}

.message {
  margin: 0;
  font-size: 13px;
  color: var(--text-muted);
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
  gap: 12px;
  margin-bottom: 12px;
}

.metrics-grid div {
  display: grid;
  gap: 4px;
}

.metrics-grid span {
  font-size: 12px;
  color: var(--text-soft);
}

.metrics-grid strong {
  font-size: 17px;
  color: var(--brand-green);
}

.summary {
  margin: 0 0 8px;
  line-height: 1.6;
}

.advice-list {
  margin: 0;
  padding-left: 20px;
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted);
  line-height: 1.6;
}

@media (max-width: 620px) {
  .form-grid {
    grid-template-columns: 1fr;
  }

  .span-2 {
    grid-column: span 1;
  }
}
</style>
