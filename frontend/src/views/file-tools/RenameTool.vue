<template>
  <div class="tool-section">
    <el-alert title="支持查找替换、批量加前后缀、顺序编号，适合交付文件统一命名、活动素材标准化和批量归档。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="selectDir">选择源目录</el-button>
      <el-button :disabled="!directory" @click="scanDirectory" :loading="isInspecting">扫描目录</el-button>
      <span class="file-info" v-if="directory">源目录：{{ directory }}</span>
    </div>

    <div class="inspection-panel" v-if="inspection">
      <el-divider content-position="left">扫描结果</el-divider>
      <div class="summary-row">
        <div class="summary-item">总项目：{{ inspection.summary.total_items }}</div>
        <div class="summary-item">文件：{{ inspection.summary.files }}</div>
        <div class="summary-item">文件夹：{{ inspection.summary.directories }}</div>
      </div>
      <el-table :data="inspection.items" style="width: 100%; margin-top: 12px" max-height="280">
        <el-table-column prop="name" label="名称" min-width="220" show-overflow-tooltip />
        <el-table-column prop="type" label="类型" width="100" />
        <el-table-column prop="relative_path" label="相对路径" min-width="220" show-overflow-tooltip />
      </el-table>
    </div>

    <div class="settings" v-if="directory">
      <el-divider content-position="left">重命名设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="处理对象">
          <el-select v-model="targetType" style="width: 220px;">
            <el-option label="仅文件" value="files" />
            <el-option label="仅文件夹" value="folders" />
            <el-option label="文件和文件夹" value="all" />
          </el-select>
        </el-form-item>
        <el-form-item label="递归处理">
          <el-switch v-model="recursive" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="扩展名筛选">
          <el-input v-model="extensionsText" type="textarea" :rows="3" placeholder="可选，每行一个扩展名，例如：&#10;jpg&#10;png&#10;txt" />
        </el-form-item>
        <el-form-item label="重命名模式">
          <el-radio-group v-model="renameMode">
            <el-radio value="replace">查找替换</el-radio>
            <el-radio value="prefix_suffix">前后缀</el-radio>
            <el-radio value="sequence">顺序编号</el-radio>
          </el-radio-group>
        </el-form-item>
        <template v-if="renameMode === 'replace'">
          <el-form-item label="查找文本">
            <el-input v-model="findText" placeholder="请输入需要替换的文本" />
          </el-form-item>
          <el-form-item label="替换文本">
            <el-input v-model="replaceText" placeholder="请输入替换后的文本" />
          </el-form-item>
          <el-form-item label="区分大小写">
            <el-switch v-model="caseSensitive" active-text="是" inactive-text="否" />
          </el-form-item>
        </template>
        <template v-if="renameMode === 'prefix_suffix'">
          <el-form-item label="前缀">
            <el-input v-model="prefix" placeholder="例如：已交付_" />
          </el-form-item>
          <el-form-item label="后缀">
            <el-input v-model="suffix" placeholder="例如：_归档" />
          </el-form-item>
        </template>
        <template v-if="renameMode === 'sequence'">
          <el-form-item label="基础名称">
            <el-input v-model="baseName" placeholder="例如：素材包" />
          </el-form-item>
          <el-form-item label="起始序号">
            <el-input-number v-model="startIndex" :min="1" :max="999999" />
          </el-form-item>
          <el-form-item label="补零位数">
            <el-input-number v-model="padding" :min="1" :max="8" />
          </el-form-item>
        </template>
        <el-form-item label="同名冲突策略">
          <el-select v-model="existStrategy" style="width: 220px;">
            <el-option label="自动重命名" value="rename" />
            <el-option label="跳过已存在项目" value="skip" />
          </el-select>
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" @click="startRename" :loading="isRunning">开始批量重命名</el-button>
      </div>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '重命名完成' : '重命名失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">处理数量：{{ result.renamed_count || 0 }}</div>
            <div class="summary-item">跳过数量：{{ result.skipped_count || 0 }}</div>
          </div>
          <div class="result-actions">
            <el-button plain @click="openPath(directory)">打开源目录</el-button>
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

const directory = ref('')
const inspection = ref(null)
const result = ref(null)
const isInspecting = ref(false)
const isRunning = ref(false)
const targetType = ref('files')
const recursive = ref(false)
const extensionsText = ref('')
const renameMode = ref('replace')
const findText = ref('')
const replaceText = ref('')
const caseSensitive = ref(false)
const prefix = ref('')
const suffix = ref('')
const baseName = ref('item')
const startIndex = ref(1)
const padding = ref(3)
const existStrategy = ref('rename')

const selectDir = async () => {
  const dir = await selectDirectory()
  if (dir) {
    directory.value = dir
    inspection.value = null
    result.value = null
  }
}

const scanDirectory = async () => {
  await inspectDirectory(directory.value, {
    recursive: recursive.value,
    include_files: targetType.value !== 'folders',
    include_dirs: targetType.value !== 'files',
    extensions_text: extensionsText.value
  }, isInspecting, inspection)
}

const startRename = async () => {
  if (!directory.value) {
    ElMessage.warning('请先选择源目录')
    return
  }
  if (renameMode.value === 'replace' && !findText.value) {
    ElMessage.warning('查找文本不能为空')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.rename_entries(directory.value, {
      recursive: recursive.value,
      target_type: targetType.value,
      rename_mode: renameMode.value,
      extensions_text: extensionsText.value,
      find_text: findText.value,
      replace_text: replaceText.value,
      case_sensitive: caseSensitive.value,
      prefix: prefix.value,
      suffix: suffix.value,
      base_name: baseName.value,
      start_index: startIndex.value,
      padding: padding.value,
      exist_strategy: existStrategy.value
    })
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '批量重命名完成')
    } else {
      ElMessage.error(response.message || '批量重命名失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}
</script>
