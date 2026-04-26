<template>
  <div class="tool-section">
    <el-alert title="支持从一个或多个目录中，按文件名批量提取文件到单一结果目录。带后缀按完整文件名匹配，不带后缀按主文件名匹配。" type="success" :closable="false" />

    <div class="action-bar">
      <el-button type="primary" @click="addSourceDir">添加源目录</el-button>
      <el-button @click="selectTargetDir">选择输出位置</el-button>
      <el-button :disabled="!canPreview" @click="previewMatches" :loading="isPreviewing">预览匹配结果</el-button>
      <span class="file-info" v-if="outputDir">输出位置：{{ outputDir }}</span>
    </div>

    <div class="settings">
      <el-divider content-position="left">源目录</el-divider>
      <div v-if="sourceDirs.length" class="dir-list">
        <div v-for="(dir, index) in sourceDirs" :key="dir" class="dir-item">
          <span class="dir-index">目录 {{ index + 1 }}</span>
          <span class="dir-path">{{ dir }}</span>
          <el-button link type="danger" @click="removeSourceDir(index)">移除</el-button>
        </div>
      </div>
      <el-empty v-else description="请至少添加一个源目录" :image-size="80" />

      <el-divider content-position="left">提取设置</el-divider>
      <el-form label-width="150px">
        <el-form-item label="文件名称列表">
          <el-input
            v-model="namesText"
            type="textarea"
            :rows="8"
            placeholder="每行一个名称，也支持逗号或分号分隔，例如：&#10;合同.pdf&#10;报价单&#10;封面.jpg"
          />
        </el-form-item>
        <el-form-item label="结果目录名称">
          <el-input v-model="resultFolderName" placeholder="例如：客户资料提取结果" />
        </el-form-item>
        <el-form-item label="匹配方式">
          <el-radio-group v-model="matchMode">
            <el-radio value="exact">精确匹配</el-radio>
            <el-radio value="contains">包含匹配</el-radio>
          </el-radio-group>
          <span class="tip">精确匹配更安全，适合已知完整名称；包含匹配适合只记得部分名称。</span>
        </el-form-item>
        <el-form-item label="匹配规则说明">
          <div class="rule-panel">
            <div>输入 `合同.pdf`：按完整文件名匹配，仅命中 `合同.pdf`。</div>
            <div>输入 `合同`：按主文件名匹配，可命中 `合同.pdf`、`合同.docx`。</div>
          </div>
        </el-form-item>
        <el-form-item label="扩展名限制">
          <el-input
            v-model="extensionsText"
            type="textarea"
            :rows="3"
            placeholder="可选，每行一个扩展名，例如：&#10;pdf&#10;docx&#10;jpg"
          />
          <div class="extension-quick-panel">
            <div class="extension-quick-actions">
              <el-button
                v-for="group in presetExtensionGroups"
                :key="group.label"
                link
                type="primary"
                @click="applyExtensionGroup(group.values)"
              >
                {{ group.label }}
              </el-button>
              <el-button link type="danger" @click="clearExtensionFilters">清空全部</el-button>
            </div>
            <el-checkbox-group
              :model-value="selectedPresetExtensions"
              class="extension-checkbox-group"
              @change="updateExtensionsFromPreset"
            >
              <el-checkbox
                v-for="item in presetExtensionOptions"
                :key="item.value"
                :label="item.value"
              >
                {{ item.label }}
              </el-checkbox>
            </el-checkbox-group>
          </div>
          <span class="tip">不填写时匹配全部文件类型；填写后仅在这些扩展名中搜索，支持 `pdf` 或 `.pdf`。</span>
        </el-form-item>
        <el-form-item label="递归搜索">
          <el-switch v-model="recursive" active-text="开启" inactive-text="关闭" />
        </el-form-item>
        <el-form-item label="区分大小写">
          <el-switch v-model="caseSensitive" active-text="是" inactive-text="否" />
        </el-form-item>
        <el-form-item label="提取方式">
          <el-radio-group v-model="action">
            <el-radio value="copy">复制到结果目录</el-radio>
            <el-radio value="move">移动到结果目录</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="目录结构">
          <el-radio-group v-model="preserveStructure">
            <el-radio :value="false">汇总到单层目录</el-radio>
            <el-radio :value="true">保持原目录结构</el-radio>
          </el-radio-group>
          <span class="tip">开启后会按“源目录名/原相对路径”保存，多个源目录会自动区分根目录。</span>
        </el-form-item>
        <el-form-item label="同名文件策略">
          <el-select v-model="existStrategy" style="width: 240px;">
            <el-option label="自动重命名" value="rename" />
            <el-option label="覆盖现有文件" value="overwrite" />
            <el-option label="跳过已存在文件" value="skip" />
          </el-select>
        </el-form-item>
        <el-form-item label="清单导出格式">
          <el-select v-model="exportFormat" style="width: 240px;">
            <el-option label="CSV" value="csv" />
            <el-option label="JSON" value="json" />
          </el-select>
        </el-form-item>
      </el-form>

      <div class="submit-bar">
        <el-button type="success" size="large" :disabled="!canRun" @click="startCollect" :loading="isRunning">开始提取文件</el-button>
      </div>
    </div>

    <div class="inspection-panel" v-if="previewResult">
      <el-divider content-position="left">匹配预览</el-divider>
      <div class="summary-row">
        <div class="summary-item">源目录数：{{ previewResult.summary.source_dir_count }}</div>
        <div class="summary-item">输入名称数：{{ previewResult.summary.requested_count }}</div>
        <div class="summary-item">匹配文件数：{{ previewResult.summary.matched_file_count }}</div>
        <div class="summary-item">匹配成功名称：{{ previewResult.summary.matched_keyword_count }}</div>
        <div class="summary-item">未命中名称：{{ previewResult.summary.unmatched_keyword_count }}</div>
        <div class="summary-item">文件体积：{{ formatFileSize(previewResult.summary.total_size) }}</div>
        <div class="summary-item">扩展名限制：{{ previewResult.summary.extension_filter_count || 0 }}</div>
      </div>
      <div class="result-actions" style="margin-top: 12px">
        <el-button plain :disabled="!canExport" @click="exportReport('matched')" :loading="exportingType === 'matched'">
          导出匹配结果清单
        </el-button>
        <el-button plain :disabled="!canExport" @click="exportReport('unmatched')" :loading="exportingType === 'unmatched'">
          导出未命中名称清单
        </el-button>
      </div>
      <div class="keyword-panel" v-if="previewResult.unmatched_keywords?.length">
        <span class="keyword-title">未命中的名称：</span>
        <el-tag v-for="item in previewResult.unmatched_keywords" :key="item" type="warning" effect="plain" class="keyword-tag">
          {{ item }}
        </el-tag>
      </div>
      <el-table :data="previewResult.items" style="width: 100%; margin-top: 12px" max-height="320">
        <el-table-column prop="name" label="文件名" min-width="220" show-overflow-tooltip />
        <el-table-column prop="matched_keyword" label="命中名称" min-width="150" show-overflow-tooltip />
        <el-table-column prop="source_dir_label" label="来源根目录" min-width="140" show-overflow-tooltip />
        <el-table-column prop="source_dir" label="源目录" min-width="220" show-overflow-tooltip />
        <el-table-column prop="relative_path" label="相对路径" min-width="240" show-overflow-tooltip />
        <el-table-column v-if="preserveStructure" label="提取后路径" min-width="260" show-overflow-tooltip>
          <template #default="{ row }">
            {{ buildPreservedPath(row) }}
          </template>
        </el-table-column>
        <el-table-column prop="size" label="大小" width="120">
          <template #default="{ row }">
            {{ formatFileSize(row.size) }}
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="result-panel" v-if="result">
      <el-divider content-position="left">执行结果</el-divider>
      <el-alert :title="result.success ? '提取完成' : '提取失败'" :type="result.success ? 'success' : 'error'" :closable="false">
        <template #default>
          <div class="result-message">{{ result.message }}</div>
          <div class="summary-row" v-if="result.success">
            <div class="summary-item">处理数量：{{ result.processed_count || 0 }}</div>
            <div class="summary-item">跳过数量：{{ result.skipped_count || 0 }}</div>
            <div class="summary-item">未命中名称：{{ result.unmatched_keywords?.length || 0 }}</div>
          </div>
          <div class="result-actions">
            <el-button plain v-if="result.target_dir" @click="openPath(result.target_dir)">打开结果目录</el-button>
            <el-button plain v-if="outputDir" @click="openPath(outputDir)">打开输出位置</el-button>
          </div>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import './fileToolShared.css'
