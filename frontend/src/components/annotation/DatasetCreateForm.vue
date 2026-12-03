<script setup lang="ts">
import { ref, type PropType } from 'vue'
import type { AnnotationClassTemplate, CreateDatasetPayload } from '@/types/dataset'

defineProps({
  templates: { type: Array as PropType<AnnotationClassTemplate[]>, default: () => [] },
  loading: { type: Boolean, default: false },
})

const emit = defineEmits<{
  create: [payload: CreateDatasetPayload]
}>()

const name = ref('')
const templateKey = ref('universal')
const isPublic = ref(false)

function submit(): void {
  const value = name.value.trim()
  if (!value) {
    return
  }
  emit('create', {
    dataset_name: value,
    is_public: isPublic.value,
    class_template_key: templateKey.value || null,
  })
  name.value = ''
}
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <span>新建数据集</span>
    </template>

    <div class="form-grid">
      <label class="field">
        <span>数据集名称</span>
        <el-input v-model="name" placeholder="例如 my_dataset" @keyup.enter="submit" />
      </label>

      <label class="field">
        <span>类别模板</span>
        <el-select v-model="templateKey" style="width: 100%">
          <el-option
            v-for="item in templates"
            :key="item.key"
            :label="`${item.label}（${item.class_count} 类）`"
            :value="item.key"
          />
        </el-select>
      </label>

      <div class="switch-row">
        <el-switch v-model="isPublic" />
        <span>公开数据集</span>
      </div>

      <el-button type="primary" :loading="loading" @click="submit">创建数据集</el-button>
    </div>
  </el-card>
</template>

<style scoped>
.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 14px;
  align-items: end;
}

.field {
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--text-soft);
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-soft);
  font-size: 13px;
  padding-bottom: 6px;
}
</style>
