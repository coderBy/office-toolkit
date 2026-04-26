<template>
  <div class="excel-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>Excel 列提取</span>
        </div>
      </template>

      <el-alert title="工具说明" type="info" :closable="false" class="instruction-alert">
        <template #default>
          <div class="instruction-content">
            <p><strong>功能用途：</strong>在线Excel列提取工具，用于提取并保留Excel中特定的数据列，忽略不需要的列或字段。</p>
            <p><strong>Excel列（字段）：</strong>是电子表格中垂直排列的一组单元格。每一列用字母标识，从A开始，之后是B、C，依次类推。</p>
            <p><strong>如何使用：</strong></p>
            <ul>
              <li>点击选择文件，工具会自动加载并读取Excel文件的所有工作表，同时显示第一个工作表的列名或字段名。</li>
              <li>选择需要保留的列名（字段名），然后点击“开始提取”按钮即可提取选中的数据列，并生成新的Excel文件。</li>
              <li>可以自定义Excel文件的保存名称，默认名称为原始文件名加工作表名称，也可以更改为其他名称。</li>
              <li>选择Excel文件后，工具会默认读取第一个工作表的所有字段。如果需要转换其他工作表，可以切换至相应的工作表，并点击下方的“刷新列名”按钮，系统会重新检测并读取该工作表的数据列名。</li>
              <li><strong>样式保留说明：</strong>对于 <code>.xlsx</code> 文件，提取结果会尽量保留当前工作表的原始样式、列宽、公式和筛选设置；对于 <code>.xls</code> 或 <code>.csv</code> 文件，样式保留能力有限。</li>
              <li><strong>安全说明：</strong>Excel数据仅在您的本地环境中处理，不会上传至网络服务器，请放心使用。</li>
            </ul>
          </div>
        </template>
      </el-alert>
      
      <div class="action-bar" style="margin-top: 20px;">
        <el-button type="primary" @click="selectFile">选择文件</el-button>
        <span class="file-info" v-if="filePath">已选择: {{ fileName }}</span>
      </div>

      <div class="settings" v-if="filePath && sheets.length > 0">
        <el-divider content-position="left">提取设置</el-divider>
        <el-form label-width="120px">
          <el-form-item label="选择工作表" v-if="isExcel">
            <el-select v-model="currentSheetName" @change="onSheetChange" style="width: 250px;">
              <el-option
                v-for="sheet in sheets"
                :key="sheet.name"
                :label="sheet.name"
                :value="sheet.name"
              />
            </el-select>
            <el-button style="margin-left: 10px;" @click="refreshColumns">刷新列名</el-button>
          </el-form-item>

          <el-form-item label="表头所在行" v-if="isExcel">
            <el-input-number v-model="headerRow" :min="1" :max="20" @change="refreshColumns" />
            <div class="tip">默认读取第 1 行作为列名；如果你的表头不在第一行，可以在这里调整。</div>
          </el-form-item>

          <el-form-item label="输出选项" v-if="isExcel">
            <div class="options-group">
              <el-checkbox v-model="keepOtherSheets">保留其他工作表</el-checkbox>
            </div>
            <div class="tip">不勾选时，仅输出当前工作表；勾选后，会保留其他工作表内容，仅对当前工作表执行列提取。</div>
          </el-form-item>

          <el-form-item label="选择提取列">
            <div class="column-filter-bar" v-if="currentColumns.length > 0">
              <el-input
                v-model="columnKeyword"
                placeholder="搜索列名，如：姓名、订单号、手机号"
                clearable
                class="column-search"
              />
            </div>
            <div class="column-actions" v-if="currentColumns.length > 0">
              <el-button size="small" @click="selectAllColumns">全选当前</el-button>
              <el-button size="small" @click="invertSelectedColumns">反选当前</el-button>
              <el-button size="small" @click="clearSelectedColumns">清空</el-button>
              <span class="selected-count">已选 {{ selectedColumns.length }} 列</span>
            </div>
            <el-checkbox-group v-model="selectedColumns" class="columns-group">
              <el-checkbox v-for="col in filteredColumns" :key="col" :value="col" :label="col">
                {{ col }}
              </el-checkbox>
            </el-checkbox-group>
            <div v-if="currentColumns.length === 0" class="tip">未能识别到列名，请检查文件或刷新。</div>
            <div v-else-if="filteredColumns.length === 0" class="tip">没有匹配到列，请尝试更换搜索关键词。</div>
          </el-form-item>
        </el-form>

        <el-divider content-position="left">数据预览</el-divider>
        <div class="preview-toolbar">
          <span class="preview-tip">预览前 {{ previewRowCount }} 行数据，用于确认表头行和字段内容</span>
          <el-button size="small" @click="loadPreview" :loading="isPreviewLoading">刷新预览</el-button>
        </div>
        <el-table
          v-if="previewRows.length > 0"
          :data="previewRows"
          style="width: 100%; margin-top: 12px"
          max-height="260"
          border
        >
          <el-table-column
            v-for="col in previewColumns"
            :key="col"
            :prop="col"
            :label="col"
            min-width="140"
            show-overflow-tooltip
          />
        </el-table>
        <div v-else class="tip preview-empty">暂无预览数据，请检查工作表或表头行设置。</div>
        
        <div class="submit-bar">
          <el-button type="success" size="large" @click="startExtract" :loading="isExtracting">开始提取并保存</el-button>
        </div>
      </div>

      <LeadCaptureCard
        title="列提取也可以延伸成你的专属数据工具"
        description="如果你希望把字段筛选、批量导出、固定模板、权限控制和后续数据流转做成一套完整流程，可以继续做定制化开发。"
        :scene-tags="['字段提取', '固定模板导出', '数据预处理', '内部报表工具']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, toRaw } from 'vue'
