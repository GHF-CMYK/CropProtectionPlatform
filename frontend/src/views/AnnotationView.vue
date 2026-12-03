<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import PageHeader from '@/components/common/PageHeader.vue'
import AnnotationCanvas from '@/components/annotation/AnnotationCanvas.vue'
import ImageBrowser from '@/components/annotation/ImageBrowser.vue'
import ClassManager from '@/components/annotation/ClassManager.vue'
import DatasetCreateForm from '@/components/annotation/DatasetCreateForm.vue'
import AugmentationPanel from '@/components/annotation/AugmentationPanel.vue'
import TrainingPanel from '@/components/annotation/TrainingPanel.vue'
import { useDatasetStore } from '@/stores/datasets'
import { useAnnotationStore } from '@/stores/annotation'
import { useTrainingStore } from '@/stores/training'
import { useModelStore } from '@/stores/models'
import type { AugmentPayload, CreateDatasetPayload } from '@/types/dataset'
import type { TrainStartPayload } from '@/types/job'

const datasetStore = useDatasetStore()
const annotationStore = useAnnotationStore()
const trainingStore = useTrainingStore()
const modelStore = useModelStore()

const activeTab = ref('annotate')
const selectedClass = ref('')
const imageInput = ref<HTMLInputElement | null>(null)

const datasetName = computed(() => datasetStore.selected)
const writableDatasets = computed(() => datasetStore.writableDatasets)
const allDatasets = computed(() => datasetStore.datasets)
const classes = computed(() => datasetStore.classes)
const templates = computed(() => datasetStore.templates)
const images = computed(() => datasetStore.sourceImages)
const canWrite = computed(() => datasetStore.canWrite)
const classAdvice = computed(
  () => datasetStore.classAdvices.find((item) => item.class_name === selectedClass.value) ?? null,
)
const boxes = computed(() => annotationStore.boxes)
const selectedIndex = computed(() => annotationStore.selectedIndex)
const currentImage = computed(() => annotationStore.currentImage)
const imageUrl = computed(() => annotationStore.imageUrl)
const task = computed(() => trainingStore.task)
const isTraining = computed(() => trainingStore.isTraining)

onMounted(async () => {
  try {
    await trainingStore.loadBases()
  } catch (err) {
    showError(err)
  }
  try {
    await datasetStore.load()
  } catch (err) {
    showError(err)
  }
  selectedClass.value = datasetStore.classes[0] ?? ''
  if (datasetStore.selected) {
    await loadFirstImage()
  }
})

watch(classes, (list) => {
  if (!list.includes(selectedClass.value)) {
    selectedClass.value = list[0] ?? ''
  }
})

watch(
  () => trainingStore.task?.status,
  async (status) => {
    if (status === 'completed') {
      ElMessage.success('训练完成')
      try {
        await datasetStore.refresh()
      } catch {
        /* ignore refresh failure */
      }
      try {
        await modelStore.refresh()
      } catch {
        /* ignore refresh failure */
      }
    } else if (status === 'failed') {
      ElMessage.error(trainingStore.task?.error || '训练失败')
    }
  },
)

onBeforeUnmount(() => {
  trainingStore.stopPolling()
})

function showError(err: unknown): void {
  ElMessage.error(err instanceof Error ? err.message : '操作失败，请稍后重试。')
}

async function loadFirstImage(): Promise<void> {
  const first = images.value[0]
  if (!first || !datasetName.value) {
    annotationStore.clear()
    return
  }
  try {
    await annotationStore.loadImage(datasetName.value, first.name)
  } catch (err) {
    showError(err)
  }
}

async function handleDatasetChange(name: string): Promise<void> {
  try {
    await datasetStore.load(name)
    selectedClass.value = datasetStore.classes[0] ?? ''
    annotationStore.clear()
    await loadFirstImage()
  } catch (err) {
    showError(err)
  }
}

async function handleCreate(payload: CreateDatasetPayload): Promise<void> {
  try {
    await datasetStore.create(payload)
    selectedClass.value = datasetStore.classes[0] ?? ''
    annotationStore.clear()
    ElMessage.success(`数据集已就绪：${datasetStore.selected}`)
    activeTab.value = 'annotate'
    await loadFirstImage()
  } catch (err) {
    showError(err)
  }
}

