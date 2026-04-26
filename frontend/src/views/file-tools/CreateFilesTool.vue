<template>
  <div class="tool-section">
    <el-alert title="支持批量生成空文件或模板文件，可用于合同草稿、日报模板、项目占位文件和交付目录初始化。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectBaseDir">选择目标目录</el-button>
      <el-button :disabled="!baseDir" @click="scanDirectory" :loading="isInspecting">扫描当前目录</el-button>
      <span class="file-info" v-if="baseDir">目标目录：{{ baseDir }}</span>
    </div>

    <div class="settings" v-if="baseDir">
      <el-divider content-position="left">创建设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="创建模式">
          <el-radio-group v-model="mode">
            <el-radio value="manual">按名称列表</el-radio>
            <el-radio value="sequence">按序号批量</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="文件名称" v-if="mode === 'manual'">
          <el-input v-model="namesText" type="textarea" :rows="8" placeholder="每行一个文件名称，例如：&#10;报价单&#10;合同草稿&#10;交付说明" />
        </el-form-item>
        <template v-else>
          <el-form-item label="前缀">
            <el-input v-model="prefix" placeholder="file_" />
          </el-form-item>
          <el-form-item label="后缀">
            <el-input v-model="suffix" placeholder="_draft" />
          </el-form-item>
          <el-form-item label="起始序号">
            <el-input-number v-model="startIndex" :min="1" :max="999999" />
          </el-form-item>
          <el-form-item label="创建数量">
            <el-input-number v-model="count" :min="1" :max="5000" />
          </el-form-item>
          <el-form-item label="补零位数">
            <el-input-number v-model="padding" :min="1" :max="8" />
          </el-form-item>
        </template>
        <el-form-item label="文件扩展名">
          <el-input v-model="extension" placeholder=".txt / .md / .json" style="width: 220px" />
        </el-form-item>
        <el-form-item label="初始内容模板">
          <el-input v-model="contentTemplate" type="textarea" :rows="6" placeholder="可选，支持变量：{name}、{index}、{date}" />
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
        <el-button type="success" size="large" @click="startCreate" :loading="isRunning">开始批量创建文件</el-button>
      </div>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">目录概览</el-divider>
      <div class="summary-row">
        <div class="summary-item">总项目：{{ inspection.summary.total_items }}</div>
        <div class="summary-item">文件：{{ inspection.summary.files }}</div>
        <div class="summary-item">文件夹：{{ inspection.summary.directories }}</div>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '创建完成' : '创建失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">创建数量：{{ result.created_count || 0 }}</div>
            <div class="summary-item">跳过数量：{{ result.skipped_count || 0 }}</div>
          </div>
          <div class="result-actions">
            <el-button plain @click="openPath(baseDir)">打开目标目录</el-button>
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
import { ensureDesktopEnv, inspectDirectory, openPath, selectDirectory } from './useFileToolCommon'

const baseDir = ref('')
const inspection = ref(null)
const result = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const mode = ref('manual')
const namesText = ref('报价单\n合同草稿\n交付说明')
const prefix = ref('file_')
const suffix = ref('')
const startIndex = ref(1)
const count = ref(10)
const padding = ref(3)
const extension = ref('.txt')
const contentTemplate = ref('文件名称：{name}\n序号：{index}\n创建日期：{date}\n')
const existStrategy = ref('rename')

const selectBaseDir = async () => {
  const dir = await selectDirectory()
  if (dir) {
    baseDir.value = dir
    inspection.value = null
    result.value = null
  }
}

const scanDirectory = async () => {
  await inspectDirectory(baseDir.value, { recursive: false, include_files: true, include_dirs: true }, isInspecting, inspection)
}

const startCreate = async () => {
  if (!baseDir.value) {
    ElMessage.warning('请先选择目标目录')
    return
  }
  if (mode.value === 'manual' && !namesText.value.trim()) {
    ElMessage.warning('请填写文件名称列表')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.create_files(baseDir.value, {
      mode: mode.value,
      names_text: namesText.value,
      prefix: prefix.value,
      suffix: suffix.value,
      start_index: startIndex.value,
      count: count.value,
      padding: padding.value,
      extension: extension.value,
      content_template: contentTemplate.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '批量创建文件完成')
    } else {
      ElMessage.error(response.message || '批量创建文件失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
