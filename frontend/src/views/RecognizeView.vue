<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Cpu } from '@element-plus/icons-vue'
import PageHeader from '@/components/common/PageHeader.vue'
import InputSourcePicker from '@/components/recognize/InputSourcePicker.vue'
import RecognitionControls from '@/components/recognize/RecognitionControls.vue'
import RecognitionCanvas from '@/components/recognize/RecognitionCanvas.vue'
import PredictionList from '@/components/recognize/PredictionList.vue'
import AdvicePanel from '@/components/recognize/AdvicePanel.vue'
import AttentionSnapshotPanel from '@/components/recognize/AttentionSnapshotPanel.vue'
import GaussianSplatViewer from '@/components/models/GaussianSplatViewer.vue'
import { useModelStore } from '@/stores/models'
import { useRecognition } from '@/composables/useRecognition'
import { useMediaStream } from '@/composables/useMediaStream'
import { useScreenRecorder } from '@/composables/useScreenRecorder'
import { useRealtimeInference } from '@/composables/useRealtimeInference'
import { prepareImageFile } from '@/utils/image'
import type { SourceMode } from '@/types/recognition'

const modelStore = useModelStore()

const {
  modelName,
  confidence,
  heatmap,
  file,
  imageUrl,
  result,
  advice,
  attention,
  loading: recognizing,
  error: recognitionError,
  setFile,
  recognize,
  runAttention,
  openPopout,
} = useRecognition()

const {
  stream,
  active: mediaActive,
  start: startStream,
  stop: stopStream,
  error: mediaError,
} = useMediaStream()

const {
  recording,
  start: startRecording,
  stop: stopRecording,
  download: downloadRecording,
  error: recorderError,
} = useScreenRecorder()

const { running: realtimeRunning, start: startRealtime, stop: stopRealtime } =
  useRealtimeInference()

const canvasRef = ref<InstanceType<typeof RecognitionCanvas> | null>(null)
const sourcePicker = ref<InstanceType<typeof InputSourcePicker> | null>(null)
const stageColumn = ref<HTMLElement | null>(null)
const sourceMode = ref<SourceMode>('upload')
const fps = ref(2)
const switching = ref(false)

const models = computed(() => modelStore.items)
const hasSource = computed(() =>
  sourceMode.value === 'upload' ? Boolean(imageUrl.value) : mediaActive.value,
)

onMounted(async () => {
  try {
    await modelStore.refresh()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载模型列表失败。')
  }
  if (!modelName.value && modelStore.currentModel) {
    modelName.value = modelStore.currentModel
  }
})

watch(
  () => modelStore.currentModel,
  (name) => {
    if (!modelName.value && name) {
      modelName.value = name
    }
  },
)

async function handleModeChange(mode: SourceMode): Promise<void> {
  if (mode === 'upload') {
    stopRealtime()
    stopStream()
    sourceMode.value = 'upload'
    return
  }
  if (mediaActive.value && sourceMode.value === mode) {
    return
  }
  stopRealtime()
  stopStream()
  sourceMode.value = mode
  switching.value = true
  const next = await startStream(mode)
  switching.value = false
  if (!next) {
    ElMessage.error(mediaError.value || '无法启动摄像头或屏幕共享。')
    sourceMode.value = 'upload'
  }
}

async function handleFile(next: File): Promise<void> {
  stopRealtime()
  stopStream()
  sourceMode.value = 'upload'
  setFile(await prepareImageFile(next))
}

