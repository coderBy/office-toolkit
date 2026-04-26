<template>
  <div class="tool-section">
    <el-alert title="支持按固定比例、固定尺寸和边距裁剪，适合商品图统一比例、活动图留白切除和封面中心裁切。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectFiles">选择图片</el-button>
      <el-button :disabled="files.length === 0" @click="inspectFiles" :loading="isInspecting">检查源图片</el-button>
      <span class="file-info" v-if="files.length > 0">已选择 {{ files.length }} 张图片，预览基于第 1 张实时生成</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">源文件检查</el-divider>
      <div class="summary-row">
        <div class="summary-item">文件总数：{{ inspection.summary.total_files }}</div>
        <div class="summary-item">可用文件：{{ inspection.summary.valid_files }}</div>
        <div class="summary-item">总像素：{{ inspection.summary.total_pixels || 0 }}</div>
      </div>
    </div>

    <div class="image-preview-workspace" v-if="preview">
      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">裁剪区域预览</div>
            <div class="image-preview-tip">拖动参数后即时更新裁剪框，客户可以先确认构图再执行批量处理。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ preview.name }}</span>
          <span class="image-preview-badge">{{ preview.width }} x {{ preview.height }}</span>
          <span class="image-preview-badge">{{ cropModeLabel }}</span>
          <span class="image-preview-badge" v-if="canDragCrop">可拖动裁剪框</span>
          <span class="image-preview-badge" v-if="canResizeCrop">拖拽控制点可缩放</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface">
            <div v-if="previewDisplayStyle" :style="previewDisplayStyle">
              <img :src="preview.preview_url" :alt="preview.name" class="image-preview-image" :style="previewImageStyle" />
              <div
                class="image-preview-crop-box is-draggable"
                :class="{ 'is-active': isDraggingCrop || isResizingCrop, 'is-disabled': !canDragCrop }"
                :style="cropOverlayStyle"
                @mousedown.prevent="startCropDrag"
              >
                <span
                  v-for="handle in cropResizeHandles"
                  :key="handle"
                  class="image-preview-crop-handle"
                  :class="`image-preview-crop-handle--${handle}`"
                  @mousedown.stop.prevent="startCropResize(handle, $event)"
                />
              </div>
            </div>
          </div>
        </div>
        <div class="image-preview-meta">
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">裁剪尺寸</span>
            <span class="image-preview-stat-value">{{ cropSummaryText }}</span>
          </div>
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">输出尺寸</span>
            <span class="image-preview-stat-value">{{ outputSummaryText }}</span>
          </div>
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">锚点</span>
            <span class="image-preview-stat-value">{{ anchorLabel }}</span>
          </div>
        </div>
        <div class="image-preview-empty" v-if="!canDragCrop">按边距裁切时不启用拖拽，请切换到固定比例或固定尺寸后直接拖动裁剪框。</div>
        <div class="image-preview-empty" v-else>拖动框体可改位置，拖动四角或边线控制点可缩放；固定比例模式会自动锁定长宽比。</div>
      </div>

      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">裁后效果预览</div>
            <div class="image-preview-tip">模拟最终成图比例与留白效果，便于提前确认输出尺寸是否合适。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ resizeAfterCrop ? '裁后缩放已开启' : '保持裁后原尺寸' }}</span>
          <span class="image-preview-badge">背景 {{ backgroundColor }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface is-checkerboard">
            <canvas ref="cropPreviewCanvasRef" class="image-preview-canvas" />
          </div>
        </div>
      </div>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">裁剪设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="裁剪模式">
          <el-radio-group v-model="cropMode">
            <el-radio value="ratio">按固定比例</el-radio>
            <el-radio value="size">按固定尺寸</el-radio>
            <el-radio value="margin">按边距裁切</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="目标比例" v-if="cropMode === 'ratio'">
          <el-select v-model="aspectRatio" style="width: 220px;">
            <el-option label="1:1" value="1:1" />
            <el-option label="4:3" value="4:3" />
            <el-option label="3:4" value="3:4" />
            <el-option label="16:9" value="16:9" />
            <el-option label="9:16" value="9:16" />
          </el-select>
        </el-form-item>
        <el-form-item label="裁剪宽度" v-if="cropMode === 'size'">
          <el-input-number v-model="cropWidth" :min="1" :max="20000" />
        </el-form-item>
        <el-form-item label="裁剪高度" v-if="cropMode === 'size'">
          <el-input-number v-model="cropHeight" :min="1" :max="20000" />
        </el-form-item>
        <el-form-item label="左边距" v-if="cropMode === 'margin'">
          <el-input-number v-model="marginLeft" :min="0" :max="20000" />
        </el-form-item>
        <el-form-item label="上边距" v-if="cropMode === 'margin'">
          <el-input-number v-model="marginTop" :min="0" :max="20000" />
        </el-form-item>
        <el-form-item label="右边距" v-if="cropMode === 'margin'">
          <el-input-number v-model="marginRight" :min="0" :max="20000" />
        </el-form-item>
        <el-form-item label="下边距" v-if="cropMode === 'margin'">
          <el-input-number v-model="marginBottom" :min="0" :max="20000" />
        </el-form-item>
        <el-form-item label="裁剪锚点">
          <el-select v-model="anchor" style="width: 220px;">
            <el-option label="居中" value="center" />
            <el-option label="顶部" value="top" />
            <el-option label="底部" value="bottom" />
            <el-option label="左侧" value="left" />
            <el-option label="右侧" value="right" />
            <el-option label="左上" value="top_left" />
            <el-option label="右上" value="top_right" />
            <el-option label="左下" value="bottom_left" />
            <el-option label="右下" value="bottom_right" />
            <el-option label="拖拽定位" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="裁后缩放">
          <el-switch v-model="resizeAfterCrop" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="输出宽度" v-if="resizeAfterCrop">
          <el-input-number v-model="targetWidth" :min="1" :max="20000" />
        </el-form-item>
        <el-form-item label="输出高度" v-if="resizeAfterCrop">
          <el-input-number v-model="targetHeight" :min="1" :max="20000" />
        </el-form-item>
        <el-form-item label="输出格式">
          <el-select v-model="outputFormat" style="width: 220px;">
            <el-option label="跟随原图" value="same" />
            <el-option label="PNG" value="png" />
            <el-option label="JPG" value="jpg" />
            <el-option label="WEBP" value="webp" />
            <el-option label="BMP" value="bmp" />
          </el-select>
        </el-form-item>
        <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(outputFormat)">
          <el-slider v-model="quality" :min="30" :max="100" show-input />
        </el-form-item>
        <el-form-item label="背景颜色">
          <el-input v-model="backgroundColor" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="保留元数据">
          <el-switch v-model="keepMetadata" active-text="保留" inactive-text="移除" />
        </el-form-item>
        <el-form-item label="命名模板">
          <el-input v-model="nameTemplate" placeholder="{image_name}_crop" />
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
        <el-button type="success" size="large" @click="startCrop" :loading="isRunning">开始裁剪并选择输出目录</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '裁剪完成' : '裁剪失败'" :type="result.success ? 'success' : 'error'" :closable="false">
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
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './imageToolPreview.css'
import {
  buildCropBox,
  colorToCss,
  getRenderSize,
  resolveRatioCropSize
} from './imagePreviewUtils'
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
const isInspecting = ref(false)
const isRunning = ref(false)
const cropPreviewCanvasRef = ref(null)
const isDraggingCrop = ref(false)
const isResizingCrop = ref(false)
const customLeftRatio = ref(null)
const customTopRatio = ref(null)
const customCropWidth = ref(null)
const customCropHeight = ref(null)
const cropResizeHandles = ['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w']
let cropPointerState = null
const cropMode = ref('ratio')
const aspectRatio = ref('1:1')
const cropWidth = ref(1080)
const cropHeight = ref(1080)
const marginLeft = ref(0)
const marginTop = ref(0)
const marginRight = ref(0)
const marginBottom = ref(0)
const anchor = ref('center')
const resizeAfterCrop = ref(false)
const targetWidth = ref(1080)
const targetHeight = ref(1080)
const outputFormat = ref('same')
const quality = ref(90)
const backgroundColor = ref('#FFFFFF')
const keepMetadata = ref(true)
const nameTemplate = ref('{image_name}_crop')
const createSubfolder = ref(true)
const existStrategy = ref('rename')

const cropModeLabelMap = {
  ratio: '按固定比例',
  size: '按固定尺寸',
  margin: '按边距裁切'
}

const anchorLabelMap = {
  center: '居中',
  top: '顶部',
  bottom: '底部',
  left: '左侧',
  right: '右侧',
  top_left: '左上',
  top_right: '右上',
  bottom_left: '左下',
  bottom_right: '右下'
}

const previewDisplay = computed(() => {
  if (!preview.value?.image) return null
  return getRenderSize(preview.value.image.width, preview.value.image.height, 520, 360)
})

const cropBox = computed(() => {
  if (!preview.value?.image) return null
  return buildCropBox({
    width: preview.value.image.width,
    height: preview.value.image.height,
    cropMode: cropMode.value,
    aspectRatio: aspectRatio.value,
    cropWidth: cropWidth.value,
    cropHeight: cropHeight.value,
    marginLeft: marginLeft.value,
    marginTop: marginTop.value,
    marginRight: marginRight.value,
    marginBottom: marginBottom.value,
    anchor: anchor.value,
    customLeftRatio: customLeftRatio.value,
    customTopRatio: customTopRatio.value,
    customCropWidth: customCropWidth.value,
    customCropHeight: customCropHeight.value
  })
})

const previewDisplayStyle = computed(() => {
  if (!previewDisplay.value) return null
  return {
    position: 'relative',
    width: `${previewDisplay.value.width}px`,
    height: `${previewDisplay.value.height}px`
  }
})

const previewImageStyle = computed(() => {
  if (!previewDisplay.value) return null
  return {
    width: `${previewDisplay.value.width}px`,
    height: `${previewDisplay.value.height}px`
  }
})

const cropOverlayStyle = computed(() => {
  if (!cropBox.value || !previewDisplay.value || !preview.value?.image) return {}
  const scaleX = previewDisplay.value.width / preview.value.image.width
  const scaleY = previewDisplay.value.height / preview.value.image.height
  return {
    left: `${cropBox.value.left * scaleX}px`,
    top: `${cropBox.value.top * scaleY}px`,
    width: `${cropBox.value.width * scaleX}px`,
    height: `${cropBox.value.height * scaleY}px`,
    cursor: canDragCrop.value ? 'move' : 'not-allowed'
  }
})

const cropModeLabel = computed(() => cropModeLabelMap[cropMode.value] || cropMode.value)
const canDragCrop = computed(() => cropMode.value !== 'margin')
const canResizeCrop = computed(() => cropMode.value !== 'margin')
const anchorLabel = computed(() => {
  if (anchor.value === 'custom') {
    return '拖拽定位'
  }
  return anchorLabelMap[anchor.value] || anchor.value
})
const cropSummaryText = computed(() => {
  if (!cropBox.value) return '-'
  return `${cropBox.value.width} x ${cropBox.value.height}`
})
const outputSummaryText = computed(() => {
  if (!cropBox.value) return '-'
  if (resizeAfterCrop.value) {
    return `${targetWidth.value} x ${targetHeight.value}`
  }
  return `${cropBox.value.width} x ${cropBox.value.height}`
})

const refreshPreview = async () => {
  if (files.value.length === 0) {
    preview.value = null
    return
  }
  preview.value = await loadPreviewImage(files.value[0], 1600)
  await nextTick()
  renderCropPreview()
}

const renderCropPreview = () => {
  const canvas = cropPreviewCanvasRef.value
  if (!canvas || !preview.value?.image || !cropBox.value) return

  const outputWidth = resizeAfterCrop.value ? Math.max(targetWidth.value, 1) : cropBox.value.width
  const outputHeight = resizeAfterCrop.value ? Math.max(targetHeight.value, 1) : cropBox.value.height
  const renderSize = getRenderSize(outputWidth, outputHeight, 520, 360)
  canvas.width = renderSize.width
  canvas.height = renderSize.height
  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)
  ctx.fillStyle = colorToCss(backgroundColor.value, '#FFFFFF')
  ctx.fillRect(0, 0, canvas.width, canvas.height)
  ctx.drawImage(
    preview.value.image,
    cropBox.value.left,
    cropBox.value.top,
    cropBox.value.width,
    cropBox.value.height,
    0,
    0,
    canvas.width,
    canvas.height
  )
}

