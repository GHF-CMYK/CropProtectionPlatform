import { ref, shallowRef } from 'vue'

export type StreamMode = 'camera' | 'screen'

export function useMediaStream() {
  const stream = shallowRef<MediaStream | null>(null)
  const active = ref(false)
  const mode = ref<StreamMode | null>(null)
  const error = ref('')

  async function start(nextMode: StreamMode): Promise<MediaStream | null> {
    stop()
    error.value = ''
    try {
      const media =
        nextMode === 'camera'
          ? await navigator.mediaDevices.getUserMedia({
              video: { facingMode: 'environment' },
              audio: false,
            })
          : await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false })

      stream.value = media
      active.value = true
      mode.value = nextMode
      media.getVideoTracks().forEach((track) => {
        track.addEventListener('ended', () => stop(), { once: true })
      })
      return media
    } catch (err) {
      error.value = err instanceof Error ? err.message : '无法获取摄像头或屏幕共享。'
      stop()
      return null
    }
  }

  function stop(): void {
    stream.value?.getTracks().forEach((track) => track.stop())
    stream.value = null
    active.value = false
    mode.value = null
  }

  async function captureFrame(
    video: HTMLVideoElement | null,
    filename = `capture_${Date.now()}.jpg`,
  ): Promise<File | null> {
    if (!video || !video.videoWidth || !video.videoHeight) {
      return null
    }
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const context = canvas.getContext('2d')
    if (!context) {
      return null
    }
    context.drawImage(video, 0, 0, canvas.width, canvas.height)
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

  return { stream, active, mode, error, start, stop, captureFrame }
}