function scrollToStage(): void {
  if (window.matchMedia('(max-width: 720px)').matches) {
    stageColumn.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

function handleStageClick(): void {
  if (hasSource.value) {
    return
  }
  if (window.matchMedia('(max-width: 720px)').matches) {
    sourcePicker.value?.takePhoto()
  } else {
    sourcePicker.value?.chooseFile()
  }
}

async function handlePhoto(next: File): Promise<void> {
  await handleFile(next)
  scrollToStage()
  await handleRecognize()
}

async function handleRecognize(): Promise<void> {
  scrollToStage()
  if (sourceMode.value === 'upload') {
    if (!file.value) {
      ElMessage.warning('请先选择图片。')
      return
    }
    await recognize()
  } else {
    const frame = await canvasRef.value?.captureFrame()
    if (!frame) {
      ElMessage.warning('画面尚未就绪，请稍后再试。')
      return
    }
    await recognize(frame, () => canvasRef.value?.snapshotDataUrl() ?? null)
  }

  if (recognitionError.value) {
    ElMessage.error(recognitionError.value)
  } else if (result.value) {
    ElMessage.success('识别完成')
  }
}

async function handleAttention(): Promise<void> {
  let target: File | null = null
  if (sourceMode.value === 'upload') {
    target = file.value
  } else {
    target = (await canvasRef.value?.captureFrame()) ?? null
  }
  if (!target) {
    ElMessage.warning('请先选择图片或启动视频源。')
    return
  }

  await runAttention(target)
  if (recognitionError.value) {
    ElMessage.error(recognitionError.value)
  } else if (attention.value) {
    ElMessage.success('注意力快照已生成')
  }
}

function toggleRealtime(): void {
  if (realtimeRunning.value) {
    stopRealtime()
    return
  }
  if (!mediaActive.value) {
    ElMessage.warning('请先启动摄像头或屏幕共享。')
    return
  }
  startRealtime({
    getFrame: () => canvasRef.value?.captureFrame() ?? Promise.resolve(null),
    getOptions: () => ({
      modelName: modelName.value || null,
      confidenceThreshold: confidence.value,
    }),
    fps: fps.value,
    onResult: (data) => {
      result.value = data
      advice.value = data.ai_advice ?? null
    },
    onError: (message) => ElMessage.error(message),
  })
}

async function toggleRecording(): Promise<void> {
  if (recording.value) {
    const blob = await stopRecording()
    if (blob) {
      downloadRecording(blob)
      ElMessage.success('录制已下载')
    }
    return
  }
  if (!stream.value) {
    ElMessage.warning('请先启动摄像头或屏幕共享。')
    return
  }
  if (!startRecording(stream.value)) {
    ElMessage.error(recorderError.value || '无法开始录制。')
  }
}

function onModelName(value: string): void {
  modelName.value = value
}

function onConfidence(value: number): void {
  confidence.value = value
}

function onHeatmap(value: boolean): void {
  heatmap.value = value
}

function onFps(value: number): void {
  fps.value = value
}

onBeforeUnmount(() => {
  stopRealtime()
  stopStream()
})
</script>

<template>
  <div class="page">
    <PageHeader
      kicker="Recognition"
      title="病害识别"
      subtitle="上传图片、摄像头或屏幕共享，实时查看识别框、注意力快照与防治建议。"
    >
      <template #actions>
        <div class="model-chip">
          <span class="model-chip-icon"><el-icon><Cpu /></el-icon></span>
          <span class="model-chip-text">
            <small>当前模型</small>
            <strong>{{ modelStore.currentModel || '未选择模型' }}</strong>
          </span>
        </div>
      </template>
    </PageHeader>

    <div class="recognize-grid">
      <div class="control-column">
        <el-card shadow="never" class="panel-card">
          <div class="panel-head">
            <strong>输入与识别控制</strong>
            <small>上传图片或连接摄像头后开始识别</small>
          </div>
          <div class="panel-body">
            <InputSourcePicker
              ref="sourcePicker"
              :mode="sourceMode"
              :file-name="file?.name ?? null"
              @update:mode="handleModeChange"
              @file="handleFile"
              @photo="handlePhoto"
            />
            <div class="panel-divider"></div>
            <RecognitionControls
              :models="models"
              :model-name="modelName"
              :confidence="confidence"
              :heatmap="heatmap"
              :realtime="realtimeRunning"
              :recording="recording"
              :fps="fps"
              :loading="recognizing"
              :has-source="hasSource"
              :can-realtime="mediaActive"
              @update:model-name="onModelName"
              @update:confidence="onConfidence"
              @update:heatmap="onHeatmap"
              @update:fps="onFps"
              @recognize="handleRecognize"
              @attention="handleAttention"
              @toggle-realtime="toggleRealtime"
              @toggle-recording="toggleRecording"
              @popout="openPopout"
            />
          </div>
        </el-card>

        <el-alert
          v-if="recognitionError"
          :title="recognitionError"
          type="error"
          :closable="false"
          show-icon
        />
        <el-alert
          v-if="mediaError"
          :title="mediaError"
          type="warning"
          :closable="false"
          show-icon
        />
        <el-alert
          v-if="recorderError"
          :title="recorderError"
          type="warning"
          :closable="false"
          show-icon
        />

        <el-card shadow="never" class="panel-card plant-card">
          <div class="panel-head">
            <strong>3D 植株预览</strong>
            <small>高斯泼溅 · 拖动旋转</small>
          </div>
          <GaussianSplatViewer src="/models/plant.splat" :height="300" />
          <p class="plant-credit">
            Houseplant · Marcel Padilla ·
            <a
              href="https://creativecommons.org/licenses/by/4.0/"
              target="_blank"
              rel="noreferrer"
            >
              CC BY 4.0
            </a>
          </p>
        </el-card>
      </div>

      <div ref="stageColumn" v-loading="switching" class="stage-column">
        <el-card shadow="never" class="panel-card workspace-panel">
          <div
            class="workspace-stage"
            :class="{ 'is-empty': !hasSource }"
            @click="handleStageClick"
          >
            <RecognitionCanvas
              ref="canvasRef"
              fill
              :image-url="sourceMode === 'upload' ? imageUrl : null"
              :stream="stream"
              :detections="result?.detections ?? []"
              :heatmap="heatmap"
            />
            <div class="stage-head" @click.stop>
              <strong>识别画面</strong>
              <span>推理 {{ result?.prediction_ms ?? '—' }} ms · 建议 {{ result?.advice_ms ?? '—' }} ms</span>
            </div>
          </div>

          <div class="results-pane">
            <PredictionList :result="result" :loading="recognizing" />
            <AdvicePanel :advice="advice" :loading="recognizing" />
            <AttentionSnapshotPanel :snapshot="attention" :loading="recognizing" />
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<style scoped>
.page {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 8px;
  height: calc(100vh - 28px);
  min-height: 0;
  overflow: hidden;
}

.page :deep(.page-subtitle) {
  font-size: 15px;
}

.model-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 14px 7px 9px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.6);
  background: rgba(239, 245, 242, 0.86);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.12), inset 0 1px 0 rgba(255, 255, 255, 0.72);
  backdrop-filter: blur(12px);
}

