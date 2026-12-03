  <script setup lang="ts">
import type { PropType } from 'vue'
import { TrendCharts } from '@element-plus/icons-vue'
import type { AttentionSnapshotData } from '@/types/prediction'

defineProps({
  snapshot: { type: Object as PropType<AttentionSnapshotData | null>, default: null },
  loading: { type: Boolean, default: false },
})
</script>

<template>
  <el-card v-loading="loading" shadow="never" class="attention-card">
    <template #header>
      <div class="card-head">
        <span class="card-icon"><el-icon><TrendCharts /></el-icon></span>
        <div class="card-titles">
          <strong>关注度快照</strong>
          <small>各阶段注意力分布</small>
        </div>
        <el-tag v-if="snapshot" size="small" effect="plain" round class="card-tag">
          {{ (snapshot.attention_score * 100).toFixed(1) }}%
        </el-tag>
      </div>
    </template>

    <template v-if="snapshot">
      <div class="snapshot-head">
        <p class="label">{{ snapshot.label }}</p>
        <span class="weight-chip">权重 {{ (snapshot.weight_ratio * 100).toFixed(1) }}%</span>
      </div>
      <div class="stage-list">
        <div v-for="stage in snapshot.stages" :key="stage.rank" class="stage-item">
          <span class="stage-title">{{ stage.title }}</span>
          <el-progress
            :percentage="Math.round(stage.score * 100)"
            :show-text="false"
            :stroke-width="10"
          />
          <span class="stage-score">{{ (stage.score * 100).toFixed(1) }}%</span>
        </div>
      </div>
    </template>

    <div v-else class="empty-state">
      <span class="empty-icon"><el-icon><TrendCharts /></el-icon></span>
      <p>暂无快照</p>
      <span>点击「注意力快照」查看阶段关注度</span>
    </div>
  </el-card>
</template>

<style scoped>
.attention-card {
  position: relative;
  min-height: 190px;
  overflow: hidden;
  border-radius: 20px;
  border: 1px solid rgba(32, 41, 41, 0.1);
  background: var(--panel);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.attention-card :deep(.el-card__header) {
  padding: 12px 16px;
  border-bottom: 1px solid rgba(32, 41, 41, 0.08);
  background: transparent;
}

.attention-card :deep(.el-card__body) {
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

.snapshot-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 14px;
  border: 1px solid rgba(85, 123, 121, 0.12);
  background: rgba(228, 239, 235, 0.72);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.7);
}

.label {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.weight-chip {
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(85, 123, 121, 0.12);
  color: var(--text-muted);
  font-size: 12px;
}

.stage-list {
  margin-top: 12px;
  display: grid;
  gap: 10px;
}

.stage-item {
  display: grid;
  grid-template-columns: 80px 1fr 52px;
  gap: 10px;
  align-items: center;
  font-size: 13.5px;
}

.stage-title {
  color: var(--text-muted);
}

.stage-score {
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
