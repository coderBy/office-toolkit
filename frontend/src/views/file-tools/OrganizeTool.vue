<template>
  <div class="tool-section">
    <el-alert title="支持按扩展名、修改月份、首字母、文件大小批量整理，可复制或移动，适合归档盘和交付包整理。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectSourceDir">选择源目录</el-button>
      <el-button @click="selectTargetDir">选择输出目录</el-button>
      <el-button :disabled="!sourceDir" @click="scanSource" :loading="isInspecting">扫描源目录</el-button>
      <span class="file-info" v-if="sourceDir">源目录：{{ sourceDir }}</span>
      <span class="file-info" v-if="outputDir">输出目录：{{ outputDir }}</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">源目录概览</el-divider>
      <div class="summary-row">
        <div class="summary-item">总项目：{{ inspection.summary.total_items }}</div>
        <div class="summary-item">文件：{{ inspection.summary.files }}</div>
        <div class="summary-item">总体积：{{ formatFileSize(inspection.summary.total_size) }}</div>
      </div>
    </div>

    <div class="settings" v-if="sourceDir">
      <el-divider content-position="left">整理设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="整理方式">
          <el-radio-group v-model="action">
            <el-radio value="copy">复制归类</el-radio>
            <el-radio value="move">移动归类</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="归类规则">
          <el-select v-model="organizeBy" style="width: 220px;">
            <el-option label="按扩展名" value="extension" />
            <el-option label="按修改月份" value="modified_date" />
            <el-option label="按首字母" value="first_letter" />
            <el-option label="按文件大小" value="size_range" />
          </el-select>
        </el-form-item>
        <el-form-item label="递归处理">
          <el-switch v-model="recursive" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="扩展名筛选">
          <el-input v-model="extensionsText" type="textarea" :rows="3" placeholder="可选，每行一个扩展名，例如：&#10;pdf&#10;jpg&#10;zip" />
        </el-form-item>
        <el-form-item label="冲突处理策略">
          <el-select v-model="existStrategy" style="width: 220px;">
            <el-option label="自动重命名" value="rename" />
            <el-option label="覆盖现有文件" value="overwrite" />
            <el-option label="跳过已存在文件" value="skip" />
          </el-select>
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startOrganize" :loading="isRunning">开始整理文件</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '整理完成' : '整理失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">处理数量：{{ result.processed_count || 0 }}</div>
            <div class="summary-item">跳过数量：{{ result.skipped_count || 0 }}</div>
          </div>
          <div class="result-actions">
            <el-button plain v-if="outputDir" @click="openPath(outputDir)">打开输出目录</el-button>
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
const action = ref('copy')
const organizeBy = ref('extension')
const recursive = ref(true)
const extensionsText = ref('')
const existStrategy = ref('rename')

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
    include_files: true,
    include_dirs: false,
    extensions_text: extensionsText.value
  }, isInspecting, inspection)
}

const startOrganize = async () => {
  if (!sourceDir.value) {
    ElMessage.warning('请先选择源目录')
    return
  }
  if (!outputDir.value) {
    ElMessage.warning('请先选择输出目录')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.organize_files(sourceDir.value, outputDir.value, {
      action: action.value,
      organize_by: organizeBy.value,
      recursive: recursive.value,
      extensions_text: extensionsText.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '文件整理完成')
    } else {
      ElMessage.error(response.message || '文件整理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
