<template>
  <div class="tool-section">
    <el-alert title="支持一寸、二寸等常见模板，支持底色替换、简易去背景与排版打印，适合证件照快速交付。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectFiles">选择人像图片</el-button>
      <el-button :disabled="files.length === 0" @click="inspectFiles" :loading="isInspecting">检查源图片</el-button>
      <span class="file-info" v-if="files.length > 0">已选择 {{ files.length }} 张图片，预览基于第 1 张实时生成</span>
    </div>

    <div class="image-preview-grid columns-2" v-if="preview">
      <div class="image-preview-card">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">证件照预览</div>
            <div class="image-preview-tip">背景色、去底和证件照比例实时可见，减少客户反复试色。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ presetLabel }}</span>
          <span class="image-preview-badge">{{ backgroundColor }}</span>
          <span class="image-preview-badge">{{ removeBackground ? '已去底' : '保留原底' }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface">
            <canvas ref="photoCanvasRef" class="image-preview-canvas" />
          </div>
        </div>
      </div>

      <div class="image-preview-card" v-if="generateLayout">
        <div class="image-preview-header">
          <div>
            <div class="image-preview-title">排版预览</div>
            <div class="image-preview-tip">展示打印排版数量和留白布局，方便现场确认。</div>
          </div>
        </div>
        <div class="image-preview-badges">
          <span class="image-preview-badge">{{ copiesPerSheet }} 张/版</span>
          <span class="image-preview-badge">底色 {{ sheetBackgroundColor }}</span>
        </div>
        <div class="image-preview-stage">
          <div class="image-preview-surface">
            <canvas ref="layoutCanvasRef" class="image-preview-canvas" />
          </div>
        </div>
      </div>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">证件照设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="模板规格">
          <el-select v-model="presetKey" style="width: 220px;">
            <el-option label="一寸" value="one_inch" />
            <el-option label="小一寸" value="small_one_inch" />
            <el-option label="二寸" value="two_inch" />
            <el-option label="社保照" value="social" />
            <el-option label="考试报名照" value="exam" />
          </el-select>
        </el-form-item>
        <el-form-item label="背景颜色">
          <el-input v-model="backgroundColor" placeholder="#1E90FF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="排版底色">
          <el-input v-model="sheetBackgroundColor" placeholder="#FFFFFF" style="width: 220px" />
        </el-form-item>
        <el-form-item label="简易去背景">
          <el-switch v-model="removeBackground" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="识别容差" v-if="removeBackground">
          <el-input-number v-model="tolerance" :min="1" :max="150" />
        </el-form-item>
        <el-form-item label="边缘羽化" v-if="removeBackground">
          <el-input-number v-model="feather" :min="0" :max="150" />
        </el-form-item>
        <el-form-item label="输出排版">
          <el-switch v-model="generateLayout" active-text="生成" inactive-text="不生成" />
        </el-form-item>
        <el-form-item label="排版数量" v-if="generateLayout">
          <el-input-number v-model="copiesPerSheet" :min="2" :max="20" />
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
        <el-button type="success" size="large" @click="startIdPhoto" :loading="isRunning">开始生成证件照并选择输出目录</el-button>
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
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './imageToolPreview.css'
import { renderIdPhotoPreview } from './imagePreviewUtils'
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
const photoCanvasRef = ref(null)
const layoutCanvasRef = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const presetKey = ref('one_inch')
const backgroundColor = ref('#1E90FF')
const sheetBackgroundColor = ref('#FFFFFF')
const removeBackground = ref(true)
const tolerance = ref(36)
const feather = ref(20)
const generateLayout = ref(true)
const copiesPerSheet = ref(8)
const outputFormat = ref('jpg')
const quality = ref(95)
const createSubfolder = ref(true)
const existStrategy = ref('rename')

const presetMap = {
  one_inch: { label: '一寸', width: 295, height: 413 },
  small_one_inch: { label: '小一寸', width: 260, height: 378 },
  two_inch: { label: '二寸', width: 413, height: 579 },
  social: { label: '社保照', width: 358, height: 441 },
  exam: { label: '考试报名照', width: 413, height: 531 }
}

const currentPreset = computed(() => presetMap[presetKey.value] || presetMap.one_inch)
const presetLabel = computed(() => `${currentPreset.value.label} ${currentPreset.value.width} x ${currentPreset.value.height}`)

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
  if (!preview.value?.image || !photoCanvasRef.value || !layoutCanvasRef.value) return
  renderIdPhotoPreview(photoCanvasRef.value, layoutCanvasRef.value, preview.value.image, {
    targetWidth: currentPreset.value.width,
    targetHeight: currentPreset.value.height,
    backgroundColor: backgroundColor.value,
    sheetBackgroundColor: sheetBackgroundColor.value,
    removeBackground: removeBackground.value,
    tolerance: tolerance.value,
    feather: feather.value,
    copiesPerSheet: copiesPerSheet.value
  })
}

watch(files, refreshPreview)
watch([preview, presetKey, backgroundColor, sheetBackgroundColor, removeBackground, tolerance, feather, copiesPerSheet, generateLayout], () => nextTick(renderPreview))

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

const startIdPhoto = async () => {
  if (files.value.length === 0) {
    ElMessage.warning('请先选择人像图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.create_id_photos(files.value, outputDir, {
      preset_key: presetKey.value,
      background_color: backgroundColor.value,
      sheet_background_color: sheetBackgroundColor.value,
      remove_background: removeBackground.value,
      tolerance: tolerance.value,
      feather: feather.value,
      generate_layout: generateLayout.value,
      copies_per_sheet: copiesPerSheet.value,
      output_format: outputFormat.value,
      quality: quality.value,
      create_subfolder: createSubfolder.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '证件照处理完成')
    } else {
      ElMessage.error(response.message || '证件照处理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