import { ElMessage } from 'element-plus'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'

const filePath = ref('')
const fileName = ref('')
const sheets = ref([]) // [{name: 'Sheet1', columns: ['A', 'B']}]
const currentSheetName = ref('')
const currentColumns = ref([])
const selectedColumns = ref([])
const isExtracting = ref(false)
const isPreviewLoading = ref(false)
const headerRow = ref(1)
const keepOtherSheets = ref(false)
const columnKeyword = ref('')
const previewColumns = ref([])
const previewRows = ref([])
const previewRowCount = ref(5)

const isExcel = computed(() => {
  return fileName.value.toLowerCase().endsWith('.xlsx') || fileName.value.toLowerCase().endsWith('.xls')
})

const filteredColumns = computed(() => {
  const keyword = columnKeyword.value.trim().toLowerCase()
  if (!keyword) {
    return currentColumns.value
  }

  return currentColumns.value.filter(col => String(col).toLowerCase().includes(keyword))
})

const selectFile = async () => {
  if (window.pywebview && window.pywebview.api) {
    const file = await window.pywebview.api.excel.select_file()
    if (file) {
      filePath.value = file
      fileName.value = file.split('\\').pop().split('/').pop()
      headerRow.value = 1
      keepOtherSheets.value = false
      columnKeyword.value = ''
      await loadSheetsAndColumns()
      await loadPreview()
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以选择文件')
    // 模拟数据用于测试
    filePath.value = 'C:\\mock\\test.xlsx'
    fileName.value = 'test.xlsx'
    sheets.value = [
      { name: 'Sheet1', columns: ['姓名', '年龄', '性别'] },
      { name: 'Sheet2', columns: ['部门', '职位'] }
    ]
    currentSheetName.value = 'Sheet1'
    currentColumns.value = sheets.value[0].columns
    selectedColumns.value = []
    headerRow.value = 1
    keepOtherSheets.value = false
    columnKeyword.value = ''
    previewColumns.value = ['姓名', '年龄', '性别']
    previewRows.value = [
      { 姓名: '张三', 年龄: '28', 性别: '男' },
      { 姓名: '李四', 年龄: '31', 性别: '女' }
    ]
  }
}

const loadSheetsAndColumns = async () => {
  if (window.pywebview && window.pywebview.api) {
    const previousSheetName = currentSheetName.value
    const result = await window.pywebview.api.excel.get_sheets_and_columns(filePath.value, headerRow.value)
    if (result.success) {
      sheets.value = result.sheets
      if (sheets.value.length > 0) {
        const matchedSheet = sheets.value.find(sheet => sheet.name === previousSheetName) || sheets.value[0]
        currentSheetName.value = matchedSheet.name
        currentColumns.value = matchedSheet.columns
        selectedColumns.value = []
      }
    } else {
      ElMessage.error(result.message || '获取文件信息失败')
    }
  }
}

const onSheetChange = (sheetName) => {
  const sheet = sheets.value.find(s => s.name === sheetName)
  if (sheet) {
    currentColumns.value = sheet.columns
    selectedColumns.value = [] // 切换工作表时清空已选列
    loadPreview()
  }
}

const selectAllColumns = () => {
  const merged = new Set([...selectedColumns.value, ...filteredColumns.value])
  selectedColumns.value = Array.from(merged)
}

const invertSelectedColumns = () => {
  const currentSelected = new Set(selectedColumns.value)
  filteredColumns.value.forEach(col => {
    if (currentSelected.has(col)) {
      currentSelected.delete(col)
    } else {
      currentSelected.add(col)
    }
  })
  selectedColumns.value = currentColumns.value.filter(col => currentSelected.has(col))
}

const clearSelectedColumns = () => {
  selectedColumns.value = []
}

const loadPreview = async () => {
  if (!filePath.value) return

  if (window.pywebview && window.pywebview.api) {
    try {
      isPreviewLoading.value = true
      const result = await window.pywebview.api.excel.preview_extract_data(
        filePath.value,
        currentSheetName.value,
        headerRow.value,
        previewRowCount.value
      )

      if (result.success) {
        previewColumns.value = result.columns || []
        previewRows.value = result.rows || []
        if (result.sheet_name && result.sheet_name !== currentSheetName.value) {
          currentSheetName.value = result.sheet_name
        }
      } else {
        previewColumns.value = []
        previewRows.value = []
        ElMessage.error(result.message || '预览加载失败')
      }
    } catch (error) {
      previewColumns.value = []
      previewRows.value = []
      ElMessage.error('预览加载失败: ' + error)
    } finally {
      isPreviewLoading.value = false
    }
  }
}

const refreshColumns = async () => {
  // 重新加载当前文件的信息
  await loadSheetsAndColumns()
  await loadPreview()
  // 恢复之前选中的 sheet
  if (currentSheetName.value) {
    onSheetChange(currentSheetName.value)
  }
  ElMessage.success('列名已刷新')
}

const startExtract = async () => {
  if (!filePath.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  if (selectedColumns.value.length === 0) {
    ElMessage.warning('请至少选择一列')
    return
  }
  if (headerRow.value < 1) {
    ElMessage.warning('表头行号必须大于等于 1')
    return
  }
  
  if (window.pywebview && window.pywebview.api) {
    try {
      isExtracting.value = true
      
      // 1. 选择保存路径
      // 生成默认名称: 原始文件名 + 工作表名称
      const defaultName = `${fileName.value.split('.').slice(0, -1).join('.')}_${currentSheetName.value}.xlsx`
      const savePath = await window.pywebview.api.excel.select_save_path(defaultName)
      if (!savePath) {
        isExtracting.value = false
        return // 用户取消保存
      }
      
      // 2. 调用提取接口
      const result = await window.pywebview.api.excel.extract_columns(
        filePath.value,
        currentSheetName.value,
        toRaw(selectedColumns.value),
        savePath,
        {
          header_row: headerRow.value,
          keep_other_sheets: keepOtherSheets.value
        }
      )
      
      if (result.success) {
        ElMessage.success({
          message: result.message,
          duration: 5000
        })
        if (result.warnings && result.warnings.length > 0) {
          result.warnings.forEach(item => ElMessage.warning(item))
        }
      } else {
        ElMessage.error('提取失败: ' + result.message)
      }
    } catch (error) {
      ElMessage.error('发生异常: ' + error)
    } finally {
      isExtracting.value = false
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以执行提取')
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
  gap: 15px;
}
.file-info {
  color: #606266;
  font-size: 14px;
}
.settings {
  margin-top: 30px;
}
.options-group {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.column-actions {
  margin-bottom: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.column-filter-bar {
  margin-bottom: 10px;
}
.column-search {
  max-width: 320px;
}
.selected-count {
  color: #606266;
  font-size: 13px;
  line-height: 32px;
}
.columns-group {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  max-height: 200px;
  overflow-y: auto;
  padding: 10px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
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
.preview-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
}
.preview-tip {
  color: #606266;
  font-size: 13px;
}
.preview-empty {
  margin-top: 12px;
}
.instruction-alert {
  margin-bottom: 20px;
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
</style>
