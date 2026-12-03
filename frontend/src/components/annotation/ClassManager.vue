<script setup lang="ts">
import { ref, type PropType } from 'vue'

const props = defineProps({
  classes: { type: Array as PropType<string[]>, default: () => [] },
  selectedClass: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits<{
  'update:selectedClass': [value: string]
  add: [value: string]
  remove: [value: string]
}>()

const newClass = ref('')

function onSelect(value: string): void {
  emit('update:selectedClass', value)
}

function submit(): void {
  const name = newClass.value.trim()
  if (!name) {
    return
  }
  emit('add', name)
  newClass.value = ''
}

function remove(name: string): void {
  emit('remove', name)
}
</script>

<template>
  <div class="class-manager">
    <el-select
      :model-value="props.selectedClass"
      :disabled="disabled || !classes.length"
      placeholder="选择标注类别"
      style="width: 100%"
      @update:model-value="onSelect"
    >
      <el-option v-for="item in classes" :key="item" :label="item" :value="item" />
    </el-select>

    <div class="add-row">
      <el-input
        v-model="newClass"
        :disabled="disabled"
        placeholder="新增类别名称"
        @keyup.enter="submit"
      />
      <el-button :disabled="disabled" @click="submit">添加</el-button>
    </div>

    <div class="class-list">
      <el-tag
        v-for="item in classes"
        :key="item"
        :closable="!disabled"
        :disable-transitions="true"
        type="info"
        effect="plain"
        @close="remove(item)"
      >
        {{ item }}
      </el-tag>
      <span v-if="!classes.length" class="empty-hint">暂无类别</span>
    </div>
  </div>
</template>

<style scoped>
.class-manager {
  display: grid;
  gap: 12px;
}

.add-row {
  display: flex;
  gap: 8px;
}

.class-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  max-height: 160px;
  overflow-y: auto;
}

.empty-hint {
  font-size: 12px;
  color: var(--text-soft);
}
</style>
