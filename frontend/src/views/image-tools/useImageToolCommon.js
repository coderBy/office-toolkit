import { ElMessage } from 'element-plus'

export const isDesktopEnv = () => {
  return !!(window.pywebview && window.pywebview.api && window.pywebview.api.image)
}

export const ensureDesktopEnv = () => {
  if (!isDesktopEnv()) {
    ElMessage.warning('请在桌面客户端环境中运行此功能')
    return false
  }
  return true
}

export const getFileName = (path) => {
  return path ? path.split('\\').pop().split('/').pop() : ''
}

export const formatFileSize = (size) => {
  const value = Number(size || 0)
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`
  return `${(value / 1024 / 1024 / 1024).toFixed(2)} GB`
}

export const openPath = async (path) => {
  if (!path) return
  if (!ensureDesktopEnv()) return
  const result = await window.pywebview.api.image.open_in_explorer(path)
  if (result?.success) {
    ElMessage.success(result.message || '已打开目标位置')
  } else {
    ElMessage.error(result?.message || '打开失败')
  }
}

export const selectSingleImage = async () => {
  if (!ensureDesktopEnv()) return ''
  return await window.pywebview.api.image.select_image_file()
}

export const selectMultipleImages = async () => {
  if (!ensureDesktopEnv()) return []
  const files = await window.pywebview.api.image.select_image_files()
  return files ? Array.from(new Set(files)) : []
}

export const selectOutputDirectory = async () => {
  if (!ensureDesktopEnv()) return ''
  return await window.pywebview.api.image.select_output_directory()
}

export const inspectImageList = async (files, loadingRef, targetRef, showSuccessMessage = true) => {
  if (!files || files.length === 0) {
    ElMessage.warning('请先选择图片')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    loadingRef.value = true
    const result = await window.pywebview.api.image.inspect_images(files)
    if (result.success) {
      targetRef.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || '检查完成')
      }
    } else {
      ElMessage.error(result.message || '检查失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    loadingRef.value = false
  }
}

export const inspectMetadataList = async (files, loadingRef, targetRef, showSuccessMessage = true) => {
  if (!files || files.length === 0) {
    ElMessage.warning('请先选择图片')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    loadingRef.value = true
    const result = await window.pywebview.api.image.inspect_image_metadata(files)
    if (result.success) {
      targetRef.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || '元数据读取完成')
      }
    } else {
      ElMessage.error(result.message || '元数据读取失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    loadingRef.value = false
  }
}

export const fetchImagePreview = async (filePath, maxSide = 1600, showErrorMessage = false) => {
  if (!filePath) return null
  if (!ensureDesktopEnv()) return null

  try {
    const result = await window.pywebview.api.image.get_image_preview(filePath, maxSide)
    if (result?.success && result.item?.preview_url) {
      return result.item
    }
    if (showErrorMessage) {
      ElMessage.error(result?.message || '读取图片预览失败')
    }
    return null
  } catch (error) {
    if (showErrorMessage) {
      ElMessage.error(`读取图片预览失败: ${error}`)
    }
    return null
  }
}

export const fetchImagePreviews = async (filePaths, options = {}, showErrorMessage = false) => {
  const files = Array.isArray(filePaths) ? filePaths.filter(Boolean) : []
  if (files.length === 0) return []
  if (!ensureDesktopEnv()) return []

  const { maxSide = 1200, limit = 9 } = options
  try {
    const result = await window.pywebview.api.image.get_image_previews(files, maxSide, limit)
    if (result?.success && Array.isArray(result.items)) {
      return result.items
    }
    if (showErrorMessage) {
      ElMessage.error(result?.message || '批量读取图片预览失败')
    }
    return []
  } catch (error) {
    if (showErrorMessage) {
      ElMessage.error(`批量读取图片预览失败: ${error}`)
    }
    return []
  }
}

export const loadImageElement = (src) => {
  return new Promise((resolve, reject) => {
    if (!src) {
      reject(new Error('图片地址为空'))
      return
    }

    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error('图片加载失败'))
    image.src = src
  })
}

export const loadPreviewImage = async (filePath, maxSide = 1600, showErrorMessage = false) => {
  const preview = await fetchImagePreview(filePath, maxSide, showErrorMessage)
  if (!preview) return null
  try {
    const image = await loadImageElement(preview.preview_url)
    return {
      ...preview,
      image
    }
  } catch (error) {
    if (showErrorMessage) {
      ElMessage.error(`加载图片失败: ${error}`)
    }
    return null
  }
}

export const loadPreviewImages = async (filePaths, options = {}, showErrorMessage = false) => {
  const previews = await fetchImagePreviews(filePaths, options, showErrorMessage)
  if (previews.length === 0) return []

  const loaded = await Promise.all(
    previews.map(async (preview) => {
      try {
        const image = await loadImageElement(preview.preview_url)
        return {
          ...preview,
          image
        }
      } catch (error) {
        return null
      }
    })
  )

  return loaded.filter(Boolean)
}