.model-chip-icon {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: rgba(85, 123, 121, 0.14);
  color: var(--color-focus);
  font-size: 16px;
}

.model-chip-text {
  display: grid;
  gap: 1px;
  line-height: 1.2;
}

.model-chip-text small {
  font-size: 11px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: var(--text-soft);
}

.model-chip-text strong {
  font-size: 14px;
  color: var(--text);
}

.recognize-grid {
  display: grid;
  grid-template-columns: 420px minmax(0, 1fr);
  gap: 18px;
  align-items: stretch;
  min-height: 0;
}

.control-column {
  display: grid;
  gap: 12px;
  align-content: start;
  position: sticky;
  top: 0;
  max-height: 100%;
  overflow-y: auto;
  padding-right: 4px;
}

.panel-card {
  border-radius: 20px;
  border: 1px solid rgba(32, 41, 41, 0.1);
  background: var(--panel);
  box-shadow: 0 8px 24px rgba(19, 37, 41, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.72);
}

.panel-card :deep(.el-card__body) {
  padding: 14px;
}

.panel-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.panel-head strong {
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
}

.panel-head small {
  font-size: 12px;
  color: var(--text-soft);
  text-align: right;
}

.panel-meta {
  padding-top: 2px;
  font-size: 12px;
  color: var(--text-soft);
  white-space: nowrap;
}

