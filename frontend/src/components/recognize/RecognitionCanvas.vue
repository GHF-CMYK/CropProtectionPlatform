<script setup lang="ts">
import {
  computed,
  onBeforeUnmount,
  ref,
  shallowRef,
  watch,
  type PropType,
} from 'vue'
import { PictureFilled } from '@element-plus/icons-vue'
import { useDetectionCanvas } from '@/composables/useDetectionCanvas'
import type { PredictionItem } from '@/types/prediction'

const props = defineProps({
  imageUrl: { type: String as PropType<string | null>, default: null },
  stream: { type: Object as PropType<MediaStream | null>, default: null },
  detections: { type: Array as PropType<PredictionItem[]>, default: () => [] },
  heatmap: { type: Boolean, default: false },
  fill: { type: Boolean, default: false },
})

const videoEl = ref<HTMLVideoElement | null>(null)
const backdropVideoEl = ref<HTMLVideoElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)
const imageEl = shallowRef<HTMLImageElement | null>(null)
const hasSource = computed(() => Boolean(props.stream || props.imageUrl))
const { draw, clear } = useDetectionCanvas(canvasRef)

let rafId = 0

function drawCurrent(): void {
  if (!hasSource.value) {
    clear()
    return
  }
  if (props.stream && videoEl.value && videoEl.value.readyState >= 2) {
    draw(videoEl.value, props.detections, props.heatmap)
    return
  }
  if (!props.stream && imageEl.value) {
    draw(imageEl.value, props.detections, props.heatmap)
  }
}

function loop(): void {
  if (!props.stream) {
    return
  }
  drawCurrent()
  rafId = requestAnimationFrame(loop)
}

function stopLoop(): void {
  if (rafId) {
    cancelAnimationFrame(rafId)
    rafId = 0
  }
}

watch(
  () => props.stream,
  async (media) => {
    stopLoop()
    const video = videoEl.value
    const backdrop = backdropVideoEl.value
    if (backdrop) {
      backdrop.srcObject = media
      if (media) {
        backdrop.play().catch(() => {
          /* muted inline video normally autoplays */
        })
      }
    }
    if (!video) {
      return
    }
    if (media) {
      video.srcObject = media
      try {
        await video.play()
      } catch {
        /* autoplay may be blocked; the user gesture already started the stream */
      }
      loop()
    } else {
      video.srcObject = null
      drawCurrent()
    }
  },
  { immediate: true, flush: 'post' },
)

watch(
  () => props.imageUrl,
  (url) => {
    if (!url) {
      imageEl.value = null
      drawCurrent()
      return
    }
    const image = new Image()
    image.onload = () => {
      imageEl.value = image
      drawCurrent()
    }
    image.src = url
  },
  { immediate: true },
)

watch(
  () => [props.detections, props.heatmap],
  () => drawCurrent(),
  { deep: true },
)

function sourceCanvas(): HTMLCanvasElement | null {
  if (props.stream && videoEl.value && videoEl.value.videoWidth) {
    const video = videoEl.value
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    canvas.getContext('2d')?.drawImage(video, 0, 0)
    return canvas
  }
  if (imageEl.value) {
    const image = imageEl.value
    const canvas = document.createElement('canvas')
    canvas.width = image.naturalWidth
    canvas.height = image.naturalHeight
    canvas.getContext('2d')?.drawImage(image, 0, 0)
    return canvas
  }
  return null
}

function snapshotDataUrl(): string | null {
  return sourceCanvas()?.toDataURL('image/jpeg', 0.85) ?? null
}

async function captureFrame(filename = `frame_${Date.now()}.jpg`): Promise<File | null> {
  const canvas = sourceCanvas()
  if (!canvas) {
    return null
  }
  return new Promise((resolve) => {
    canvas.toBlob(
      (blob) => {
        resolve(blob ? new File([blob], filename, { type: 'image/jpeg' }) : null)
      },
      'image/jpeg',
      0.92,
    )
  })
}

defineExpose({ captureFrame, snapshotDataUrl })

onBeforeUnmount(stopLoop)
</script>

<template>
  <div class="stage" :class="{ empty: !hasSource, fill: props.fill }">
    <div
      v-if="imageUrl"
      class="stage-backdrop"
      :style="{ backgroundImage: `url(${imageUrl})` }"
      aria-hidden="true"
    ></div>
    <video
      v-if="stream"
      ref="backdropVideoEl"
      class="stage-backdrop stage-backdrop-video"
      autoplay
      playsinline
      muted
    ></video>
    <video ref="videoEl" class="video" autoplay playsinline muted></video>
    <canvas v-show="hasSource" ref="canvasRef" class="canvas"></canvas>
    <div v-if="!hasSource" class="empty-state">
      <span class="empty-icon"><el-icon><PictureFilled /></el-icon></span>
      <p>点击上传图片，或启动摄像头 / 屏幕共享</p>
      <span>画面就绪后即可开始识别</span>
    </div>
  </div>
</template>

<style scoped>
.stage {
  position: relative;
  width: 100%;
  height: clamp(190px, 24vh, 330px);
  border-radius: 24px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background:
    radial-gradient(circle at 28% 18%, rgba(228, 239, 235, 0.14), transparent 46%),
    linear-gradient(150deg, #25414a, #182c33 72%);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16), 0 16px 40px rgba(19, 37, 41, 0.18);
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stage.fill {
  height: 100%;
  min-height: clamp(190px, 24vh, 330px);
}

.stage.empty {
  height: clamp(190px, 24vh, 330px);
}

/* 用原图做一层模糊铺底，画面两侧不再出现大片空黑 */
.stage-backdrop {
  position: absolute;
  inset: -28px;
  background-position: center;
  background-size: cover;
  filter: blur(26px) saturate(1.06) brightness(0.62);
  transform: scale(1.04);
  pointer-events: none;
}

.stage-backdrop-video {
  width: calc(100% + 56px);
  height: calc(100% + 56px);
  object-fit: cover;
}

.stage::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(17, 34, 40, 0.16), rgba(17, 34, 40, 0.46));
  pointer-events: none;
}

.video {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}

/* 完整显示整张图片，保持原始比例，不拉伸也不裁切 */
.canvas {
  position: relative;
  z-index: 1;
  display: block;
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
}

.empty-state {
  position: relative;
  z-index: 1;
  display: grid;
  justify-items: center;
  gap: 6px;
  padding: 20px;
  text-align: center;
  color: rgba(255, 255, 255, 0.8);
}

.empty-icon {
  display: grid;
  place-items: center;
  width: 60px;
  height: 60px;
  border-radius: 20px;
  border: 1px dashed rgba(255, 255, 255, 0.26);
  background: rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
  color: rgba(255, 255, 255, 0.72);
  font-size: 26px;
}

.empty-state p {
  margin: 6px 0 0;
  font-size: 17px;
  font-weight: 500;
  letter-spacing: -0.02em;
}

.empty-state > span:last-child {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
}
</style>
