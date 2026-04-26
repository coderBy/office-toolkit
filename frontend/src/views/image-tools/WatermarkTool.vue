<template>
  <div class="tool-section">
    <el-alert title="支持文字水印与 Logo 水印，可设置透明度、旋转角度、九宫格定位或平铺，适合素材交付与品牌保护。" type="success" :closable="false" />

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
      </div>
    </div>

    <div class="image-preview-workspace" v-if="sourcePreview">
      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">原图预览</div>
            <div class="image-preview-tip">用于确认水印内容、留白和遮挡位置，避免批量生成后再返工。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ sourcePreview.name }}</span>
          <span class="image-preview-badge">{{ sourcePreview.width }} x {{ sourcePreview.height }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface is-checkerboard">
            <img :src="sourcePreview.preview_url" :alt="sourcePreview.name" class="image-preview-image" />
          </div>
        </div>
      </div>

      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">水印效果预览</div>
            <div class="image-preview-tip">文字和 Logo 参数调整后即时更新，所见即所得。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ watermarkMode === 'text' ? '文字水印' : 'Logo 水印' }}</span>
          <span class="image-preview-badge">透明度 {{ opacity }}%</span>
          <span class="image-preview-badge">{{ repeat ? '平铺' : '单点定位' }}</span>
          <span class="image-preview-badge" v-if="canDragWatermark">可拖动 Logo</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface is-checkerboard">
            <canvas
              ref="watermarkCanvasRef"
              class="image-preview-canvas"
              :class="{ 'is-draggable-canvas': canDragWatermark }"
              @mousedown="startWatermarkDrag"
            />
          </div>
        </div>
        <div class="image-preview-meta">
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">定位方式</span>
            <span class="image-preview-stat-value">{{ positionLabel }}</span>
          </div>
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">旋转角度</span>
            <span class="image-preview-stat-value">{{ rotation }}°</span>
          </div>
          <div class="image-preview-stat">
            <span class="image-preview-stat-label">当前内容</span>
            <span class="image-preview-stat-value">{{ watermarkContentText }}</span>
          </div>
        </div>
        <div class="image-preview-thumbs" v-if="watermarkMode === 'image' && watermarkPreview">
          <div class="image-preview-thumb">
            <img :src="watermarkPreview.preview_url" :alt="watermarkPreview.name" />
          </div>
          <span class="file-info">{{ watermarkPreview.name }}</span>
        </div>
        <div class="image-preview-empty" v-if="watermarkMode === 'image' && !repeat && !watermarkPreview">选择 Logo 图片后，可直接在预览图中拖动水印位置。</div>
      </div>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">水印设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="水印模式">
          <el-radio-group v-model="watermarkMode">
            <el-radio value="text">文字水印</el-radio>
            <el-radio value="image">Logo 水印</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="文字内容" v-if="watermarkMode === 'text'">
          <el-input v-model="watermarkText" placeholder="请输入水印文案" />
        </el-form-item>
        <el-form-item label="Logo 图片" v-else>
          <el-button @click="selectWatermarkImage">选择水印图</el-button>
          <span class="file-info" v-if="watermarkImagePath">{{ watermarkImageName }}</span>
        </el-form-item>
        <el-form-item label="定位方式">
          <el-select v-model="position" style="width: 220px;">
            <el-option label="左上" value="top_left" />
            <el-option label="上中" value="top_center" />
            <el-option label="右上" value="top_right" />
            <el-option label="正中" value="center" />
            <el-option label="左下" value="bottom_left" />
            <el-option label="下中" value="bottom_center" />
            <el-option label="右下" value="bottom_right" />
            <el-option label="拖拽定位" value="custom" />
          </el-select>
        </el-form-item>
        <el-form-item label="平铺模式">
          <el-switch v-model="repeat" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="透明度">
          <el-slider v-model="opacity" :min="5" :max="100" show-input />
        </el-form-item>
        <el-form-item label="字号" v-if="watermarkMode === 'text'">
          <el-input-number v-model="fontSize" :min="12" :max="300" />
        </el-form-item>
        <el-form-item label="文字颜色" v-if="watermarkMode === 'text'">
          <el-input v-model="color" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="缩放比例" v-if="watermarkMode === 'image'">
          <el-input-number v-model="scalePercent" :min="5" :max="80" />
          <div class="tip">按原图短边的百分比计算水印宽度。</div>
        </el-form-item>
        <el-form-item label="旋转角度">
          <el-input-number v-model="rotation" :min="-180" :max="180" />
        </el-form-item>
        <el-form-item label="边距">
          <el-input-number v-model="margin" :min="0" :max="500" />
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
        <el-form-item label="透明底填充">
          <el-input v-model="backgroundColor" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="保留元数据">
          <el-switch v-model="keepMetadata" active-text="保留" inactive-text="移除" />
        </el-form-item>
        <el-form-item label="命名模板">
          <el-input v-model="nameTemplate" placeholder="{image_name}_watermark" />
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
        <el-button type="success" size="large" @click="startWatermark" :loading="isRunning">开始加水印并选择输出目录</el-button>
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
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './imageToolPreview.css'
import { renderWatermarkPreview } from './imagePreviewUtils'
import {
  ensureDesktopEnv,
  getFileName,
  inspectImageList,
  loadPreviewImage,
  openPath,
  selectMultipleImages,
  selectOutputDirectory,
  selectSingleImage
} from './useImageToolCommon'

