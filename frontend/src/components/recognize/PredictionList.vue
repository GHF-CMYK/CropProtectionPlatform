<script setup lang="ts">
import type { PropType } from 'vue'
import { Aim } from '@element-plus/icons-vue'
import type { PredictData } from '@/types/prediction'

defineProps({
  result: { type: Object as PropType<PredictData | null>, default: null },
  loading: { type: Boolean, default: false },
})
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="result-card">
    <template #header>
      <div class="card-head">
        <span class="card-icon"><el-icon><Aim /></el-icon></span>
        <div class="card-titles">
          <strong>识别结果</strong>
          <small>模型输出与候选类别</small>
        </div>
        <el-tag v-if="result" size="small" effect="plain" round class="card-tag">
          {{ result.model_name || '当前模型' }}
        </el-tag>
      </div>
    </template>

    <template v-if="result">
      <div class="primary">
        <div class="primary-text">
          <p class="label">主要结果</p>
          <h3>{{ result.predicted_class }}</h3>
        </div>
        <div class="confidence">
          <strong>{{ (result.confidence * 100).toFixed(1) }}<em>%</em></strong>
          <span>置信度</span>
        </div>
      </div>

      <div class="meta-row">
        <span class="meta-chip">检测框 {{ result.detections.length }}</span>
        <span v-if="result.prediction_ms != null" class="meta-chip">推理 {{ result.prediction_ms }} ms</span>
        <span v-if="result.advice_ms != null" class="meta-chip">建议 {{ result.advice_ms }} ms</span>
      </div>

      <div v-if="result.top_predictions.length" class="top-list">
        <p class="label">候选类别</p>
        <div v-for="item in result.top_predictions" :key="item.label" class="top-item">
          <span class="top-label">{{ item.label }}</span>
          <div class="bar">
            <div class="bar-fill" :style="{ width: `${Math.round(item.confidence * 100)}%` }"></div>
          </div>
          <span class="top-value">{{ (item.confidence * 100).toFixed(1) }}%</span>
        </div>
      </div>
    </template>

    <div v-else class="empty-state">
      <span class="empty-icon"><el-icon><Aim /></el-icon></span>
      <p>尚未识别</p>
      <span>选择图片后点击「开始识别」</span>
    </div>
  </el-card>
</template>

<style scoped>
.result-card {
  position: relative;
  min-height: 190px;
  overflow: hidden;
  border-radius: 20px;
  border: 1px solid rgba(32, 41, 41, 0.1);
  background: var(--panel);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.result-card :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid rgba(32, 41, 41, 0.08);
  background: transparent;
}

.result-card :deep(.el-card__body) {
  padding: 14px;
}

.card-head {
  display: flex;
  align-items: center;
  gap: 10px;
}

.card-icon {
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: rgba(85, 123, 121, 0.12);
  color: var(--color-focus);
  font-size: 18px;
}

.card-titles {
  display: grid;
  gap: 2px;
  line-height: 1.2;
}

.card-titles strong {
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
}

.card-titles small {
  font-size: 11.5px;
  color: var(--text-soft);
}

.card-tag {
  margin-left: auto;
}

.primary {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px 14px;
  border-radius: 16px;
  background: rgba(228, 239, 235, 0.72);
  border: 1px solid rgba(85, 123, 121, 0.12);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.label {
  margin: 0 0 4px;
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: 0.025em;
  text-transform: uppercase;
  color: var(--text-soft);
}

.primary h3 {
  margin: 0;
  font-size: 23px;
  font-weight: 600;
  color: var(--text);
}

.confidence {
  display: grid;
  justify-items: end;
  gap: 1px;
}

.confidence strong {
  font-size: 28px;
  font-weight: 600;
  line-height: 1;
  color: var(--text);
}

.confidence strong em {
  font-size: 14px;
  font-style: normal;
  margin-left: 2px;
}

.confidence span {
  font-size: 12px;
  color: var(--text-soft);
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.meta-chip {
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(85, 123, 121, 0.08);
  border: 1px solid rgba(85, 123, 121, 0.1);
  color: var(--text-muted);
  font-size: 12.5px;
}

.top-list {
  margin-top: 12px;
  display: grid;
  gap: 8px;
}

.top-item {
  display: grid;
  grid-template-columns: minmax(100px, 1.2fr) 2fr auto;
  gap: 10px;
  align-items: center;
  font-size: 13.5px;
}

.top-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--text-muted);
}

.bar {
  height: 7px;
  border-radius: 999px;
  background: rgba(32, 41, 41, 0.08);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, #557b79, rgba(85, 123, 121, 0.55));
}

.top-value {
  min-width: 58px;
  text-align: right;
  color: var(--color-focus);
  font-weight: 600;
}

.empty-state {
  display: grid;
  justify-items: center;
  gap: 4px;
  padding: 14px 14px;
  text-align: center;
}

.empty-state p {
  margin: 4px 0 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.empty-state > span:last-child {
  font-size: 12.5px;
  color: var(--text-soft);
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 40px;
  height: 40px;
  border-radius: 16px;
  border: 1px dashed rgba(85, 123, 121, 0.28);
  background: rgba(228, 239, 235, 0.55);
  color: var(--color-focus);
  font-size: 22px;
}
</style>
