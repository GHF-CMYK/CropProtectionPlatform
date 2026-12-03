import { ref } from 'vue'

export function useScreenRecorder() {
  const recording = ref(false)
  const error = ref('')
  let recorder: MediaRecorder | null = null
  let chunks: BlobPart[] = []

  function start(stream: MediaStream): boolean {
    if (recorder) {
      return false
    }
    try {
      chunks = []
      const mimeType = MediaRecorder.isTypeSupported('video/webm;codecs=vp9')
        ? 'video/webm;codecs=vp9'
        : 'video/webm'
      recorder = new MediaRecorder(stream, { mimeType })
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          chunks.push(event.data)
        }
      }
      recorder.start(1000)
      recording.value = true
      error.value = ''
      return true
    } catch (err) {
      error.value = err instanceof Error ? err.message : '无法开始录制。'
      recorder = null
      recording.value = false
      return false
    }
  }

  function stop(): Promise<Blob | null> {
    const current = recorder
    recorder = null
    recording.value = false
    if (!current || current.state === 'inactive') {
      return Promise.resolve(null)
    }
    return new Promise((resolve) => {
      current.onstop = () => {
        resolve(new Blob(chunks, { type: 'video/webm' }))
      }
      current.stop()
    })
  }

  function download(blob: Blob): void {
    const url = URL.createObjectURL(blob)
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `recognize_recording_${Date.now()}.webm`
    document.body.appendChild(anchor)
    anchor.click()
    anchor.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1500)
  }

  return { recording, error, start, stop, download }
}
