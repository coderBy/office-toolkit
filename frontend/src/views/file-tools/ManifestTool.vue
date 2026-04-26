<template>
  <div class="tool-section">
    <el-alert title="支持导出目录文件清单到 CSV 或 JSON，适合交付登记、资产盘点、素材清单和归档审核。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectSourceDir">选择源目录</el-button>
      <el-button @click="selectTargetDir">选择输出目录</el-button>
      <el-button :disabled="!sourceDir" @click="scanSource" :loading="isInspecting">扫描目录</el-button>
      <span class="file-info" v-if="sourceDir">源目录：{{ sourceDir }}</span>
      <span class="file-info" v-if="outputDir">输出目录：{{ outputDir }}</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">目录概览</el-divider>
      <div class="summary-row">
        <div class="summary-item">总项目：{{ inspection.summary.total_items }}</div>
        <div class="summary-item">文件：{{ inspection.summary.files }}</div>
        <div class="summary-item">文件夹：{{ inspection.summary.directories }}</div>
        <div class="summary-item">总体积：{{ formatFileSize(inspection.summary.total_size) }}</div>
      </div>
    </div>

    <div class="settings" v-if="sourceDir">
      <el-divider content-position="left">导出设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="递归扫描">
          <el-switch v-model="recursive" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="包含文件">
          <el-switch v-model="includeFiles" active-text="包含" inactive-text="不包含" />
        </el-form-item>
        <el-form-item label="包含文件夹">
          <el-switch v-model="includeDirs" active-text="包含" inactive-text="不包含" />
        </el-form-item>
        <el-form-item label="输出格式">
          <el-select v-model="outputFormat" style="width: 220px;">
            <el-option label="CSV" value="csv" />
            <el-option label="JSON" value="json" />
          </el-select>
        </el-form-item>
        <el-form-item label="输出文件名">
          <el-input v-model="outputName" placeholder="file_manifest" />
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startExport" :loading="isRunning">导出文件清单</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '导出完成' : '导出失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">记录数：{{ result.record_count || 0 }}</div>
            <div class="summary-item">输出文件：{{ result.output_path || '-' }}</div>
          </div>
          <div class="result-actions">
            <el-button plain v-if="result.output_dir" @click="openPath(result.output_dir)">打开输出目录</el-button>
          </div>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import './fileToolShared.css'
import { ensureDesktopEnv, formatFileSize, inspectDirectory, openPath, selectDirectory } from './useFileToolCommon'

const sourceDir = ref('')
const outputDir = ref('')
const inspection = ref(null)
const result = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const recursive = ref(true)
const includeFiles = ref(true)
const includeDirs = ref(true)
const outputFormat = ref('csv')
const outputName = ref('file_manifest')

const selectSourceDir = async () => {
  const dir = await selectDirectory()
  if (dir) {
    sourceDir.value = dir
    inspection.value = null
    result.value = null
  }
}

const selectTargetDir = async () => {
  const dir = await selectDirectory()
  if (dir) {
    outputDir.value = dir
  }
}

const scanSource = async () => {
  await inspectDirectory(sourceDir.value, {
    recursive: recursive.value,
    include_files: includeFiles.value,
    include_dirs: includeDirs.value
  }, isInspecting, inspection)
}

const startExport = async () => {
  if (!sourceDir.value) {
    ElMessage.warning('请先选择源目录')
    return
  }
  if (!outputDir.value) {
    ElMessage.warning('请先选择输出目录')
    return
  }
  if (!includeFiles.value && !includeDirs.value) {
    ElMessage.warning('文件和文件夹至少要包含一种')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.export_manifest(sourceDir.value, outputDir.value, {
      recursive: recursive.value,
      include_files: includeFiles.value,
      include_dirs: includeDirs.value,
      output_format: outputFormat.value,
      output_name: outputName.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '文件清单导出完成')
    } else {
      ElMessage.error(response.message || '文件清单导出失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