async function handleSelectImage(name: string): Promise<void> {
  if (!datasetName.value) {
    return
  }
  try {
    await annotationStore.loadImage(datasetName.value, name)
  } catch (err) {
    showError(err)
  }
}

async function handleNextUnannotated(): Promise<void> {
  const target = images.value.find((item) => !item.has_annotation)
  if (!target) {
    ElMessage.info('所有图片都已有标注')
    return
  }
  await handleSelectImage(target.name)
}

async function handleUpload(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const files = Array.from(input.files ?? [])
  input.value = ''
  if (!files.length) {
    return
  }
  if (!datasetName.value) {
    ElMessage.warning('请先创建或选择数据集。')
    return
  }
  try {
    await datasetStore.uploadImages(files)
    ElMessage.success(`已导入 ${files.length} 张图片`)
    await loadFirstImage()
  } catch (err) {
    showError(err)
  }
}

async function handleDeleteImage(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除图片「${name}」？`, '删除图片', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  if (!datasetName.value) {
    return
  }
  try {
    await datasetStore.deleteImage(name)
    if (currentImage.value === name) {
      annotationStore.clear()
      await loadFirstImage()
    }
    ElMessage.success(`图片已删除：${name}`)
  } catch (err) {
    showError(err)
  }
}

async function handleSave(): Promise<void> {
  if (!datasetName.value || !currentImage.value) {
    ElMessage.warning('请先选择一张图片。')
    return
  }
  try {
    const saved = await annotationStore.save(datasetName.value)
    ElMessage.success(`已保存 ${saved.annotation_count} 个标注框`)
    try {
      await datasetStore.refresh()
    } catch {
      /* refresh failure should not hide the save success */
    }
  } catch (err) {
    showError(err)
  }
}

function handleCreateBox(rect: { x1: number; y1: number; x2: number; y2: number }): void {
  if (!selectedClass.value) {
    ElMessage.warning('请先选择标注类别。')
    return
  }
  annotationStore.addBox(rect, selectedClass.value)
}

function handleSelectBox(index: number | null): void {
  annotationStore.select(index)
}

function onClassSelect(value: string): void {
  selectedClass.value = value
}

async function handleAddClass(name: string): Promise<void> {
  if (!datasetName.value) {
    ElMessage.warning('请先选择数据集。')
    return
  }
  try {
    await datasetStore.addClass(name)
    selectedClass.value = name
    ElMessage.success(`类别已添加：${name}`)
  } catch (err) {
    showError(err)
  }
}

async function handleDeleteClass(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除类别「${name}」？相关标签会同步重排。`, '删除类别', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await datasetStore.deleteClass(name)
    if (selectedClass.value === name) {
      selectedClass.value = datasetStore.classes[0] ?? ''
    }
    ElMessage.success(`类别已删除：${name}`)
  } catch (err) {
    showError(err)
  }
}

async function handleAugment(payload: AugmentPayload): Promise<void> {
  try {
    const result = await trainingStore.runAugment(payload)
    ElMessage.success(`增强完成：新增 ${result.augmented_count} 张`)
    try {
      await datasetStore.refresh()
    } catch {
      /* ignore refresh failure */
    }
  } catch (err) {
    showError(err)
  }
}

async function handleTrain(payload: TrainStartPayload): Promise<void> {
  try {
    await trainingStore.start(payload)
    ElMessage.success('训练任务已启动')
  } catch (err) {
    showError(err)
  }
}

async function handleDownloadDataset(name: string): Promise<void> {
  try {
    const blob = await datasetStore.download(name)
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `${name}_dataset.zip`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1500)
  } catch (err) {
    showError(err)
  }
}

