<template>
  <div class="excel-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>Excel 文件合并</span>
        </div>
      </template>

      <el-alert title="工具说明与合并逻辑" type="info" :closable="false" class="instruction-alert">
        <template #default>
          <div class="instruction-content">
            <p><strong>功能用途：</strong>将多个 Excel 文件或 CSV 文件按设定规则合并为一个新的 Excel 文件。</p>
            <p><strong>合并逻辑：</strong></p>
            <ul>
              <li>支持先检查文件结构，再执行合并，减少因表头或工作表不一致导致的错误。</li>
              <li>可选择读取每个文件的<strong>第一个工作表</strong>，或按指定工作表名称读取。</li>
              <li>支持两种合并方式：
                <ul>
                  <li><strong>合并为一个 Sheet：</strong>可按严格一致、首文件表头、并集、交集四种策略处理列。</li>
                  <li><strong>合并为多个 Sheet：</strong>每个文件作为新文件的一个独立 Sheet，Sheet 名称默认为原文件名。</li>
                </ul>
              </li>
              <li>支持手工配置<strong>列映射</strong>，可把不同文件中的同义列统一映射到同一个目标列。</li>
              <li>导出结果仅保留<strong>数据内容</strong>，不保留原 Excel 的样式、批注、公式格式等展示效果。</li>
            </ul>
            <p><strong>举例说明（合并为一个 Sheet）：</strong></p>
            <ul>
              <li><code>1月数据.xlsx</code>：表头为 [姓名, 年龄]，包含 2 条数据。</li>
              <li><code>2月数据.xlsx</code>：表头为 [姓名, 年龄]，包含 3 条数据。</li>
              <li><strong>合并结果：</strong>将生成一个新的 Excel，表头为 [姓名, 年龄]，共包含 5 条数据。</li>
            </ul>
            <p class="sub-tip">（如果勾选了“添加数据来源文件列”，则表头变为 [姓名, 年龄, 数据来源]，每一行会记录该数据来源于哪个文件，如“1月数据.xlsx”）。</p>
          </div>
        </template>
      </el-alert>
      
      <div class="action-bar" style="margin-top: 20px;">
        <el-button type="primary" @click="selectFiles">选择文件</el-button>
        <el-button :disabled="fileList.length === 0" @click="sortFilesByName">按文件名排序</el-button>
        <el-button type="warning" :disabled="fileList.length === 0" @click="inspectFiles" :loading="isInspecting">检查文件结构</el-button>
        <span class="file-count" v-if="fileList.length > 0">已选择 {{ fileList.length }} 个文件</span>
      </div>

      <el-table :data="fileTableData" style="width: 100%; margin-top: 15px" max-height="300" v-if="fileList.length > 0">
        <el-table-column type="index" label="序号" width="60" />
        <el-table-column prop="name" label="文件名" />
        <el-table-column prop="path" label="文件路径" show-overflow-tooltip />
        <el-table-column label="操作" width="210">
          <template #default="scope">
            <div class="row-actions">
              <el-button size="small" @click="moveFileUp(scope.$index)" :disabled="scope.$index === 0">上移</el-button>
              <el-button size="small" @click="moveFileDown(scope.$index)" :disabled="scope.$index === fileList.length - 1">下移</el-button>
              <el-button type="danger" size="small" @click="removeFile(scope.$index)">移除</el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <div class="inspection-panel" v-if="inspectionResult">
        <el-divider content-position="left">预检查结果</el-divider>
        <div class="inspection-summary">
          <div class="summary-item">文件总数：{{ inspectionResult.summary.total_files }}</div>
          <div class="summary-item">可读取：{{ inspectionResult.summary.readable_files }}</div>
          <div class="summary-item">不可读取：{{ inspectionResult.summary.unreadable_files }}</div>
          <div class="summary-item">预估总行数：{{ inspectionResult.summary.estimated_total_rows }}</div>
        </div>

        <el-alert
          v-if="inspectionWarnings.length > 0"
          title="检查发现以下风险，请确认后再执行合并"
          type="warning"
          :closable="false"
          class="inspection-alert"
        >
          <template #default>
            <ul class="inspection-list">
              <li v-for="item in inspectionWarnings" :key="item">{{ item }}</li>
            </ul>
          </template>
        </el-alert>

        <el-table :data="inspectionResult.files" style="width: 100%; margin-top: 12px" max-height="320">
          <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
          <el-table-column prop="selected_sheet" label="工作表" min-width="120" show-overflow-tooltip />
          <el-table-column prop="row_count" label="行数" width="90" />
          <el-table-column prop="column_count" label="列数" width="90" />
          <el-table-column label="状态" width="100">
            <template #default="scope">
              <el-tag :type="scope.row.readable ? 'success' : 'danger'">
                {{ scope.row.readable ? '可合并' : '异常' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="列名预览" min-width="220" show-overflow-tooltip>
            <template #default="scope">
              {{ scope.row.columns.join('，') || '-' }}
            </template>
          </el-table-column>
          <el-table-column label="问题说明" min-width="220" show-overflow-tooltip>
            <template #default="scope">
              {{ formatIssues(scope.row) }}
            </template>
          </el-table-column>
        </el-table>
      </div>

      <div class="settings" v-if="fileList.length > 0">
        <el-divider content-position="left">合并设置</el-divider>
        <el-form label-width="120px">
          <el-form-item label="合并方式">
            <el-radio-group v-model="mergeMode">
              <el-radio value="single">合并为一个 Sheet</el-radio>
              <el-radio value="multiple">合并为多个 Sheet</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="工作表选择">
            <el-radio-group v-model="sheetMode">
              <el-radio value="first">读取第一个 Sheet</el-radio>
              <el-radio value="by_name">按名称读取 Sheet</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="指定 Sheet" v-if="sheetMode === 'by_name'">
            <el-input v-model="targetSheetName" placeholder="请输入需要读取的工作表名称，如：Sheet1" clearable></el-input>
          </el-form-item>
          <el-form-item label="表头策略" v-if="mergeMode === 'single'">
            <el-radio-group v-model="headerStrategy">
              <el-radio value="strict">严格一致</el-radio>
              <el-radio value="first_file">按首文件表头</el-radio>
              <el-radio value="union">按并集合并</el-radio>
              <el-radio value="intersection">按交集合并</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="列映射" v-if="mergeMode === 'single'">
            <el-radio-group v-model="columnMappingMode">
              <el-radio value="none">不启用</el-radio>
              <el-radio value="manual">手工映射</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="目标列" v-if="mergeMode === 'single' && columnMappingMode === 'manual'">
            <el-input
              v-model="targetColumns"
              type="textarea"
              :rows="2"
              placeholder="请输入合并后的目标列名，多个列名用逗号分隔，如：姓名,手机号,订单号"
            />
          </el-form-item>
          <el-form-item label="映射规则" v-if="mergeMode === 'single' && columnMappingMode === 'manual'">
            <el-input
              v-model="columnMappingText"
              type="textarea"
              :rows="6"
              placeholder="每行一条规则，格式：目标列=源列1|源列2。示例：&#10;姓名=姓名|客户姓名|联系人&#10;手机号=手机号|联系电话|手机号码&#10;订单号=订单号|单号"
            />
            <div class="tip">说明：系统会按从左到右顺序寻找可用源列，并统一输出为你配置的目标列。</div>
            <div class="tip" v-if="inspectionResult?.global_analysis?.union_columns?.length">
              当前检测到的列名：{{ inspectionResult.global_analysis.union_columns.join('，') }}
            </div>
          </el-form-item>
          <el-form-item label="列格式设置">
            <el-radio-group v-model="textFormatMode">
              <el-radio value="none">默认（自动识别）</el-radio>
              <el-radio value="all">所有列设为文本</el-radio>
              <el-radio value="specific">指定列设为文本</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="指定文本列" v-if="textFormatMode === 'specific'">
            <el-input v-model="specificColumns" placeholder="请输入列名，多个列名用逗号分隔，如：身份证号,手机号" clearable></el-input>
          </el-form-item>
          <el-form-item label="清洗选项">
            <div class="checkbox-group">
              <el-checkbox v-model="removeEmptyRows">删除全空行</el-checkbox>
              <el-checkbox v-model="trimSpaces">去除文本首尾空格</el-checkbox>
              <el-checkbox v-model="allowPartialSuccess">允许跳过异常文件继续合并</el-checkbox>
            </div>
          </el-form-item>
          <el-form-item label="去重方式">
            <el-radio-group v-model="deduplicateMode">
              <el-radio value="none">不去重</el-radio>
              <el-radio value="all">整行去重</el-radio>
              <el-radio value="specific">按指定列去重</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="去重列" v-if="deduplicateMode === 'specific'">
            <el-input v-model="deduplicateColumns" placeholder="请输入去重列名，多个列名用逗号分隔，如：订单号,手机号" clearable></el-input>
          </el-form-item>
          <el-form-item label="附加选项" v-if="mergeMode === 'single'">
            <el-checkbox v-model="addSourceColumn">添加数据来源文件列</el-checkbox>
            <div class="tip">勾选后，会在表格末尾添加一列“数据来源”，记录该行数据所在的文件名。</div>
          </el-form-item>
        </el-form>
        
        <div class="submit-bar">
          <el-button @click="inspectFiles" :loading="isInspecting">重新检查</el-button>
          <el-button type="success" size="large" @click="startMerge" :loading="isMerging">开始合并并保存</el-button>
        </div>
      </div>

      <div class="result-panel" v-if="mergeResult">
        <el-divider content-position="left">执行结果</el-divider>
        <el-alert :title="mergeResult.success ? '合并完成' : '合并失败'" :type="mergeResult.success ? 'success' : 'error'" :closable="false">
          <template #default>
            <div class="result-message">{{ mergeResult.message }}</div>
            <div class="inspection-summary" v-if="mergeResult.stats">
              <div class="summary-item">成功文件：{{ mergeResult.stats.success_files }}</div>
              <div class="summary-item">失败文件：{{ mergeResult.stats.failed_files }}</div>
              <div class="summary-item">跳过文件：{{ mergeResult.stats.skipped_files }}</div>
              <div class="summary-item">写入总行数：{{ mergeResult.stats.total_rows_written }}</div>
            </div>
            <ul class="inspection-list" v-if="mergeResult.warnings && mergeResult.warnings.length > 0">
              <li v-for="item in mergeResult.warnings" :key="item">{{ item }}</li>
            </ul>
            <div class="report-actions">
              <el-button
                v-if="canExportReport"
                type="primary"
                plain
                @click="exportMergeReport"
              >
                导出错误报告
              </el-button>
            </div>
          </template>
        </el-alert>

        <el-table
          v-if="mergeResult.failed_files && mergeResult.failed_files.length > 0"
          :data="mergeResult.failed_files"
          style="width: 100%; margin-top: 12px"
          max-height="240"
        >
          <el-table-column prop="name" label="失败文件" min-width="180" show-overflow-tooltip />
          <el-table-column prop="reason" label="失败原因" min-width="260" show-overflow-tooltip />
        </el-table>
      </div>

      <LeadCaptureCard
        title="Excel 合并规则还可以继续按你的业务定制"
        description="如果你需要把表头映射、数据清洗、字段校验、错误报告、导入模板和企业内部流程结合起来，可以在当前工具基础上继续做定制开发。"
        :scene-tags="['多表合并', '字段映射', '数据清洗', '业务导入工具']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'

const fileList = ref([])
const mergeMode = ref('single')
const sheetMode = ref('first')
const targetSheetName = ref('')
const headerStrategy = ref('first_file')
const columnMappingMode = ref('none')
const targetColumns = ref('')
const columnMappingText = ref('')
const addSourceColumn = ref(false)
const isMerging = ref(false)
const isInspecting = ref(false)
const textFormatMode = ref('none')
const specificColumns = ref('')
const removeEmptyRows = ref(true)
const trimSpaces = ref(false)
const allowPartialSuccess = ref(true)
const deduplicateMode = ref('none')
const deduplicateColumns = ref('')
const inspectionResult = ref(null)
const mergeResult = ref(null)

const fileTableData = computed(() => {
  return fileList.value.map(path => {
    // 处理 Windows 和 Unix 路径分隔符，提取文件名
    const name = path.split('\\').pop().split('/').pop()
    return { name, path }
  })
})

const inspectionWarnings = computed(() => {
  if (!inspectionResult.value) return []

  const analysis = inspectionResult.value.global_analysis || {}
  const warnings = []

  if (analysis.missing_sheet_files?.length) {
    warnings.push(`以下文件未找到指定工作表：${analysis.missing_sheet_files.join('、')}`)
  }
  if (analysis.header_mismatch_files?.length) {
    warnings.push(`以下文件表头与首个可读文件不一致：${analysis.header_mismatch_files.join('、')}`)
  }
  if (analysis.empty_files?.length) {
    warnings.push(`以下文件没有可合并的数据行：${analysis.empty_files.join('、')}`)
  }
  if (analysis.estimated_total_rows > 1048576 && mergeMode.value === 'single') {
    warnings.push('预估总行数超过 Excel 单个 Sheet 上限，建议改为“合并为多个 Sheet”')
  }

  return warnings
})

const resetResultState = () => {
  inspectionResult.value = null
  mergeResult.value = null
}

const parseColumns = (value) => {
  return value.split(/[,，]/).map(item => item.trim()).filter(Boolean)
}

const parseColumnMapping = (text) => {
  const mapping = {}
  const rows = text.split(/\r?\n/).map(item => item.trim()).filter(Boolean)

  rows.forEach((row, index) => {
    const separatorIndex = row.indexOf('=')
    if (separatorIndex === -1) {
      throw new Error(`第 ${index + 1} 行映射规则缺少 "="`)
    }

    const target = row.slice(0, separatorIndex).trim()
    const sourceText = row.slice(separatorIndex + 1).trim()
    const sources = sourceText.split('|').map(item => item.trim()).filter(Boolean)

    if (!target) {
      throw new Error(`第 ${index + 1} 行缺少目标列名`)
    }
    if (sources.length === 0) {
      throw new Error(`第 ${index + 1} 行缺少源列名`)
    }

    mapping[target] = sources
  })

  return mapping
}

const canExportReport = computed(() => {
  if (!mergeResult.value) return false
  const failedFiles = mergeResult.value.failed_files || []
  const warnings = mergeResult.value.warnings || []
  return failedFiles.length > 0 || warnings.length > 0
})

const buildMergeOptions = () => {
  let columnMapping = {}
  if (columnMappingMode.value === 'manual') {
    columnMapping = parseColumnMapping(columnMappingText.value)
  }

  return {
    merge_mode: mergeMode.value,
    sheet_mode: sheetMode.value,
    target_sheet_name: targetSheetName.value,
    header_strategy: headerStrategy.value,
    column_mapping_mode: columnMappingMode.value,
    target_columns: columnMappingMode.value === 'manual' ? parseColumns(targetColumns.value) : [],
    column_mapping: columnMapping,
    add_source_column: addSourceColumn.value,
    text_format_mode: textFormatMode.value,
    text_columns: textFormatMode.value === 'specific' ? parseColumns(specificColumns.value) : [],
    remove_empty_rows: removeEmptyRows.value,
    trim_spaces: trimSpaces.value,
    allow_partial_success: allowPartialSuccess.value,
    deduplicate_mode: deduplicateMode.value,
    deduplicate_columns: deduplicateMode.value === 'specific' ? parseColumns(deduplicateColumns.value) : []
  }
}

const validateBeforeMerge = () => {
  if (sheetMode.value === 'by_name' && !targetSheetName.value.trim()) {
    ElMessage.warning('请选择“按名称读取 Sheet”时必须填写工作表名称')
    return false
  }

  if (textFormatMode.value === 'specific' && parseColumns(specificColumns.value).length === 0) {
    ElMessage.warning('请选择指定文本列后，至少填写一个列名')
    return false
  }

  if (deduplicateMode.value === 'specific' && parseColumns(deduplicateColumns.value).length === 0) {
    ElMessage.warning('请选择按指定列去重后，至少填写一个列名')
    return false
  }

  if (columnMappingMode.value === 'manual') {
    if (parseColumns(targetColumns.value).length === 0) {
      ElMessage.warning('启用手工列映射后，请至少填写一个目标列')
      return false
    }

    try {
      const mapping = parseColumnMapping(columnMappingText.value)
      const targetList = parseColumns(targetColumns.value)
      const missingTargets = targetList.filter(item => !mapping[item])
      if (missingTargets.length > 0) {
        ElMessage.warning(`以下目标列缺少映射规则：${missingTargets.join('、')}`)
        return false
      }
    } catch (error) {
      ElMessage.warning(error.message || '列映射规则格式不正确')
      return false
    }
  }

  return true
}

const selectFiles = async () => {
  if (window.pywebview && window.pywebview.api) {
    const files = await window.pywebview.api.excel.select_files()
    if (files && files.length > 0) {
      resetResultState()
      // 追加新文件，过滤重复项
      files.forEach(f => {
        if (!fileList.value.includes(f)) {
          fileList.value.push(f)
        }
      })
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以选择文件')
    // 仅用于浏览器开发环境调试预览
    fileList.value.push('C:\\mock\\1月数据.xlsx')
    fileList.value.push('C:\\mock\\2月数据.csv')
  }
}

const removeFile = (index) => {
  resetResultState()
  fileList.value.splice(index, 1)
}

const moveFileUp = (index) => {
  if (index <= 0) return
  resetResultState()
  const temp = fileList.value[index - 1]
  fileList.value[index - 1] = fileList.value[index]
  fileList.value[index] = temp
}

const moveFileDown = (index) => {
  if (index >= fileList.value.length - 1) return
  resetResultState()
  const temp = fileList.value[index + 1]
  fileList.value[index + 1] = fileList.value[index]
  fileList.value[index] = temp
}

const sortFilesByName = () => {
  resetResultState()
  fileList.value.sort((a, b) => {
    const aName = a.split('\\').pop().split('/').pop()
    const bName = b.split('\\').pop().split('/').pop()
    return aName.localeCompare(bName, 'zh-CN')
  })
}

const formatIssues = (row) => {
  const items = [...(row.errors || []), ...(row.warnings || [])].filter(Boolean)
  return items.length > 0 ? items.join('；') : '-'
}

const inspectFiles = async (showSuccessMessage = true) => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请先选择需要合并的文件')
    return null
  }

  if (!validateBeforeMerge()) {
    return null
  }

  if (window.pywebview && window.pywebview.api) {
    try {
      isInspecting.value = true
      mergeResult.value = null
      const result = await window.pywebview.api.excel.inspect_merge_files(fileList.value, buildMergeOptions())
      inspectionResult.value = result

      if (!result.success) {
        ElMessage.error(result.message || '文件检查失败')
        return null
      }

      if (showSuccessMessage) {
        ElMessage.success('文件检查完成')
      }

      return result
    } catch (error) {
      ElMessage.error('检查失败: ' + error)
      return null
    } finally {
      isInspecting.value = false
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以执行检查')
    return null
  }
}

const startMerge = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请先选择需要合并的文件')
    return
  }

  if (!validateBeforeMerge()) {
    return
  }

  if (window.pywebview && window.pywebview.api) {
    try {
      isMerging.value = true
      const inspectResult = await inspectFiles(false)
      if (!inspectResult || !inspectResult.success) {
        return
      }

      if (
        mergeMode.value === 'single' &&
        headerStrategy.value === 'strict' &&
        !inspectResult.global_analysis?.can_merge_strictly
      ) {
        ElMessage.error('严格一致模式下存在表头或工作表异常，请先调整配置后再合并')
        return
      }

      // 1. 选择保存路径
      const savePath = await window.pywebview.api.excel.select_save_path()
      if (!savePath) {
        return // 用户取消保存
      }

      // 2. 调用合并接口
      const result = await window.pywebview.api.excel.merge_files(fileList.value, {
        ...buildMergeOptions(),
        save_path: savePath
      })

      mergeResult.value = result
      if (result.success) {
        ElMessage.success({
          message: result.message,
          duration: 5000
        })
      } else {
        ElMessage.error('合并失败: ' + result.message)
      }
    } catch (error) {
      ElMessage.error('发生异常: ' + error)
    } finally {
      isMerging.value = false
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以执行合并')
  }
}

const exportMergeReport = async () => {
  if (!mergeResult.value || !canExportReport.value) {
    ElMessage.warning('当前没有可导出的错误报告')
    return
  }

  if (window.pywebview && window.pywebview.api) {
    try {
      const savePath = await window.pywebview.api.excel.select_save_path('合并错误报告.xlsx')
      if (!savePath) {
        return
      }

      const result = await window.pywebview.api.excel.export_merge_report(mergeResult.value, savePath)
      if (result.success) {
        ElMessage.success(result.message)
      } else {
        ElMessage.error(result.message || '错误报告导出失败')
      }
    } catch (error) {
      ElMessage.error('导出错误报告失败: ' + error)
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以导出报告')
  }
}
</script>

<style scoped>
.excel-tool {
  /* padding: 10px; */
}
.box-card {
  max-width: 100%;
  margin: 0 auto;
}
.card-header {
  font-weight: bold;
  font-size: 16px;
}
.action-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 15px;
}
.file-count {
  color: #606266;
  font-size: 14px;
}
.row-actions {
  display: flex;
  gap: 6px;
}
.settings {
  margin-top: 30px;
}
.tip {
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
  margin-top: 5px;
}
.submit-bar {
  margin-top: 30px;
  text-align: center;
}
.instruction-alert {
  margin-bottom: 20px;
}
.inspection-panel,
.result-panel {
  margin-top: 24px;
}
.inspection-summary {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.summary-item {
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 13px;
  color: #606266;
}
.inspection-alert {
  margin-top: 12px;
}
.inspection-list {
  margin: 0;
  padding-left: 18px;
}
.checkbox-group {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
}
.result-message {
  margin-bottom: 10px;
  white-space: pre-wrap;
}
.report-actions {
  margin-top: 12px;
}
.instruction-content {
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
}
.instruction-content p {
  margin: 8px 0;
}
.instruction-content ul {
  margin: 5px 0;
  padding-left: 20px;
}
.instruction-content li {
  margin-bottom: 4px;
}
.sub-tip {
  color: #909399;
  font-style: italic;
}
</style>
