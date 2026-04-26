import { ElMessage } from 'element-plus'

export const isDesktopEnv = () => {
  return !!(window.pywebview && window.pywebview.api && window.pywebview.api.file)
}

export const ensureDesktopEnv = () => {
  if (!isDesktopEnv()) {
    ElMessage.warning('请在桌面客户端环境中运行此功能')
    return false
  }
  return true
}

export const formatFileSize = (size) => {
  const value = Number(size || 0)
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`
  return `${(value / 1024 / 1024 / 1024).toFixed(2)} GB`
}

export const selectDirectory = async () => {
  if (!ensureDesktopEnv()) return ''
  return await window.pywebview.api.file.select_directory()
}

export const openPath = async (path) => {
  if (!path) return
  if (!ensureDesktopEnv()) return
  const result = await window.pywebview.api.file.open_in_explorer(path)
  if (result?.success) {
    ElMessage.success(result.message || '已打开目标位置')
  } else {
    ElMessage.error(result?.message || '打开失败')
  }
}

export const inspectDirectory = async (directory, options, loadingRef, targetRef, showSuccessMessage = true) => {
  if (!directory) {
    ElMessage.warning('请先选择目录')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    loadingRef.value = true
    const result = await window.pywebview.api.file.inspect_directory(directory, options || {})
    if (result.success) {
      targetRef.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || '目录扫描完成')
      }
    } else {
      ElMessage.error(result.message || '目录扫描失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    loadingRef.value = false
  }
}