const files = ref([])
const inspection = ref(null)
const result = ref(null)
const sourcePreview = ref(null)
const watermarkPreview = ref(null)
const watermarkCanvasRef = ref(null)
const watermarkLayout = ref(null)
const customXRatio = ref(null)
const customYRatio = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const isDraggingWatermark = ref(false)
let watermarkDragState = null
const watermarkMode = ref('text')
const watermarkText = ref('仅供演示')
const watermarkImagePath = ref('')
const watermarkImageName = ref('')
const position = ref('bottom_right')
const repeat = ref(false)
const opacity = ref(35)
const fontSize = ref(36)
const scalePercent = ref(20)
const rotation = ref(-25)
const margin = ref(24)
const color = ref('#FFFFFF')
const outputFormat = ref('same')
const quality = ref(90)
const backgroundColor = ref('#FFFFFF')
const keepMetadata = ref(true)
const nameTemplate = ref('{image_name}_watermark')
const createSubfolder = ref(true)
const existStrategy = ref('rename')

const positionLabelMap = {
  top_left: '左上',
  top_center: '上中',
  top_right: '右上',
  center: '正中',
  bottom_left: '左下',
  bottom_center: '下中',
  bottom_right: '右下'
}

const positionLabel = computed(() => {
  if (position.value === 'custom') {
    return '拖拽定位'
  }
  return positionLabelMap[position.value] || position.value
})
const canDragWatermark = computed(() => watermarkMode.value === 'image' && !repeat.value && Boolean(watermarkPreview.value))
const watermarkContentText = computed(() => {
  if (watermarkMode.value === 'image') {
    return watermarkPreview.value?.name || '未选择 Logo 图片'
  }
  return watermarkText.value || '仅供演示'
})

const refreshSourcePreview = async () => {
  if (files.value.length === 0) {
    sourcePreview.value = null
    return
  }
  sourcePreview.value = await loadPreviewImage(files.value[0], 1600)
  await nextTick()
  renderPreview()
}

const refreshWatermarkPreview = async () => {
  if (!watermarkImagePath.value) {
    watermarkPreview.value = null
    return
  }
  watermarkPreview.value = await loadPreviewImage(watermarkImagePath.value, 800)
  await nextTick()
  renderPreview()
}

const renderPreview = () => {
  const canvas = watermarkCanvasRef.value
  if (!canvas || !sourcePreview.value?.image) return
  watermarkLayout.value = renderWatermarkPreview(
    canvas,
    sourcePreview.value.image,
    {
      watermarkMode: watermarkMode.value,
      watermarkText: watermarkText.value,
      opacity: opacity.value,
      fontSize: fontSize.value,
      color: color.value,
      margin: margin.value,
      position: position.value,
      customXRatio: customXRatio.value,
      customYRatio: customYRatio.value,
      repeat: repeat.value,
      rotation: rotation.value,
      scalePercent: scalePercent.value
    },
    watermarkPreview.value?.image || null
  )
}

