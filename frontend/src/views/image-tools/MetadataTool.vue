<template>
  <div class="tool-section">
    <el-alert title="支持 EXIF 元数据查看、清理副本和元数据报告导出，适合客户交付前做隐私与规范化处理。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectFiles">选择图片</el-button>
      <el-button :disabled="files.length === 0" @click="inspectFiles" :loading="isInspecting">读取元数据</el-button>
      <span class="file-info" v-if="files.length > 0">已选择 {{ files.length }} 张图片</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">元数据概览</el-divider>
      <div class="summary-row">
        <div class="summary-item">文件总数：{{ inspection.summary.total_files }}</div>
        <div class="summary-item">可用文件：{{ inspection.summary.valid_files }}</div>
        <div class="summary-item">含 EXIF：{{ inspection.summary.files_with_exif }}</div>
      </div>

      <el-table :data="inspection.items" style="width: 100%; margin-top: 12px" max-height="280">
        <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
        <el-table-column prop="format" label="格式" width="100" />
        <el-table-column label="尺寸" width="140">
          <template #default="scope">
            {{ scope.row.width || '-' }} x {{ scope.row.height || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="metadata_count" label="元数据数量" width="120" />
        <el-table-column label="状态" width="120">
          <template #default="scope">
            <el-tag :type="scope.row.valid ? 'success' : 'danger'">
              {{ scope.row.valid ? '可用' : '异常' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="settings" v-if="files.length > 0">
      <el-divider content-position="left">处理设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="处理动作">
          <el-radio-group v-model="action">
            <el-radio value="strip">清理元数据</el-radio>
            <el-radio value="copy">复制并保留元数据</el-radio>
            <el-radio value="export_report">导出元数据报告</el-radio>
          </el-radio-group>
        </el-form-item>
        <template v-if="action !== 'export_report'">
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
          <el-form-item label="命名模板">
            <el-input v-model="nameTemplate" placeholder="{image_name}_metadata" />
          </el-form-item>
          <el-form-item label="同名文件策略">
            <el-select v-model="existStrategy" style="width: 220px;">
              <el-option label="自动重命名" value="rename" />
              <el-option label="覆盖现有文件" value="overwrite" />
              <el-option label="跳过已存在文件" value="skip" />
            </el-select>
          </el-form-item>
        </template>
        <el-form-item label="创建子文件夹">
          <el-switch v-model="createSubfolder" active-text="是" inactive-text="否" />
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startProcess" :loading="isRunning">开始处理并选择输出目录</el-button>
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
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  inspectMetadataList,
  openPath,
  selectMultipleImages,
  selectOutputDirectory,
  ensureDesktopEnv
} from './useImageToolCommon'

const files = ref([])
const inspection = ref(null)
const result = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const action = ref('strip')
const outputFormat = ref('same')
const quality = ref(92)
const backgroundColor = ref('#FFFFFF')
const nameTemplate = ref('{image_name}_metadata')
const createSubfolder = ref(true)
const existStrategy = ref('rename')

const selectFiles = async () => {
  const selected = await selectMultipleImages()
  if (selected.length > 0) {
    files.value = selected
    inspection.value = null
    result.value = null
  }
}

const inspectFiles = async () => {
  await inspectMetadataList(files.value, isInspecting, inspection)
}

const startProcess = async () => {
  if (files.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const outputDir = await selectOutputDirectory()
    if (!outputDir) return
    const response = await window.pywebview.api.image.process_metadata(files.value, outputDir, {
      action: action.value,
      output_format: outputFormat.value,
      quality: quality.value,
      background_color: backgroundColor.value,
      output_name_template: nameTemplate.value,
      create_subfolder: createSubfolder.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '元数据处理完成')
    } else {
      ElMessage.error(response.message || '元数据处理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
