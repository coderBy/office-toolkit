<template>
  <div class="excel-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>Excel 文件拆分</span>
        </div>
      </template>

      <el-alert title="工具说明" type="info" :closable="false" class="instruction-alert">
        <template #default>
          <div class="instruction-content">
            <p><strong>功能用途：</strong>将一个包含大量数据的 Excel 文件，按照指定规则拆分为多个小文件。</p>
            <p><strong>拆分模式：</strong></p>
            <ul>
              <li><strong>按固定行数拆分：</strong>例如每 1000 行拆分为一个独立的文件。</li>
              <li><strong>按列值拆分：</strong>根据选定列的内容进行分组拆分，例如选择“部门”列，则每个部门的数据会被拆分为一个独立的文件。支持多列组合拆分。</li>
            </ul>
            <p><strong>特点：</strong>拆分后的文件将最大程度保留原表格式（包括字体、颜色、列宽等）。</p>
          </div>
        </template>
      </el-alert>
      
      <div class="action-bar" style="margin-top: 20px;">
        <el-button type="primary" @click="selectFile">选择文件</el-button>
        <span class="file-info" v-if="filePath">已选择: {{ fileName }}</span>
      </div>

      <div class="settings" v-if="filePath && sheets.length > 0">
        <el-divider content-position="left">拆分设置</el-divider>
        <el-form label-width="120px">
          <el-form-item label="选择工作表">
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

          <el-form-item label="拆分方式">
            <el-radio-group v-model="splitMode">
              <el-radio value="rows">按固定行数拆分</el-radio>
              <el-radio value="columns">按列值拆分</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="每份行数" v-if="splitMode === 'rows'">
            <el-input-number v-model="chunkSize" :min="1" :step="100" style="width: 200px;" />
            <span class="tip" style="margin-left: 10px;">（不包含表头）</span>
          </el-form-item>

          <el-form-item label="选择拆分列" v-if="splitMode === 'columns'">
            <div class="column-filter-bar" v-if="currentColumns.length > 0">
              <el-input
                v-model="columnKeyword"
                placeholder="搜索拆分列，如：部门、区域、门店"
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
            <div v-if="currentColumns.length === 0" class="tip">未能识别到列名，请检查文件。</div>
            <div v-else-if="filteredColumns.length === 0" class="tip">没有匹配到列，请尝试调整搜索关键词。</div>
          </el-form-item>
          
          <el-divider content-position="left">高级与输出设置</el-divider>
          
          <el-form-item label="表头行数">
            <el-input-number v-model="headerRows" :min="1" :max="10" @change="refreshColumns" />
            <div class="tip" style="margin-left: 10px;">（对于多行合并表头，请增加此数值）</div>
          </el-form-item>
          
          <el-form-item label="命名规则">
            <el-input v-model="namingTemplate" placeholder="如 {base_name}_{suffix}" style="width: 300px;" />
            <div class="tip">可用变量: {base_name} 原文件名, {suffix} 拆分值/序号, {date} 当前日期</div>
          </el-form-item>
          
          <el-form-item label="创建子文件夹">
            <el-switch v-model="createSubFolder" active-text="是" inactive-text="否" />
            <div class="tip" style="margin-left: 15px;">（勾选后，会为每个拆分项单独创建一个文件夹）</div>
          </el-form-item>
          
          <el-form-item label="同名文件策略">
            <el-select v-model="existStrategy" style="width: 200px;">
              <el-option label="覆盖现有文件" value="overwrite" />
              <el-option label="自动重命名 (加序号)" value="rename" />
              <el-option label="跳过不处理" value="skip" />
            </el-select>
          </el-form-item>
        </el-form>
        
        <div class="submit-bar">
          <el-button type="success" size="large" @click="startSplit" :loading="isSplitting">开始拆分并选择保存位置</el-button>
        </div>
      </div>

      <LeadCaptureCard
        title="Excel 拆分能力也能做成更完整的业务流程"
        description="如果你需要把按行拆分、按列值拆分、命名规则、输出目录和后续分发动作整合成标准流程，可以进一步做定制开发。"
        :scene-tags="['数据分发', '门店分表', '部门拆分', '批量交付']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { computed, ref, toRaw } from 'vue'
import { ElMessage } from 'element-plus'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'

const filePath = ref('')
const fileName = ref('')
const sheets = ref([])
const currentSheetName = ref('')
const currentColumns = ref([])

const splitMode = ref('rows')
const chunkSize = ref(1000)
const selectedColumns = ref([])
const isSplitting = ref(false)