const resetCustomCropPosition = () => {
  if (anchor.value !== 'custom') {
    customLeftRatio.value = null
    customTopRatio.value = null
  }
}

const resetCustomCropSize = () => {
  if (cropMode.value !== 'ratio') {
    customCropWidth.value = null
    customCropHeight.value = null
  }
}

const stopCropPointer = () => {
  isDraggingCrop.value = false
  isResizingCrop.value = false
  cropPointerState = null
  window.removeEventListener('mousemove', handleCropDrag)
  window.removeEventListener('mouseup', stopCropPointer)
}

const getCropDeltaInImage = (event) => {
  if (!preview.value?.image || !previewDisplay.value || !cropPointerState) return null
  const scaleX = previewDisplay.value.width / preview.value.image.width
  const scaleY = previewDisplay.value.height / preview.value.image.height
  return {
    x: (event.clientX - cropPointerState.startClientX) / scaleX,
    y: (event.clientY - cropPointerState.startClientY) / scaleY
  }
}

const applyCropBoxToParams = (nextBox) => {
  if (!preview.value?.image) return
  const imageWidth = preview.value.image.width
  const imageHeight = preview.value.image.height
  const safeWidth = Math.min(Math.max(Math.round(nextBox.width), 1), imageWidth)
  const safeHeight = Math.min(Math.max(Math.round(nextBox.height), 1), imageHeight)
  const maxLeft = Math.max(imageWidth - safeWidth, 0)
  const maxTop = Math.max(imageHeight - safeHeight, 0)
  const safeLeft = Math.min(Math.max(Math.round(nextBox.left), 0), maxLeft)
  const safeTop = Math.min(Math.max(Math.round(nextBox.top), 0), maxTop)
  anchor.value = 'custom'
  customLeftRatio.value = maxLeft > 0 ? safeLeft / maxLeft : 0
  customTopRatio.value = maxTop > 0 ? safeTop / maxTop : 0

  if (cropMode.value === 'size') {
    cropWidth.value = safeWidth
    cropHeight.value = safeHeight
    customCropWidth.value = null
    customCropHeight.value = null
    return
  }

  if (cropMode.value === 'ratio') {
    customCropWidth.value = safeWidth
    customCropHeight.value = safeHeight
  }
}

