<script setup lang="ts">
import { ref, type PropType } from 'vue'
import { ElMessage } from 'element-plus'
import type { AugmentData, AugmentPayload } from '@/types/dataset'

const props = defineProps({
  datasetName: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  result: { type: Object as PropType<AugmentData | null>, default: null },
})

const emit = defineEmits<{
  run: [payload: AugmentPayload]
}>()

const copies = ref(3)
const trainRatio = ref(0.8)
const seed = ref(42)

function run(): void {
  if (!props.datasetName) {
    ElMessage.warning('请先选择数据集。')
    return
  }
  emit('run', {
    dataset_name: props.datasetName,
    copies: copies.value,
    train_ratio: trainRatio.value,
    seed: seed.value,
  })
}
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="panel-card">
    <template #header>
      <div class="card-header">
        <span>数据增强与划分</span>
        <el-tag size="small" effect="plain">{{ datasetName || '未选择数据集' }}</el-tag>
      </div>
    </template>

    <div class="form-stack">
      <label class="field">
        <span>增强份数</span>
        <el-input-number v-model="copies" :min="1" :max="10" />
      </label>

      <div class="field">
        <span>训练集比例 {{ Math.round(trainRatio * 100) }}%</span>
        <el-slider v-model="trainRatio" :min="0.5" :max="0.95" :step="0.05" />
      </div>

      <label class="field">
        <span>随机种子</span>
        <el-input-number v-model="seed" :min="0" :max="999999" />
      </label>

      <el-button type="primary" :loading="loading" :disabled="!datasetName" @click="run">
        开始增强并重划分
      </el-button>
    </div>

    <div v-if="result" class="result-block">
      <el-divider />
      <div class="result-grid">
        <div><span>原始图片</span><strong>{{ result.source_count }}</strong></div>
        <div><span>增强图片</span><strong>{{ result.augmented_count }}</strong></div>
        <div><span>总计</span><strong>{{ result.total_count }}</strong></div>
        <div><span>训练 / 验证</span><strong>{{ result.train_count }} / {{ result.val_count }}</strong></div>
      </div>
    </div>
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

.form-stack {
  display: grid;
  gap: 16px;
}

.field {
  display: grid;
  gap: 8px;
  font-size: 13px;
  color: var(--text-soft);
}

.result-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
  gap: 12px;
}

.result-grid div {
  display: grid;
  gap: 4px;
}

.result-grid span {
  font-size: 12px;
  color: var(--text-soft);
}

.result-grid strong {
  font-size: 18px;
  color: var(--brand-green);
}
</style>