import { ensureDesktopEnv, formatFileSize, openPath, selectDirectory } from './useFileToolCommon'

const sourceDirs = ref([])
const outputDir = ref('')
const namesText = ref('合同.pdf\n报价单\n封面.jpg')
const resultFolderName = ref('按文件名提取结果')
const matchMode = ref('exact')
const extensionsText = ref('')
const recursive = ref(true)
const caseSensitive = ref(false)
const action = ref('copy')
const preserveStructure = ref(false)
const existStrategy = ref('rename')
const exportFormat = ref('csv')
const previewResult = ref(null)
const result = ref(null)
const isPreviewing = ref(false)
const isRunning = ref(false)
const exportingType = ref('')
const selectedPresetExtensions = ref([])

const presetExtensionOptions = [
  { label: 'PDF', value: 'pdf' },
  { label: 'DOC', value: 'doc' },
  { label: 'DOCX', value: 'docx' },
  { label: 'XLS', value: 'xls' },
  { label: 'XLSX', value: 'xlsx' },
  { label: 'PPT', value: 'ppt' },
  { label: 'PPTX', value: 'pptx' },
  { label: 'CSV', value: 'csv' },
  { label: 'TXT', value: 'txt' },
  { label: 'JPG', value: 'jpg' },
  { label: 'JPEG', value: 'jpeg' },
  { label: 'PNG', value: 'png' },
  { label: 'WEBP', value: 'webp' },
  { label: 'ZIP', value: 'zip' },
  { label: 'RAR', value: 'rar' },
  { label: '7Z', value: '7z' }
]