.panel-body {
  display: grid;
  gap: 14px;
}

.panel-divider {
  height: 1px;
  background: rgba(32, 41, 41, 0.08);
}

.plant-card :deep(.el-card__body) {
  display: grid;
  gap: 8px;
}

.plant-credit {
  margin: 0;
  font-size: 11px;
  color: var(--text-soft);
  text-align: right;
}

.plant-credit a {
  color: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.stage-panel {
  width: min(100%, 620px);
  margin-inline: auto;
}

.stage-panel :deep(.el-card__body) {
  padding: 10px;
}

.stage-column {
  min-width: 0;
  min-height: 0;
  height: 100%;
}

.workspace-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.workspace-panel :deep(.el-card__body) {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  grid-template-rows: minmax(0, 1fr);
  padding: 0;
}

.workspace-stage {
  position: relative;
  min-height: 0;
  overflow: hidden;
}

.workspace-stage.is-empty {
  cursor: pointer;
}

.workspace-stage.is-empty:hover :deep(.empty-icon) {
  border-color: rgba(255, 255, 255, 0.42);
  background: rgba(255, 255, 255, 0.14);
}

.workspace-stage :deep(.empty-icon) {
  transition: background 150ms ease, border-color 150ms ease;
}

.workspace-stage :deep(.stage),
.workspace-stage :deep(.stage.empty) {
  min-height: 0;
  height: 100%;
  border: 0;
  border-radius: 0;
}

.stage-head {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 2;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 12px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  background: rgba(19, 37, 41, 0.36);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
  backdrop-filter: blur(10px);
  color: #ffffff;
}

.stage-head strong {
  font-size: 13px;
  font-weight: 600;
}

.stage-head span {
  font-size: 11.5px;
  color: rgba(255, 255, 255, 0.76);
  white-space: nowrap;
}

.results-pane {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-height: 0;
  overflow-y: auto;
  padding: 12px;
  border-left: 1px solid rgba(32, 41, 41, 0.08);
}

.results-pane :deep(.result-card),
.results-pane :deep(.advice-card),
.results-pane :deep(.attention-card) {
  flex: 1 0 auto;
  display: block;
  height: auto;
  min-height: 0;
  border: 1px solid rgba(32, 41, 41, 0.09);
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.62);
  box-shadow: 0 4px 14px rgba(19, 37, 41, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.7);
  overflow: hidden;
}

.results-pane :deep(.el-card__header) {
  padding: 12px 14px;
  border-bottom: 1px solid rgba(32, 41, 41, 0.06);
  background: rgba(255, 255, 255, 0.4);
}

.results-pane :deep(.el-card__body) {
  display: block;
  flex: none;
  height: auto;
  overflow: visible;
  padding: 12px 14px;
}

@media (max-width: 1180px) {
  .page {
    height: auto;
    overflow: visible;
  }

  .recognize-grid {
    grid-template-columns: 1fr;
  }

  .control-column {
    position: static;
    max-height: none;
    overflow: visible;
  }

  .stage-column {
    height: auto;
  }

  .workspace-panel {
    height: auto;
  }

  .workspace-panel :deep(.el-card__body) {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: 360px auto;
  }

  .results-pane {
    overflow: visible;
    border-left: 0;
    border-top: 1px solid rgba(32, 41, 41, 0.08);
  }
}

@media (max-width: 720px) {
  .page {
    gap: 6px;
    height: auto;
    overflow: visible;
  }

  .page :deep(.page-subtitle) {
    display: none;
  }

  .recognize-grid {
    gap: 12px;
  }

  .panel-card :deep(.el-card__body) {
    padding: 12px;
  }

  .plant-card {
    display: none;
  }

  .workspace-panel :deep(.el-card__body) {
    grid-template-rows: clamp(260px, 52vh, 380px) auto;
  }

  .results-pane {
    padding: 10px;
  }

  .stage-head {
    top: 8px;
    right: 8px;
    padding: 5px 9px;
  }

  .stage-head span {
    display: none;
  }
}
</style>
