<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useModelStore } from '@/stores/models'

const props = defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  uploaded: []
}>()

const store = useModelStore()

const displayName = ref('')
const modelFile = ref<File | null>(null)
const labelsFile = ref<File | null>(null)
const metadataFile = ref<File | null>(null)
const isPublic = ref(false)
const activate = ref(true)
const submitting = ref(false)
const error = ref('')

const modelInput = ref<HTMLInputElement | null>(null)
const labelsInput = ref<HTMLInputElement | null>(null)
const metadataInput = ref<HTMLInputElement | null>(null)

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      error.value = ''
    }
  },
)

function pick(target: 'model' | 'labels' | 'metadata'): void {
  const inputs = { model: modelInput, labels: labelsInput, metadata: metadataInput }
  inputs[target].value?.click()
}

function onModelChange(event: Event): void {
  const input = event.target as HTMLInputElement
  modelFile.value = input.files?.[0] ?? null
}

function onLabelsChange(event: Event): void {
  const input = event.target as HTMLInputElement
  labelsFile.value = input.files?.[0] ?? null
}

function onMetadataChange(event: Event): void {
  const input = event.target as HTMLInputElement
  metadataFile.value = input.files?.[0] ?? null
}

function close(): void {
  emit('update:modelValue', false)
}

async function submit(): Promise<void> {
  error.value = ''
  if (!modelFile.value) {
    error.value = '请选择 .onnx 模型文件。'
    return
  }
  submitting.value = true
  try {
    await store.upload({
      file: modelFile.value,
      labels: labelsFile.value,
      metadata: metadataFile.value,
      activate: activate.value,
      isPublic: isPublic.value,
      displayName: displayName.value.trim() || null,
    })
    ElMessage.success('模型已上传')
    emit('uploaded')
    close()
  } catch (err) {
    error.value = err instanceof Error ? err.message : '上传失败，请稍后重试。'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    title="上传模型"
    width="560px"
    @update:model-value="close"
  >
    <el-form label-position="top" @submit.prevent>
      <el-form-item label="显示名称">
        <el-input v-model="displayName" placeholder="不填则使用文件名" maxlength="120" />
      </el-form-item>

      <el-form-item label="模型文件（.onnx）" required>
        <input ref="modelInput" class="hidden-input" type="file" accept=".onnx" @change="onModelChange" />
        <el-button @click="pick('model')">选择文件</el-button>
        <span class="file-name">{{ modelFile?.name || '未选择' }}</span>
      </el-form-item>

      <el-form-item label="标签文件（可选，JSON 数组）">
        <input ref="labelsInput" class="hidden-input" type="file" accept=".json,application/json" @change="onLabelsChange" />
        <el-button @click="pick('labels')">选择文件</el-button>
        <span class="file-name">{{ labelsFile?.name || '未选择' }}</span>
      </el-form-item>

      <el-form-item label="元数据文件（可选，JSON 对象）">
        <input ref="metadataInput" class="hidden-input" type="file" accept=".json,application/json" @change="onMetadataChange" />
        <el-button @click="pick('metadata')">选择文件</el-button>
        <span class="file-name">{{ metadataFile?.name || '未选择' }}</span>
      </el-form-item>

      <div class="switch-row">
        <el-switch v-model="isPublic" />
        <span>公开给其他用户</span>
      </div>
      <div class="switch-row">
        <el-switch v-model="activate" />
        <span>上传后设为当前模型</span>
      </div>

      <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    </el-form>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="submit">上传</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.hidden-input {
  display: none;
}

.file-name {
  margin-left: 12px;
  color: var(--text-soft);
  font-size: 13px;
  word-break: break-all;
}

.switch-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 6px 0 14px;
  color: var(--text-muted);
}
</style>
