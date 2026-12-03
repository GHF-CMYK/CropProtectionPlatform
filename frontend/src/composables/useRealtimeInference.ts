import { onBeforeUnmount, ref } from 'vue'
import { predictionApi } from '@/api/prediction'
import type { PredictData, PredictOptions } from '@/types/prediction'

interface RealtimeOptions {
  getFrame: () => Promise<File | null>
  getOptions: () => PredictOptions
  fps: number
  onResult: (data: PredictData) => void
  onError: (message: string) => void
}

export function useRealtimeInference() {
  const running = ref(false)
  let timer: number | null = null
  let busy = false
  let cancelled = false

  function start(options: RealtimeOptions): void {
    stop()
    running.value = true
    cancelled = false
    const interval = Math.max(600, Math.round(1000 / Math.max(1, options.fps)))

    const tick = async (): Promise<void> => {
      if (cancelled || busy) {
        return
      }
      busy = true
      try {
        const frame = await options.getFrame()
        if (frame && !cancelled) {
          const data = await predictionApi.predict(frame, {
            ...options.getOptions(),
            includeAiAdvice: false,
            realtimeMode: true,
          })
          if (!cancelled) {
            options.onResult(data)
          }
        }
      } catch (err) {
        if (!cancelled) {
          options.onError(err instanceof Error ? err.message : '实时识别失败。')
        }
      } finally {
        busy = false
      }
    }

    void tick()
    timer = window.setInterval(() => {
      void tick()
    }, interval)
  }

  function stop(): void {
    cancelled = true
    running.value = false
    if (timer !== null) {
      window.clearInterval(timer)
      timer = null
    }
  }

  onBeforeUnmount(stop)

  return { running, start, stop }
}