const buildRatioResizeBox = (handle, deltaX, deltaY) => {
  if (!cropPointerState?.startBox || !preview.value?.image) return null
  const startBox = cropPointerState.startBox
  const imageWidth = preview.value.image.width
  const imageHeight = preview.value.image.height
  const ratio = startBox.width / Math.max(startBox.height, 1)
  const minWidth = Math.max(Math.min(startBox.width, 40), 20)
  const minHeight = minWidth / ratio
  const centerX = startBox.left + (startBox.width / 2)
  const centerY = startBox.top + (startBox.height / 2)

  const finalizeBox = (box) => {
    if (!box) return null
    const maxLeft = Math.max(imageWidth - box.width, 0)
    const maxTop = Math.max(imageHeight - box.height, 0)
    return {
      left: Math.min(Math.max(box.left, 0), maxLeft),
      top: Math.min(Math.max(box.top, 0), maxTop),
      width: Math.min(Math.max(box.width, 1), imageWidth),
      height: Math.min(Math.max(box.height, 1), imageHeight)
    }
  }

  if (['nw', 'ne', 'sw', 'se'].includes(handle)) {
    const anchorX = handle.includes('w') ? startBox.right : startBox.left
    const anchorY = handle.includes('n') ? startBox.bottom : startBox.top
    const rawWidth = handle.includes('w') ? anchorX - (startBox.left + deltaX) : (startBox.right + deltaX) - anchorX
    const rawHeight = handle.includes('n') ? anchorY - (startBox.top + deltaY) : (startBox.bottom + deltaY) - anchorY
    const availableWidth = handle.includes('w') ? anchorX : imageWidth - anchorX
    const availableHeight = handle.includes('n') ? anchorY : imageHeight - anchorY
    const nextWidth = Math.max(Math.min(rawWidth, availableWidth, availableHeight * ratio), minWidth)
    const nextHeight = Math.max(nextWidth / ratio, minHeight)
    return finalizeBox({
      left: handle.includes('w') ? anchorX - nextWidth : anchorX,
      top: handle.includes('n') ? anchorY - nextHeight : anchorY,
      width: nextWidth,
      height: nextHeight
    })
  }

  if (handle === 'e' || handle === 'w') {
    const fixedLeft = handle === 'e' ? startBox.left : null
    const fixedRight = handle === 'w' ? startBox.right : null
    const rawWidth = handle === 'e'
      ? (startBox.right + deltaX) - startBox.left
      : startBox.right - (startBox.left + deltaX)
    const availableWidth = handle === 'e' ? imageWidth - startBox.left : startBox.right
    const availableHeight = Math.min(centerY, imageHeight - centerY) * 2
    const nextWidth = Math.max(Math.min(rawWidth, availableWidth, availableHeight * ratio), minWidth)
    const nextHeight = Math.max(nextWidth / ratio, minHeight)
    return finalizeBox({
      left: handle === 'e' ? fixedLeft : fixedRight - nextWidth,
      top: centerY - (nextHeight / 2),
      width: nextWidth,
      height: nextHeight
    })
  }

  const fixedTop = handle === 's' ? startBox.top : null
  const fixedBottom = handle === 'n' ? startBox.bottom : null
  const rawHeight = handle === 's'
    ? (startBox.bottom + deltaY) - startBox.top
    : startBox.bottom - (startBox.top + deltaY)
  const availableHeight = handle === 's' ? imageHeight - startBox.top : startBox.bottom
  const availableWidth = Math.min(centerX, imageWidth - centerX) * 2
  const nextHeight = Math.max(Math.min(rawHeight, availableHeight, availableWidth / ratio), minHeight)
  const nextWidth = Math.max(nextHeight * ratio, minWidth)
  return finalizeBox({
    left: centerX - (nextWidth / 2),
    top: handle === 's' ? fixedTop : fixedBottom - nextHeight,
    width: nextWidth,
    height: nextHeight
  })
}