const presetExtensionGroups = [
  { label: '办公文档', values: ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'csv', 'txt'] },
  { label: '图片素材', values: ['jpg', 'jpeg', 'png', 'webp'] },
  { label: '压缩包', values: ['zip', 'rar', '7z'] },
  { label: '全部常用', values: presetExtensionOptions.map((item) => item.value) }
]

const presetExtensionSet = new Set(presetExtensionOptions.map((item) => item.value))

const canPreview = computed(() => sourceDirs.value.length > 0 && namesText.value.trim())
const canRun = computed(() => canPreview.value && outputDir.value)
const canExport = computed(() => !!(previewResult.value && outputDir.value))

const normalizeExtensionValue = (value) => String(value || '').trim().toLowerCase().replace(/^\./, '')

const parseExtensionValues = (text) => {
  const rawValues = String(text || '')
    .replace(/\r/g, '\n')
    .replace(/,/g, '\n')
    .replace(/;/g, '\n')
    .split('\n')
    .map((item) => normalizeExtensionValue(item))
    .filter(Boolean)

  return [...new Set(rawValues)]
}

const formatExtensionValues = (values) => values.join('\n')

const syncPresetSelections = () => {
  selectedPresetExtensions.value = parseExtensionValues(extensionsText.value)
    .filter((value) => presetExtensionSet.has(value))
}

watch(extensionsText, syncPresetSelections, { immediate: true })

const addSourceDir = async () => {
  const dir = await selectDirectory()
  if (!dir) return
  if (sourceDirs.value.includes(dir)) {
    ElMessage.warning('该目录已添加')
    return
  }
  sourceDirs.value = [...sourceDirs.value, dir]
  previewResult.value = null
  result.value = null
}

const removeSourceDir = (index) => {
  sourceDirs.value = sourceDirs.value.filter((_, currentIndex) => currentIndex !== index)
  previewResult.value = null
  result.value = null
}

const selectTargetDir = async () => {
  const dir = await selectDirectory()
  if (dir) {
    outputDir.value = dir
    result.value = null
  }
}

