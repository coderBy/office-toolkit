<template>
  <div class="tool-section">
    <el-alert title="支持网格拼图、横向拼接、纵向拼接，可快速生成九宫格、电商详情长图和活动海报底图。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectFiles">选择图片</el-button>
      <el-button :disabled="files.length === 0" @click="inspectFiles" :loading="isInspecting">检查源图片</el-button>
      <span class="file-info" v-if="files.length > 0">已选择 {{ files.length }} 张图片，缩略图支持拖拽调整拼接顺序</span>
    </div>

    <div class="image-preview-workspace" v-if="previewItems.length > 0">
      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">拼图排版预览</div>
            <div class="image-preview-tip">布局方式、间距、边距和铺图模式实时更新，客户能直接确认版面效果。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ layoutModeLabel }}</span>
          <span class="image-preview-badge">{{ fillMode === 'contain' ? '完整显示' : '裁切铺满' }}</span>
          <span class="image-preview-badge">{{ cellWidth }} x {{ cellHeight }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface">
            <canvas ref="previewCanvasRef" class="image-preview-canvas" />
          </div>
        </div>
        <div class="image-preview-thumbs">
          <div
            v-for="(item, index) in previewItems"
            :key="item.path"
            class="image-preview-thumb is-sortable"
            :class="{ 'is-dragging': draggingIndex === index }"
            draggable="true"
            @dragstart="startThumbDrag($event, index)"
            @dragover.prevent
            @drop="dropThumb(index)"
            @dragend="endThumbDrag"
          >
            <img :src="item.preview_url" :alt="item.name" />
            <span class="image-preview-thumb-order">{{ index + 1 }}</span>
          </div>
        </div>
        <div class="image-preview-empty">拖动缩略图可调整最终拼图顺序，左到右、上到下会按照这里的排列生成。</div>
      </div>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">拼图设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="布局方式">
          <el-radio-group v-model="layoutMode">
            <el-radio value="grid">网格拼图</el-radio>
            <el-radio value="horizontal">横向拼接</el-radio>
            <el-radio value="vertical">纵向拼接</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="列数" v-if="layoutMode === 'grid'">
          <el-input-number v-model="columns" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="单元格宽度">
          <el-input-number v-model="cellWidth" :min="50" :max="5000" />
        </el-form-item>
        <el-form-item label="单元格高度">
          <el-input-number v-model="cellHeight" :min="50" :max="5000" />
        </el-form-item>
        <el-form-item label="铺图方式">
          <el-radio-group v-model="fillMode">
            <el-radio value="contain">完整显示</el-radio>
            <el-radio value="cover">裁切铺满</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="图片间距">
          <el-input-number v-model="gap" :min="0" :max="500" />
        </el-form-item>
        <el-form-item label="外边距">
          <el-input-number v-model="padding" :min="0" :max="500" />
        </el-form-item>
        <el-form-item label="背景颜色">
          <el-input v-model="backgroundColor" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="输出格式">
          <el-select v-model="outputFormat" style="width: 220px;">
            <el-option label="JPG" value="jpg" />
            <el-option label="PNG" value="png" />
            <el-option label="WEBP" value="webp" />
          </el-select>
        </el-form-item>
        <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(outputFormat)">
          <el-slider v-model="quality" :min="30" :max="100" show-input />
        </el-form-item>
        <el-form-item label="输出文件名">
          <el-input v-model="outputName" placeholder="image_collage" />
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startCollage" :loading="isRunning">开始拼图并选择输出目录</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '拼图完成' : '拼图失败'" :type="result.success ? 'success' : 'error'" :closable="false">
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
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './imageToolPreview.css'
import { renderCollagePreview } from './imagePreviewUtils'
import {
  ensureDesktopEnv,
  inspectImageList,
  loadPreviewImages,
  openPath,
  selectMultipleImages,
  selectOutputDirectory
} from './useImageToolCommon'

const files = ref([])
const inspection = ref(null)
const result = ref(null)
const previewItems = ref([])
const previewCanvasRef = ref(null)
const draggingIndex = ref(-1)
const isInspecting = ref(false)
const isRunning = ref(false)
const layoutMode = ref('grid')
const columns = ref(3)
const cellWidth = ref(600)
const cellHeight = ref(600)
const fillMode = ref('contain')
const gap = ref(16)
const padding = ref(24)
const backgroundColor = ref('#FFFFFF')
const outputFormat = ref('jpg')
const quality = ref(92)
const outputName = ref('image_collage')

const layoutModeMap = {
  grid: '网格拼图',
  horizontal: '横向拼接',
  vertical: '纵向拼接'
}
const layoutModeLabel = computed(() => layoutModeMap[layoutMode.value] || layoutMode.value)

const refreshPreview = async () => {
  if (files.value.length < 2) {
    previewItems.value = []
    return
  }
  previewItems.value = await loadPreviewImages(files.value, { maxSide: 800, limit: 20 })
  await nextTick()
  renderPreview()
}

const renderPreview = () => {
  const canvas = previewCanvasRef.value
  if (!canvas || previewItems.value.length < 2) return
  renderCollagePreview(canvas, previewItems.value, {
    layoutMode: layoutMode.value,
    columns: columns.value,
    cellWidth: cellWidth.value,
    cellHeight: cellHeight.value,
    fillMode: fillMode.value,
    gap: gap.value,
    padding: padding.value,
    backgroundColor: backgroundColor.value
  })
}

watch(files, refreshPreview)
watch([previewItems, layoutMode, columns, cellWidth, cellHeight, fillMode, gap, padding, backgroundColor], () => nextTick(renderPreview))

const startThumbDrag = (event, index) => {
  event.dataTransfer?.setData('text/plain', String(index))
  draggingIndex.value = index
}

const dropThumb = (targetIndex) => {
  const sourceIndex = draggingIndex.value
  if (sourceIndex < 0 || sourceIndex === targetIndex) {
    draggingIndex.value = -1
    return
  }
  const nextPreviewItems = [...previewItems.value]
  const [movedPreview] = nextPreviewItems.splice(sourceIndex, 1)
  nextPreviewItems.splice(targetIndex, 0, movedPreview)
  previewItems.value = nextPreviewItems
  const orderedPreviewPaths = nextPreviewItems.map((item) => item.path)
  const previewPathSet = new Set(orderedPreviewPaths)
  const remainingPaths = files.value.filter((path) => !previewPathSet.has(path))
  files.value = [...orderedPreviewPaths, ...remainingPaths]
  draggingIndex.value = -1
}

const endThumbDrag = () => {
  draggingIndex.value = -1
}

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

const startCollage = async () => {
  if (files.value.length < 2) {
    ElMessage.warning('拼图至少需要 2 张图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.create_collage(files.value, outputDir, {
      layout_mode: layoutMode.value,
      columns: columns.value,
      cell_width: cellWidth.value,
      cell_height: cellHeight.value,
      fill_mode: fillMode.value,
      gap: gap.value,
      padding: padding.value,
      background_color: backgroundColor.value,
      output_format: outputFormat.value,
      quality: quality.value,
      output_name: outputName.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '拼图完成')
    } else {
      ElMessage.error(response.message || '拼图失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