async function handleDeleteDataset(name: string): Promise<void> {
  try {
    await ElMessageBox.confirm(`确认删除数据集「${name}」？`, '删除数据集', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await datasetStore.remove(name)
    annotationStore.clear()
    selectedClass.value = datasetStore.classes[0] ?? ''
    if (datasetStore.selected) {
      await loadFirstImage()
    }
    ElMessage.success(`数据集已删除：${name}`)
  } catch (err) {
    showError(err)
  }
}

async function refreshAll(): Promise<void> {
  try {
    await datasetStore.refresh()
    if (datasetName.value) {
      await loadFirstImage()
    }
    ElMessage.success('已刷新')
  } catch (err) {
    showError(err)
  }
}
</script>

<template>
  <div class="page">
    <PageHeader
      kicker="Annotation & Training"
      title="标注与训练"
      subtitle="管理数据集与类别、在画布上标注、执行数据增强并启动异步训练。"
    >
      <template #actions>
        <el-tag effect="plain">{{ datasetName || '未选择数据集' }}</el-tag>
        <el-button :loading="datasetStore.loading" @click="refreshAll">刷新</el-button>
      </template>
    </PageHeader>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="标注图片" name="annotate">
        <el-empty v-if="!writableDatasets.length" description="还没有可写数据集">
          <el-button type="primary" @click="activeTab = 'datasets'">去创建数据集</el-button>
        </el-empty>

        <div v-else class="annotate-grid">
          <aside class="side-column">
            <el-card shadow="never">
              <label class="field">
                <span>数据集</span>
                <el-select
                  :model-value="datasetName"
                  style="width: 100%"
                  @update:model-value="handleDatasetChange"
                >
                  <el-option
                    v-for="item in writableDatasets"
                    :key="item.name"
                    :label="`${item.name}（${item.image_count} 张）`"
                    :value="item.name"
                  />
                </el-select>
              </label>
            </el-card>

            <el-card shadow="never">
              <template #header><span>标注类别</span></template>
              <ClassManager
                :classes="classes"
                :selected-class="selectedClass"
                :disabled="!canWrite"
                @update:selected-class="onClassSelect"
                @add="handleAddClass"
                @remove="handleDeleteClass"
              />
            </el-card>

            <el-card shadow="never">
              <input
                ref="imageInput"
                class="hidden-input"
                type="file"
                accept="image/*"
                multiple
                @change="handleUpload"
              />
              <div class="button-stack">
                <el-button type="primary" :disabled="!canWrite" @click="imageInput?.click()">
                  上传图片
                </el-button>
                <el-button :disabled="!images.length" @click="handleNextUnannotated">
                  下一张未标注
                </el-button>
              </div>
            </el-card>
          </aside>

          <section class="canvas-column">
            <div class="toolbar">
              <div>
                <p class="toolbar-kicker">当前图片</p>
                <strong>{{ currentImage || '未选择' }}</strong>
              </div>
              <div class="toolbar-actions">
                <el-button
                  type="primary"
                  :loading="annotationStore.loading"
                  :disabled="!currentImage"
                  @click="handleSave"
                >
                  保存标注
                </el-button>
                <el-button :disabled="!boxes.length" @click="annotationStore.clearBoxes">
                  清空框
                </el-button>
                <el-button
                  type="danger"
                  plain
                  :disabled="selectedIndex === null"
                  @click="annotationStore.deleteSelected"
                >
                  删除选中框
                </el-button>
              </div>
            </div>

            <AnnotationCanvas
              :image-url="imageUrl"
              :boxes="boxes"
              :selected-index="selectedIndex"
              @create-box="handleCreateBox"
              @select-box="handleSelectBox"
            />

            <el-card v-if="classAdvice" shadow="never" class="advice-card">
              <template #header>
                <span>{{ classAdvice.class_name }} · 类别建议</span>
              </template>
              <p class="advice-summary">{{ classAdvice.summary }}</p>
              <ol class="advice-list">
                <li v-for="(item, index) in classAdvice.advice" :key="index">{{ item }}</li>
              </ol>
              <p class="advice-source">来源：{{ classAdvice.source }}</p>
            </el-card>
          </section>

          <aside class="images-column">
            <el-card shadow="never">
              <template #header>
                <div class="card-header">
                  <span>原始图片</span>
                  <el-tag size="small" effect="plain">{{ images.length }}</el-tag>
                </div>
              </template>
              <ImageBrowser
                :images="images"
                :current-image="currentImage"
                :loading="datasetStore.loading"
                @select="handleSelectImage"
                @delete="handleDeleteImage"
              />
            </el-card>
          </aside>
        </div>
      </el-tab-pane>

      <el-tab-pane label="增强与训练" name="train">
        <el-alert
          v-if="!datasetName"
          class="tab-alert"
          title="请先在「标注图片」或「数据集」页选择数据集。"
          type="info"
          :closable="false"
          show-icon
        />
        <div class="train-grid">
          <AugmentationPanel
            :dataset-name="datasetName"
            :loading="trainingStore.loading"
            :result="trainingStore.augmentResult"
            @run="handleAugment"
          />
          <TrainingPanel
            :bases="trainingStore.bases"
            :default-base="trainingStore.defaultBase"
            :dataset-name="datasetName"
            :task="task"
            :loading="trainingStore.loading || isTraining"
            @start="handleTrain"
          />
        </div>
      </el-tab-pane>

      <el-tab-pane label="数据集" name="datasets">
        <div class="datasets-tab">
          <DatasetCreateForm
            :templates="templates"
            :loading="datasetStore.loading"
            @create="handleCreate"
          />

          <div class="dataset-grid">
            <el-card
              v-for="item in allDatasets"
              :key="item.name"
              shadow="never"
              class="dataset-card"
              :class="{ active: item.name === datasetName }"
            >
              <div class="dataset-head">
                <strong>{{ item.name }}</strong>
                <div class="tag-row">
                  <el-tag v-if="item.is_official" size="small" type="warning" effect="plain">
                    官方
                  </el-tag>
                  <el-tag size="small" effect="plain">
                    {{ item.is_public ? '公开' : '私有' }}
                  </el-tag>
                  <el-tag v-if="!item.can_write" size="small" type="info">只读</el-tag>
                </div>
              </div>
              <p class="dataset-meta">
                {{ item.image_count }} 张图片 · 所有者
                {{ item.owner_display_name || item.owner_username || '-' }}
              </p>
              <div class="card-actions">
                <el-button size="small" @click="handleDatasetChange(item.name)">选择</el-button>
                <el-button size="small" @click="handleDownloadDataset(item.name)">下载</el-button>
                <el-button
                  v-if="item.can_write"
                  size="small"
                  type="danger"
                  plain
                  @click="handleDeleteDataset(item.name)"
                >
                  删除
                </el-button>
              </div>
            </el-card>

            <el-empty v-if="!allDatasets.length" description="暂无数据集" />
          </div>

          <el-card v-if="datasetName" shadow="never">
            <template #header><span>类别管理 · {{ datasetName }}</span></template>
            <ClassManager
              :classes="classes"
              :selected-class="selectedClass"
              :disabled="!canWrite"
              @update:selected-class="onClassSelect"
              @add="handleAddClass"
              @remove="handleDeleteClass"
            />
          </el-card>
        </div>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<style scoped>
.page {
  display: grid;
  gap: 10px;
}

.annotate-grid {
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr) 280px;
  gap: 16px;
  align-items: start;
}