const resetCustomWatermarkPosition = () => {
  if (position.value !== 'custom') {
    customXRatio.value = null
    customYRatio.value = null
  }
}

const getCanvasPoint = (event) => {
  const canvas = watermarkCanvasRef.value
  if (!canvas) return null
  const rect = canvas.getBoundingClientRect()
  return {
    x: ((event.clientX - rect.left) / rect.width) * canvas.width,
    y: ((event.clientY - rect.top) / rect.height) * canvas.height
  }
}

const stopWatermarkDrag = () => {
  isDraggingWatermark.value = false
  watermarkDragState = null
  window.removeEventListener('mousemove', handleWatermarkDrag)
  window.removeEventListener('mouseup', stopWatermarkDrag)
}

const handleWatermarkDrag = (event) => {
  if (!watermarkDragState || !watermarkLayout.value?.watermarkBounds) return
  const point = getCanvasPoint(event)
  if (!point) return
  const bounds = watermarkLayout.value.watermarkBounds
  const maxX = Math.max(watermarkLayout.value.canvasWidth - bounds.width, 0)
  const maxY = Math.max(watermarkLayout.value.canvasHeight - bounds.height, 0)
  const nextX = Math.min(Math.max(point.x - watermarkDragState.pointerOffsetX, 0), maxX)
  const nextY = Math.min(Math.max(point.y - watermarkDragState.pointerOffsetY, 0), maxY)

  position.value = 'custom'
  customXRatio.value = maxX > 0 ? nextX / maxX : 0
  customYRatio.value = maxY > 0 ? nextY / maxY : 0
}

const startWatermarkDrag = (event) => {
  if (!canDragWatermark.value || !watermarkLayout.value?.watermarkBounds) return
  const point = getCanvasPoint(event)
  if (!point) return
  const bounds = watermarkLayout.value.watermarkBounds
  const withinX = point.x >= bounds.x && point.x <= bounds.x + bounds.width
  const withinY = point.y >= bounds.y && point.y <= bounds.y + bounds.height
  if (!withinX || !withinY) return

  watermarkDragState = {
    pointerOffsetX: point.x - bounds.x,
    pointerOffsetY: point.y - bounds.y
  }
  isDraggingWatermark.value = true
  window.addEventListener('mousemove', handleWatermarkDrag)
  window.addEventListener('mouseup', stopWatermarkDrag)
}

watch(files, refreshSourcePreview)
watch(watermarkImagePath, refreshWatermarkPreview)
watch(
  [sourcePreview, watermarkPreview, watermarkMode, watermarkText, opacity, fontSize, color, margin, position, repeat, rotation, scalePercent],
  () => nextTick(renderPreview)
)
watch(position, resetCustomWatermarkPosition)
watch([watermarkMode, repeat], () => {
  if (position.value === 'custom' && watermarkMode.value === 'image' && !repeat.value) {
    return
  }
  customXRatio.value = null
  customYRatio.value = null
})

onBeforeUnmount(() => {
  stopWatermarkDrag()
})

const selectFiles = async () => {
  const selected = await selectMultipleImages()
  if (selected.length > 0) {
    files.value = selected
    inspection.value = null
    result.value = null
  }
}

const selectWatermarkImage = async () => {
  const file = await selectSingleImage()
  if (file) {
    watermarkImagePath.value = file
    watermarkImageName.value = getFileName(file)
  }
}

const inspectFiles = async () => {
  await inspectImageList(files.value, isInspecting, inspection)
}

const startWatermark = async () => {
  if (files.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (watermarkMode.value === 'image' && !watermarkImagePath.value) {
    ElMessage.warning('请先选择水印图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.watermark_images(files.value, outputDir, {
      watermark_mode: watermarkMode.value,
      watermark_text: watermarkText.value,
      watermark_image_path: watermarkImagePath.value,
      position: position.value,
      custom_x_ratio: customXRatio.value,
      custom_y_ratio: customYRatio.value,
      repeat: repeat.value,
      opacity: opacity.value,
      font_size: fontSize.value,
      scale_percent: scalePercent.value,
      rotation: rotation.value,
      margin: margin.value,
      color: color.value,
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
      ElMessage.success(response.message || '图片水印处理完成')
    } else {
      ElMessage.error(response.message || '图片水印处理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