const buildSizeResizeBox = (handle, deltaX, deltaY) => {
  if (!cropPointerState?.startBox || !preview.value?.image) return null
  const startBox = cropPointerState.startBox
  const minSize = 20
  const imageWidth = preview.value.image.width
  const imageHeight = preview.value.image.height
  let left = startBox.left
  let top = startBox.top
  let right = startBox.right
  let bottom = startBox.bottom

  if (handle.includes('w')) {
    left = Math.min(Math.max(startBox.left + deltaX, 0), right - minSize)
  }
  if (handle.includes('e')) {
    right = Math.max(Math.min(startBox.right + deltaX, imageWidth), left + minSize)
  }
  if (handle.includes('n')) {
    top = Math.min(Math.max(startBox.top + deltaY, 0), bottom - minSize)
  }
  if (handle.includes('s')) {
    bottom = Math.max(Math.min(startBox.bottom + deltaY, imageHeight), top + minSize)
  }

  return {
    left,
    top,
    width: right - left,
    height: bottom - top
  }
}

const handleCropDrag = (event) => {
  if (!cropPointerState || !preview.value?.image || !cropBox.value || !previewDisplay.value) return
  const delta = getCropDeltaInImage(event)
  if (!delta) return

  if (cropPointerState.mode === 'move') {
    const maxLeft = Math.max(preview.value.image.width - cropBox.value.width, 0)
    const maxTop = Math.max(preview.value.image.height - cropBox.value.height, 0)
    applyCropBoxToParams({
      left: Math.min(Math.max(cropPointerState.startLeft + delta.x, 0), maxLeft),
      top: Math.min(Math.max(cropPointerState.startTop + delta.y, 0), maxTop),
      width: cropPointerState.startBox.width,
      height: cropPointerState.startBox.height
    })
    return
  }

  const nextBox = cropMode.value === 'ratio'
    ? buildRatioResizeBox(cropPointerState.handle, delta.x, delta.y)
    : buildSizeResizeBox(cropPointerState.handle, delta.x, delta.y)
  if (nextBox) {
    applyCropBoxToParams(nextBox)
  }
}

