<template>
  <div class="tool-section">
    <el-alert title="适合批量搭建客户目录、项目归档结构、活动素材目录，可按名单创建或按序号批量生成。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectBaseDir">选择目标目录</el-button>
      <el-button :disabled="!baseDir" @click="scanDirectory" :loading="isInspecting">扫描当前目录</el-button>
      <span class="file-info" v-if="baseDir">目标目录：{{ baseDir }}</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">目录概览</el-divider>
      <div class="summary-row">
        <div class="summary-item">总项目：{{ inspection.summary.total_items }}</div>
        <div class="summary-item">文件夹：{{ inspection.summary.directories }}</div>
        <div class="summary-item">文件：{{ inspection.summary.files }}</div>
      </div>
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
        <el-form-item label="文件夹名称" v-if="mode === 'manual'">
          <el-input v-model="namesText" type="textarea" :rows="8" placeholder="每行一个文件夹名称，例如：&#10;客户A&#10;客户B&#10;客户C" />
        </el-form-item>
        <template v-else>
          <el-form-item label="前缀">
            <el-input v-model="prefix" placeholder="folder_" style="width: 220px" />
          </el-form-item>
          <el-form-item label="后缀">
            <el-input v-model="suffix" placeholder="_素材" style="width: 220px" />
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
        <el-form-item label="附加子目录">
          <el-input v-model="childNamesText" type="textarea" :rows="5" placeholder="可选，每行一个子目录，例如：&#10;原图&#10;精修图&#10;交付包" />
        </el-form-item>
        <el-form-item label="同名目录策略">
          <el-select v-model="existStrategy" style="width: 220px;">
            <el-option label="自动重命名" value="rename" />
            <el-option label="跳过已存在目录" value="skip" />
            <el-option label="复用已存在目录" value="use_existing" />
          </el-select>
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startCreate" :loading="isRunning">开始创建文件夹</el-button>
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
const namesText = ref('客户A\n客户B\n客户C')
const prefix = ref('folder_')
const suffix = ref('')
const startIndex = ref(1)
const count = ref(10)
const padding = ref(3)
const childNamesText = ref('原图\n精修图\n交付包')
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
    ElMessage.warning('请填写文件夹名称列表')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.create_folders(baseDir.value, {
      mode: mode.value,
      names_text: namesText.value,
      prefix: prefix.value,
      suffix: suffix.value,
      start_index: startIndex.value,
      count: count.value,
      padding: padding.value,
      child_names_text: childNamesText.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '批量创建文件夹完成')
    } else {
      ElMessage.error(response.message || '批量创建文件夹失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