const headerRows = ref(1)
const namingTemplate = ref('{base_name}_{suffix}')
const createSubFolder = ref(false)
const existStrategy = ref('overwrite')
const columnKeyword = ref('')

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
      sheets.value = []
      headerRows.value = 1
      splitMode.value = 'rows'
      chunkSize.value = 1000
      selectedColumns.value = []
      currentColumns.value = []
      currentSheetName.value = ''
      columnKeyword.value = ''
      namingTemplate.value = '{base_name}_{suffix}'
      createSubFolder.value = false
      existStrategy.value = 'overwrite'
      await loadSheetsAndColumns()
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以选择文件')
  }
}

const loadSheetsAndColumns = async () => {
  if (window.pywebview && window.pywebview.api) {
    const previousSheetName = currentSheetName.value
    const result = await window.pywebview.api.excel.get_sheets_and_columns(filePath.value, headerRows.value)
    if (result.success) {
      sheets.value = result.sheets
      if (sheets.value.length > 0) {
        const matchedSheet = sheets.value.find(sheet => sheet.name === previousSheetName) || sheets.value[0]
        currentSheetName.value = matchedSheet.name
        currentColumns.value = matchedSheet.columns
        selectedColumns.value = []
        columnKeyword.value = ''
      }
    } else {
      sheets.value = []
      currentColumns.value = []
      selectedColumns.value = []
      currentSheetName.value = ''
      ElMessage.error(result.message || '获取文件信息失败')
    }
  }
}

const onSheetChange = (sheetName) => {
  const sheet = sheets.value.find(s => s.name === sheetName)
  if (sheet) {
    currentColumns.value = sheet.columns
    selectedColumns.value = []
    columnKeyword.value = ''
  }
}

const refreshColumns = async () => {
  if (!filePath.value) {
    return
  }

  if (headerRows.value < 1) {
    ElMessage.warning('表头行数必须大于等于 1')
    return
  }

  await loadSheetsAndColumns()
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

const startSplit = async () => {
  if (!filePath.value) {
    ElMessage.warning('请先选择文件')
    return
  }

  if (!currentSheetName.value) {
    ElMessage.warning('请选择需要拆分的工作表')
    return
  }

  if (headerRows.value < 1) {
    ElMessage.warning('表头行数必须大于等于 1')
    return
  }

  if (splitMode.value === 'rows' && chunkSize.value < 1) {
    ElMessage.warning('每份行数必须大于等于 1')
    return
  }
  
  if (splitMode.value === 'columns' && selectedColumns.value.length === 0) {
    ElMessage.warning('请至少选择一列作为拆分依据')
    return
  }

  if (splitMode.value === 'columns') {
    const invalidColumns = selectedColumns.value.filter(col => !currentColumns.value.includes(col))
    if (invalidColumns.length > 0) {
      ElMessage.warning('当前拆分列与表头不一致，请刷新列名后重新选择')
      return
    }
  }

  const normalizedTemplate = namingTemplate.value.trim()
  if (!normalizedTemplate) {
    ElMessage.warning('请输入命名规则')
    return
  }

  if (!normalizedTemplate.includes('{suffix}')) {
    ElMessage.warning('命名规则中必须包含 {suffix}，否则拆分结果无法区分')
    return
  }
  
  if (window.pywebview && window.pywebview.api) {
    try {
      isSplitting.value = true
      
      // 1. 选择保存文件夹
      const outputDir = await window.pywebview.api.excel.select_directory()
      if (!outputDir) {
        isSplitting.value = false
        return // 用户取消保存
      }
      
      // 2. 调用拆分接口
      const splitParams = splitMode.value === 'rows' ? chunkSize.value : toRaw(selectedColumns.value)
      
      const options = {
        header_rows: headerRows.value,
        naming_template: normalizedTemplate,
        create_subfolder: createSubFolder.value,
        exist_strategy: existStrategy.value
      }
      
      const result = await window.pywebview.api.excel.split_file(
        filePath.value,
        currentSheetName.value,
        splitMode.value,
        splitParams,
        outputDir,
        options
      )
      
      if (result.success) {
        ElMessage.success({
          message: result.message,
          duration: 5000
        })
      } else {
        ElMessage.error('拆分失败: ' + result.message)
      }
    } catch (error) {
      ElMessage.error('发生异常: ' + error)
    } finally {
      isSplitting.value = false
    }
  } else {
    ElMessage.warning('请在桌面客户端环境中运行以执行拆分')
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
.column-filter-bar {
  margin-bottom: 10px;
}
.column-search {
  max-width: 320px;
}
.column-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.selected-count {
  color: #606266;
  font-size: 13px;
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
