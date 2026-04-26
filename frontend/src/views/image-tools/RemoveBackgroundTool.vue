<template>
  <div class="tool-section">
    <el-alert title="适合纯色或浅色背景图片，支持透明背景导出和纯色底替换，可用于商品主图和证件照预处理。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectFiles">选择图片</el-button>
      <el-button :disabled="files.length === 0" @click="inspectFiles" :loading="isInspecting">检查源图片</el-button>
      <span class="file-info" v-if="files.length > 0">已选择 {{ files.length }} 张图片，预览基于第 1 张实时生成</span>
    </div>

    <div class="image-preview-workspace" v-if="preview">
      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">原图</div>
            <div class="image-preview-tip">便于判断当前背景复杂度是否适合快速去底。</div>
          </div>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface is-checkerboard">
            <img :src="preview.preview_url" :alt="preview.name" class="image-preview-image" />
          </div>
        </div>
      </div>

      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">去背景预览</div>
            <div class="image-preview-tip">透明模式显示棋盘格，纯色模式直接展示替换底色效果。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">容差 {{ tolerance }}</span>
          <span class="image-preview-badge">羽化 {{ feather }}</span>
          <span class="image-preview-badge">{{ outputMode === 'transparent' ? '透明背景' : `纯色底 ${backgroundColor}` }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface" :class="{ 'is-checkerboard': outputMode === 'transparent' }">
            <canvas ref="previewCanvasRef" class="image-preview-canvas" />
          </div>
        </div>
      </div>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">去背景设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="输出模式">
          <el-radio-group v-model="outputMode">
            <el-radio value="transparent">透明背景</el-radio>
            <el-radio value="solid">纯色背景</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="识别容差">
          <el-input-number v-model="tolerance" :min="1" :max="150" />
        </el-form-item>
        <el-form-item label="边缘羽化">
          <el-input-number v-model="feather" :min="0" :max="150" />
        </el-form-item>
        <el-form-item label="替换背景色" v-if="outputMode === 'solid'">
          <el-input v-model="backgroundColor" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="输出格式">
          <el-select v-model="outputFormat" style="width: 220px;">
            <el-option label="PNG" value="png" />
            <el-option label="JPG" value="jpg" />
            <el-option label="WEBP" value="webp" />
          </el-select>
        </el-form-item>
        <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(outputFormat)">
          <el-slider v-model="quality" :min="30" :max="100" show-input />
        </el-form-item>
        <el-form-item label="命名模板">
          <el-input v-model="nameTemplate" placeholder="{image_name}_bg_removed" />
        </el-form-item>
        <el-form-item label="创建子文件夹">
          <el-switch v-model="createSubfolder" active-text="是" inactive-text="否" />
        </el-form-item>
        <el-form-item label="同名文件策略">
          <el-select v-model="existStrategy" style="width: 220px;">
            <el-option label="自动重命名" value="rename" />
            <el-option label="覆盖现有文件" value="overwrite" />
            <el-option label="跳过已存在文件" value="skip" />
          </el-select>
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startRemoveBackground" :loading="isRunning">开始去背景并选择输出目录</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '处理完成' : '处理失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">生成文件：{{ result.created_count || 0 }}</div>
            <div class="summary-item">输出目录：{{ result.output_dir || '-' }}</div>
          </div>
          <div class="result-actions" v-if="result.output_dir">
            <el-button plain @click="openPath(result.output_dir)">打开输出目录</el-button>
          </div>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './imageToolPreview.css'
import { renderRemoveBackgroundPreview } from './imagePreviewUtils'
import {
  ensureDesktopEnv,
  inspectImageList,
  loadPreviewImage,
  openPath,
  selectMultipleImages,
  selectOutputDirectory
} from './useImageToolCommon'

const files = ref([])
const inspection = ref(null)
const result = ref(null)
const preview = ref(null)
const previewCanvasRef = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const outputMode = ref('transparent')
const tolerance = ref(36)
const feather = ref(20)
const backgroundColor = ref('#FFFFFF')
const outputFormat = ref('png')
const quality = ref(92)
const nameTemplate = ref('{image_name}_bg_removed')
const createSubfolder = ref(true)
const existStrategy = ref('rename')

const refreshPreview = async () => {
  if (files.value.length === 0) {
    preview.value = null
    return
  }
  preview.value = await loadPreviewImage(files.value[0], 1600)
  await nextTick()
  renderPreview()
}

const renderPreview = () => {
  const canvas = previewCanvasRef.value
  if (!canvas || !preview.value?.image) return
  renderRemoveBackgroundPreview(canvas, preview.value.image, {
    outputMode: outputMode.value,
    tolerance: tolerance.value,
    feather: feather.value,
    backgroundColor: backgroundColor.value
  })
}

watch(files, refreshPreview)
watch([preview, outputMode, tolerance, feather, backgroundColor], () => nextTick(renderPreview))

const selectFiles = async () => {
  const selected = await selectMultipleImages()
  if (selected.length > 0) {
    files.value = selected
    inspection.value = null
    result.value = null
  }
}

const inspectFiles = async () => {
  await inspectImageList(files.value, isInspecting, inspection)
}

const startRemoveBackground = async () => {
  if (files.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.remove_background(files.value, outputDir, {
      output_mode: outputMode.value,
      tolerance: tolerance.value,
      feather: feather.value,
      background_color: backgroundColor.value,
      output_format: outputFormat.value,
      quality: quality.value,
      output_name_template: nameTemplate.value,
      create_subfolder: createSubfolder.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '去背景完成')
    } else {
      ElMessage.error(response.message || '去背景失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
