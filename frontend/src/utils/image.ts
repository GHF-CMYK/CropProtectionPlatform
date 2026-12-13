const MAX_EDGE = 1920
const JPEG_QUALITY = 0.9

function loadImage(file: File): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const image = new Image()
    image.onload = () => {
      URL.revokeObjectURL(url)
      resolve(image)
    }
    image.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('无法读取图片。'))
    }
    image.src = url
  })
}

/**
 * 把相册/相机得到的图片统一成边长不超过 1920 的 JPEG。
 * 顺带解决：iPhone HEIC 格式后端不支持、手机照片过大、EXIF 方向未旋转。
 * 转换失败时退回原文件，不阻断识别流程。
 */
export async function prepareImageFile(file: File): Promise<File> {
  if (!file.type.startsWith('image/')) {
    return file
  }
  try {
    const image = await loadImage(file)
    const sourceWidth = image.naturalWidth || image.width
    const sourceHeight = image.naturalHeight || image.height
    if (!sourceWidth || !sourceHeight) {
      return file
    }
    const scale = Math.min(1, MAX_EDGE / Math.max(sourceWidth, sourceHeight))
    const width = Math.max(1, Math.round(sourceWidth * scale))
    const height = Math.max(1, Math.round(sourceHeight * scale))

    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    const context = canvas.getContext('2d')
    if (!context) {
      return file
    }
    context.drawImage(image, 0, 0, width, height)

    const blob = await new Promise<Blob | null>((resolve) => {
      canvas.toBlob(resolve, 'image/jpeg', JPEG_QUALITY)
    })
    if (!blob) {
      return file
    }
    const baseName = file.name.replace(/\.[^.]+$/, '') || `photo_${Date.now()}`
    return new File([blob], `${baseName}.jpg`, {
      type: 'image/jpeg',
      lastModified: Date.now(),
    })
  } catch {
    return file
  }
}