.side-column,
.images-column {
  display: grid;
  gap: 14px;
  position: sticky;
  top: 28px;
}

.canvas-column {
  display: grid;
  gap: 14px;
  min-width: 0;
}

.field {
  display: grid;
  gap: 6px;
  font-size: 13px;
  color: var(--text-soft);
}

.hidden-input {
  display: none;
}

.button-stack {
  display: grid;
  gap: 10px;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  align-items: flex-end;
  flex-wrap: wrap;
}

.toolbar-kicker {
  margin: 0 0 4px;
  font-size: 11px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--text-soft);
}

.toolbar-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.advice-card {
  min-height: 120px;
}

.advice-summary {
  margin: 0 0 10px;
  line-height: 1.65;
  font-weight: 600;
}

.advice-list {
  margin: 0;
  padding-left: 20px;
  display: grid;
  gap: 6px;
  color: var(--text-muted);
  line-height: 1.6;
}

.advice-source {
  margin: 12px 0 0;
  font-size: 12px;
  color: var(--text-soft);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.train-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  align-items: start;
}

.tab-alert {
  margin-bottom: 12px;
}

.datasets-tab {
  display: grid;
  gap: 16px;
}

.dataset-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 14px;
}

.dataset-card.active {
  border-color: var(--border-strong);
  box-shadow: var(--shadow-soft);
}

.dataset-head {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  align-items: flex-start;
}

.dataset-head strong {
  color: var(--brand-green);
  font-size: 16px;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.dataset-meta {
  margin: 10px 0 12px;
  font-size: 12px;
  color: var(--text-soft);
}

.card-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

@media (max-width: 1280px) {
  .annotate-grid {
    grid-template-columns: 240px minmax(0, 1fr);
  }

  .images-column {
    grid-column: span 2;
    position: static;
  }
}

@media (max-width: 920px) {
  .annotate-grid,
  .train-grid {
    grid-template-columns: 1fr;
  }

  .side-column,
  .images-column {
    position: static;
  }

  .images-column {
    grid-column: span 1;
  }
}
</style>