const updateExtensionsFromPreset = (values) => {
  const normalizedSelected = [...new Set((values || []).map((item) => normalizeExtensionValue(item)).filter(Boolean))]
  const customValues = parseExtensionValues(extensionsText.value)
    .filter((value) => !presetExtensionSet.has(value))
  extensionsText.value = formatExtensionValues([...normalizedSelected, ...customValues])
}

const applyExtensionGroup = (values) => {
  const current = parseExtensionValues(extensionsText.value)
  const merged = [...new Set([...current, ...values.map((item) => normalizeExtensionValue(item))])]
  extensionsText.value = formatExtensionValues(merged)
}

const clearExtensionFilters = () => {
  extensionsText.value = ''
}

const buildPayload = () => ({
  names_text: namesText.value,
  result_folder_name: resultFolderName.value,
  match_mode: matchMode.value,
  extensions_text: extensionsText.value,
  recursive: recursive.value,
  case_sensitive: caseSensitive.value,
  action: action.value,
  preserve_structure: preserveStructure.value,
  exist_strategy: existStrategy.value
})

const buildPreservedPath = (row) => `${row.source_dir_label}/${row.relative_path}`

const previewMatches = async () => {
  if (!sourceDirs.value.length) {
    ElMessage.warning('请至少添加一个源目录')
    return
  }
  if (!namesText.value.trim()) {
    ElMessage.warning('请填写文件名称列表')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isPreviewing.value = true
    const response = await window.pywebview.api.file.preview_collect_files(sourceDirs.value, buildPayload())
    previewResult.value = response.success ? response : null
    if (response.success) {
      ElMessage.success(response.message || '预览完成')
    } else {
      ElMessage.error(response.message || '预览失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isPreviewing.value = false
  }
}

const startCollect = async () => {
  if (!sourceDirs.value.length) {
    ElMessage.warning('请至少添加一个源目录')
    return
  }
  if (!outputDir.value) {
    ElMessage.warning('请先选择输出位置')
    return
  }
  if (!namesText.value.trim()) {
    ElMessage.warning('请填写文件名称列表')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isRunning.value = true
    const response = await window.pywebview.api.file.collect_files_by_names(
      sourceDirs.value,
      outputDir.value,
      buildPayload()
    )
    result.value = response
    if (response.success) {
      ElMessage.success(response.message || '文件提取完成')
    } else {
      ElMessage.error(response.message || '文件提取失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isRunning.value = false
  }
}

const exportReport = async (reportType) => {
  if (!previewResult.value) {
    ElMessage.warning('请先预览匹配结果')
    return
  }
  if (!outputDir.value) {
    ElMessage.warning('请先选择输出位置')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    exportingType.value = reportType
    const response = await window.pywebview.api.file.export_collect_report(sourceDirs.value, outputDir.value, {
      ...buildPayload(),
      report_type: reportType,
      output_format: exportFormat.value,
      report_name: resultFolderName.value || '按文件名提取清单'
    })
    if (response.success) {
      ElMessage.success(response.message || '清单导出完成')
    } else {
      ElMessage.error(response.message || '清单导出失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    exportingType.value = ''
  }
}
</script>

<style scoped>
.dir-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.dir-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  background: #ffffff;
  border: 1px solid #ebeef5;
  border-radius: 8px;
}

.dir-index {
  flex: 0 0 auto;
  color: #409eff;
  font-weight: 600;
}

.dir-path {
  flex: 1;
  color: #606266;
  word-break: break-all;
}

.rule-panel {
  width: 100%;
  line-height: 1.8;
  color: #606266;
  background: #ffffff;
  border: 1px dashed #dcdfe6;
  border-radius: 8px;
  padding: 12px 14px;
}

.keyword-panel {
  margin-top: 14px;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  flex-wrap: wrap;
}

.keyword-title {
  color: #606266;
}

.keyword-tag {
  margin-right: 4px;
}

.extension-quick-panel {
  width: 100%;
  margin-top: 10px;
  padding: 12px 14px;
  background: #ffffff;
  border: 1px dashed #dcdfe6;
  border-radius: 8px;
}

.extension-quick-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-bottom: 10px;
}

.extension-checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 16px;
}
</style>
