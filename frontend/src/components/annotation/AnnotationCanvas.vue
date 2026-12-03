<script setup lang="ts">
import { onBeforeUnmount, ref, shallowRef, watch, type PropType } from 'vue'
import type { AnnotationBox } from '@/types/annotation'

const props = defineProps({
  imageUrl: { type: String as PropType<string | null>, default: null },
  boxes: { type: Array as PropType<AnnotationBox[]>, default: () => [] },
  selectedIndex: { type: Number as PropType<number | null>, default: null },
})

const emit = defineEmits<{
  'create-box': [rect: { x1: number; y1: number; x2: number; y2: number }]
  'select-box': [index: number | null]
}>()

const canvasRef = ref<HTMLCanvasElement | null>(null)
const imageEl = shallowRef<HTMLImageElement | null>(null)
const dragging = ref(false)

interface Draft {
  startX: number
  startY: number
  x2: number
  y2: number
}

const draft = ref<Draft | null>(null)

function drawBox(
  context: CanvasRenderingContext2D,
  box: AnnotationBox,
  selected: boolean,
): void {
  const x1 = Math.min(box.x1, box.x2)
  const y1 = Math.min(box.y1, box.y2)
  const x2 = Math.max(box.x1, box.x2)
  const y2 = Math.max(box.y1, box.y2)
  const width = context.canvas.width
  const color = selected ? '#ffd600' : '#00c853'

  context.strokeStyle = color
  context.lineWidth = Math.max(2, Math.round(width / 320))
  context.strokeRect(x1, y1, x2 - x1, y2 - y1)

  const label = box.label
  context.font = `${Math.max(12, Math.round(width / 60))}px "Trebuchet MS", sans-serif`
  const padding = Math.max(4, Math.round(width / 300))
  const textWidth = context.measureText(label).width
  const textHeight = Math.max(16, Math.round(width / 45))
  const labelY = Math.max(0, y1 - textHeight - padding * 2)

  context.fillStyle = color
  context.fillRect(x1, labelY, textWidth + padding * 2, textHeight + padding)
  context.fillStyle = '#10241a'
  context.fillText(label, x1 + padding, labelY + textHeight)
}

function draw(): void {
  const canvas = canvasRef.value
  const image = imageEl.value
  if (!canvas || !image) {
    return
  }
  if (canvas.width !== image.naturalWidth || canvas.height !== image.naturalHeight) {
    canvas.width = image.naturalWidth
    canvas.height = image.naturalHeight
  }
  const context = canvas.getContext('2d')
  if (!context) {
    return
  }
  context.clearRect(0, 0, canvas.width, canvas.height)
  context.drawImage(image, 0, 0, canvas.width, canvas.height)
  props.boxes.forEach((box, index) => drawBox(context, box, index === props.selectedIndex))

  if (draft.value) {
    const x = Math.min(draft.value.startX, draft.value.x2)
    const y = Math.min(draft.value.startY, draft.value.y2)
    const w = Math.abs(draft.value.x2 - draft.value.startX)
    const h = Math.abs(draft.value.y2 - draft.value.startY)
    context.setLineDash([8, 6])
    context.strokeStyle = '#40c4ff'
    context.lineWidth = Math.max(2, Math.round(canvas.width / 320))
    context.strokeRect(x, y, w, h)
    context.setLineDash([])
  }
}

watch(
  () => props.imageUrl,
  (url) => {
    if (!url) {
      imageEl.value = null
      return
    }
    const image = new Image()
    image.onload = () => {
      imageEl.value = image
      draw()
    }
    image.src = url
  },
  { immediate: true },
)

watch(
  () => [props.boxes, props.selectedIndex],
  () => draw(),
  { deep: true },
)

function clamp(value: number, max: number): number {
  return Math.min(Math.max(0, value), max)
}

function toCanvasPoint(event: PointerEvent): { x: number; y: number } | null {
  const canvas = canvasRef.value
  if (!canvas) {
    return null
  }
  const rect = canvas.getBoundingClientRect()
  if (!rect.width || !rect.height) {
    return null
  }
  return {
    x: clamp(((event.clientX - rect.left) * canvas.width) / rect.width, canvas.width),
    y: clamp(((event.clientY - rect.top) * canvas.height) / rect.height, canvas.height),
  }
}

function hitTest(point: { x: number; y: number }): number | null {
  for (let index = props.boxes.length - 1; index >= 0; index -= 1) {
    const box = props.boxes[index]
    const x1 = Math.min(box.x1, box.x2)
    const y1 = Math.min(box.y1, box.y2)
    const x2 = Math.max(box.x1, box.x2)
    const y2 = Math.max(box.y1, box.y2)
    if (point.x >= x1 && point.x <= x2 && point.y >= y1 && point.y <= y2) {
      return index
    }
  }
  return null
}

function onPointerDown(event: PointerEvent): void {
  if (event.button !== 0 || !imageEl.value) {
    return
  }
  const point = toCanvasPoint(event)
  if (!point) {
    return
  }
  canvasRef.value?.setPointerCapture(event.pointerId)
  const hit = hitTest(point)
  if (hit !== null) {
    emit('select-box', hit)
    dragging.value = false
    draft.value = null
    return
  }

  emit('select-box', null)
  dragging.value = true
  draft.value = { startX: point.x, startY: point.y, x2: point.x, y2: point.y }
}

function onPointerMove(event: PointerEvent): void {
  if (!dragging.value || !draft.value) {
    return
  }
  const point = toCanvasPoint(event)
  if (!point) {
    return
  }
  draft.value = { ...draft.value, x2: point.x, y2: point.y }
  draw()
}

function onPointerUp(event: PointerEvent): void {
  if (!dragging.value || !draft.value) {
    return
  }
  const point = toCanvasPoint(event) ?? { x: draft.value.x2, y: draft.value.y2 }
  const current = draft.value
  const x1 = Math.min(current.startX, point.x)
  const y1 = Math.min(current.startY, point.y)
  const x2 = Math.max(current.startX, point.x)
  const y2 = Math.max(current.startY, point.y)
  dragging.value = false
  draft.value = null

  if (x2 - x1 >= 8 && y2 - y1 >= 8) {
    emit('create-box', { x1, y1, x2, y2 })
  } else {
    draw()
  }
}

function onPointerCancel(): void {
  dragging.value = false
  draft.value = null
  draw()
}

onBeforeUnmount(() => {
  imageEl.value = null
})
</script>

<template>
  <div class="canvas-shell">
    <canvas
      ref="canvasRef"
      class="annotation-canvas"
      :class="{ ready: Boolean(imageUrl) }"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerCancel"
    ></canvas>
    <div v-if="!imageUrl" class="empty-state">
      <p>从右侧列表选择图片开始标注</p>
    </div>
  </div>
</template>

<style scoped>
.canvas-shell {
  position: relative;
  min-height: 420px;
  display: grid;
  place-items: center;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border);
  background: #10241a;
  overflow: hidden;
}

.annotation-canvas {
  display: none;
  width: 100%;
  height: auto;
  max-height: 72vh;
  object-fit: contain;
  touch-action: none;
  cursor: crosshair;
}

.annotation-canvas.ready {
  display: block;
}

.empty-state {
  color: rgba(255, 255, 240, 0.7);
  text-align: center;
  padding: 30px;
  font-size: 14px;
}
</style>
