import type { Ref } from 'vue'
import type { PredictionItem } from '@/types/prediction'

const BOX_COLORS = ['#00c853', '#ffd600', '#ff5252', '#40c4ff', '#e040fb']

type Drawable = HTMLImageElement | HTMLVideoElement

function sourceSize(source: Drawable): { width: number; height: number } {
  if (source instanceof HTMLVideoElement) {
    return { width: source.videoWidth, height: source.videoHeight }
  }
  return { width: source.naturalWidth, height: source.naturalHeight }
}

export function useDetectionCanvas(canvasRef: Ref<HTMLCanvasElement | null>) {
  function draw(source: Drawable, detections: PredictionItem[], heatmap: boolean): void {
    const canvas = canvasRef.value
    if (!canvas) {
      return
    }
    const { width, height } = sourceSize(source)
    if (!width || !height) {
      return
    }
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width
      canvas.height = height
    }
    const context = canvas.getContext('2d')
    if (!context) {
      return
    }

    context.clearRect(0, 0, width, height)
    context.drawImage(source, 0, 0, width, height)

    if (heatmap) {
      for (const detection of detections) {
        const bbox = detection.bbox
        if (!bbox || bbox.length < 4) {
          continue
        }
        const [x1, y1, x2, y2] = bbox
        const centerX = (x1 + x2) / 2
        const centerY = (y1 + y2) / 2
        const radius = Math.max(Math.abs(x2 - x1), Math.abs(y2 - y1)) * 0.75
        const gradient = context.createRadialGradient(
          centerX,
          centerY,
          0,
          centerX,
          centerY,
          Math.max(radius, 1),
        )
        gradient.addColorStop(0, 'rgba(255, 210, 60, 0.55)')
        gradient.addColorStop(0.5, 'rgba(255, 120, 60, 0.22)')
        gradient.addColorStop(1, 'rgba(255, 80, 40, 0)')
        context.fillStyle = gradient
        context.fillRect(0, 0, width, height)
      }
    }

    detections.forEach((detection, index) => {
      const bbox = detection.bbox
      if (!bbox || bbox.length < 4) {
        return
      }
      const [x1, y1, x2, y2] = bbox
      const color = BOX_COLORS[index % BOX_COLORS.length]
      const lineWidth = Math.max(2, Math.round(width / 320))
      context.strokeStyle = color
      context.lineWidth = lineWidth
      context.strokeRect(x1, y1, x2 - x1, y2 - y1)

      const label = `${detection.label} ${(detection.confidence * 100).toFixed(1)}%`
      context.font = `${Math.max(12, Math.round(width / 60))}px "Trebuchet MS", sans-serif`
      const padding = Math.max(4, Math.round(width / 300))
      const textWidth = context.measureText(label).width
      const textHeight = Math.max(16, Math.round(width / 45))
      const labelY = Math.max(0, y1 - textHeight - padding * 2)

      context.fillStyle = color
      context.fillRect(x1, labelY, textWidth + padding * 2, textHeight + padding)
      context.fillStyle = '#10241a'
      context.fillText(label, x1 + padding, labelY + textHeight)
    })
  }

  function clear(): void {
    const canvas = canvasRef.value
    if (!canvas) {
      return
    }
    canvas.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height)
  }

  return { draw, clear }
}
