<script setup lang="ts">
import type { PropType } from 'vue'
import type { AnnotationSourceImageItem } from '@/types/dataset'

defineProps({
  images: { type: Array as PropType<AnnotationSourceImageItem[]>, default: () => [] },
  currentImage: { type: String as PropType<string | null>, default: null },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits<{
  select: [name: string]
  delete: [name: string]
}>()
</script>

<template>
  <div v-loading="loading" class="browser">
    <el-scrollbar max-height="520px">
      <button
        v-for="image in images"
        :key="image.name"
        type="button"
        class="image-row"
        :class="{ active: image.name === currentImage }"
        @click="emit('select', image.name)"
      >
        <span class="image-meta">
          <span class="image-name">{{ image.name }}</span>
          <span class="image-count">
            {{ image.has_annotation ? `${image.annotation_count} 个框` : '未标注' }}
          </span>
        </span>
        <el-button size="small" text type="danger" @click.stop="emit('delete', image.name)">
          删除
        </el-button>
      </button>

      <el-empty v-if="!images.length" description="暂无原始图片" />
    </el-scrollbar>
  </div>
</template>

<style scoped>
.browser {
  min-height: 120px;
}

.image-row {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border: 1px solid transparent;
  border-radius: 12px;
  background: transparent;
  text-align: left;
  transition: background 0.2s ease, border-color 0.2s ease;
}

.image-row:hover {
  background: rgba(32, 41, 41, 0.04);
}

.image-row.active {
  background: rgba(32, 41, 41, 0.08);
  border-color: var(--border-strong);
}

.image-meta {
  display: grid;
  gap: 4px;
  min-width: 0;
}

.image-name {
  font-size: 13px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.image-count {
  font-size: 11px;
  color: var(--text-soft);
}
</style>
