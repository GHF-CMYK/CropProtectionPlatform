<script setup lang="ts">
import type { PropType } from 'vue'
import { MagicStick } from '@element-plus/icons-vue'
import type { AiAdviceData } from '@/types/prediction'

defineProps({
  advice: { type: Object as PropType<AiAdviceData | null>, default: null },
  loading: { type: Boolean, default: false },
})
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="advice-card">
    <template #header>
      <div class="card-head">
        <span class="card-icon"><el-icon><MagicStick /></el-icon></span>
        <div class="card-titles">
          <strong>智能建议</strong>
          <small>防治建议与补充说明</small>
        </div>
        <el-tag v-if="advice" size="small" type="info" effect="plain" round class="card-tag">
          {{ advice.source }}
        </el-tag>
      </div>
    </template>

    <template v-if="advice">
      <p class="summary">{{ advice.summary }}</p>
      <ol class="advice-list">
        <li v-for="(item, index) in advice.advice" :key="index">{{ item }}</li>
      </ol>
      <p v-if="advice.detail" class="detail">{{ advice.detail }}</p>
    </template>

    <div v-else class="empty-state">
      <span class="empty-icon"><el-icon><MagicStick /></el-icon></span>
      <p>暂无建议</p>
      <span>识别后将在这里展示防治建议</span>
    </div>
  </el-card>
</template>

<style scoped>
.advice-card {
  position: relative;
  min-height: 140px;
  overflow: hidden;
  border-radius: 20px;
  border: 1px solid rgba(32, 41, 41, 0.1);
  background: var(--panel);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.advice-card :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid rgba(32, 41, 41, 0.08);
  background: transparent;
}

.advice-card :deep(.el-card__body) {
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

.summary {
  margin: 0 0 10px;
  padding: 10px 12px;
  border-radius: 14px;
  border-left: 4px solid var(--color-focus);
  background: rgba(228, 239, 235, 0.72);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
  font-size: 14px;
  line-height: 1.5;
  color: var(--text);
  font-weight: 600;
}

.advice-list {
  counter-reset: advice;
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 6px;
  font-size: 14px;
  color: var(--text-muted);
  line-height: 1.5;
}

.advice-list li {
  counter-increment: advice;
  position: relative;
  padding-left: 34px;
}

.advice-list li::before {
  content: counter(advice);
  position: absolute;
  left: 0;
  top: 1px;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: rgba(85, 123, 121, 0.14);
  color: var(--color-focus);
  font-size: 12px;
  font-weight: 600;
}

.detail {
  margin: 12px 0 0;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
  font-size: 12.5px;
  color: var(--text-soft);
  line-height: 1.6;
}

.empty-state {
  display: grid;
  justify-items: center;
  gap: 4px;
  padding: 12px 14px;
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