const startCropDrag = (event) => {
  if (!canDragCrop.value || !cropBox.value || !preview.value?.image || !previewDisplay.value) return
  cropPointerState = {
    mode: 'move',
    startClientX: event.clientX,
    startClientY: event.clientY,
    startLeft: cropBox.value.left,
    startTop: cropBox.value.top,
    startBox: { ...cropBox.value }
  }
  isDraggingCrop.value = true
  window.addEventListener('mousemove', handleCropDrag)
  window.addEventListener('mouseup', stopCropPointer)
}

const startCropResize = (handle, event) => {
  if (!canResizeCrop.value || !cropBox.value || !preview.value?.image || !previewDisplay.value) return
  cropPointerState = {
    mode: 'resize',
    handle,
    startClientX: event.clientX,
    startClientY: event.clientY,
    startBox: { ...cropBox.value }
  }
  isResizingCrop.value = true
  window.addEventListener('mousemove', handleCropDrag)
  window.addEventListener('mouseup', stopCropPointer)
}

watch(files, refreshPreview)
watch(
  [preview, cropBox, resizeAfterCrop, targetWidth, targetHeight, backgroundColor],
  () => nextTick(renderCropPreview)
)
watch(anchor, resetCustomCropPosition)
watch(cropMode, resetCustomCropSize)
watch([cropMode, aspectRatio], () => {
  if (cropMode.value === 'ratio') {
    const maxRatioSize = preview.value?.image
      ? resolveRatioCropSize(preview.value.image.width, preview.value.image.height, aspectRatio.value)
      : null
    if (
      maxRatioSize &&
      customCropWidth.value === maxRatioSize.width &&
      customCropHeight.value === maxRatioSize.height
    ) {
      customCropWidth.value = null
      customCropHeight.value = null
    }
  } else {
    customCropWidth.value = null
    customCropHeight.value = null
  }
})
watch([cropMode, aspectRatio, cropWidth, cropHeight], () => {
  if (anchor.value === 'custom') {
    return
  }
  customLeftRatio.value = null
  customTopRatio.value = null
})

onBeforeUnmount(() => {
  stopCropPointer()
})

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

const startCrop = async () => {
  if (files.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.crop_images(files.value, outputDir, {
      crop_mode: cropMode.value,
      aspect_ratio: aspectRatio.value,
      crop_width: cropWidth.value,
      crop_height: cropHeight.value,
      custom_crop_width: customCropWidth.value,
      custom_crop_height: customCropHeight.value,
      margin_left: marginLeft.value,
      margin_top: marginTop.value,
      margin_right: marginRight.value,
      margin_bottom: marginBottom.value,
      anchor: anchor.value,
      custom_left_ratio: customLeftRatio.value,
      custom_top_ratio: customTopRatio.value,
      resize_after_crop: resizeAfterCrop.value,
      target_width: targetWidth.value,
      target_height: targetHeight.value,
      output_format: outputFormat.value,
      quality: quality.value,
      background_color: backgroundColor.value,
      keep_metadata: keepMetadata.value,
      output_name_template: nameTemplate.value,
      create_subfolder: createSubfolder.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '图片裁剪完成')
    } else {
      ElMessage.error(response.message || '图片裁剪失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
