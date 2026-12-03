<script setup lang="ts">
import type { ModelAccessItem } from '@/types/model'

defineProps<{
  item: ModelAccessItem
}>()
</script>

<template>
  <div class="badges">
    <el-tag v-if="item.is_active" type="success" effect="dark" size="small">当前</el-tag>
    <el-tag v-if="item.is_official" type="warning" effect="plain" size="small">官方</el-tag>
    <el-tag type="info" effect="plain" size="small">
      {{ item.is_public ? '公开' : '私有' }}
    </el-tag>
  </div>
</template>

<style scoped>
.badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
</style>
