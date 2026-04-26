<template>
  <div class="pdf-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>PDF 工具中心</span>
        </div>
      </template>

      <el-tabs v-model="activeTool" class="tool-tabs">
        <el-tab-pane label="PDF 合成" name="merge">
          <div class="tool-section">
            <el-alert title="支持普通合成与智能合并两种模式。普通合成适合手动排顺序；智能合并适合按目录规则批量生成多个 PDF。" type="success" :closable="false" />

            <div class="mode-panel">
              <el-radio-group v-model="mergeMode" @change="handleMergeModeChange">
                <el-radio-button label="普通合成" value="manual" />
                <el-radio-button label="智能合并" value="smart" />
              </el-radio-group>
            </div>

            <template v-if="mergeMode === 'manual'">
              <div class="action-bar">
                <el-button type="primary" @click="selectMergeFiles">选择 PDF/图片</el-button>
                <el-button :disabled="mergeItems.length === 0" @click="inspectMergeSources" :loading="isInspectingMerge">检查源文件</el-button>
                <span class="file-info" v-if="mergeItems.length > 0">已选择 {{ mergeItems.length }} 个源文件</span>
              </div>

              <el-table v-if="mergeItems.length > 0" :data="mergeItems" style="width: 100%; margin-top: 15px" max-height="320">
                <el-table-column type="index" label="序号" width="60" />
                <el-table-column label="文件名" min-width="180" show-overflow-tooltip>
                  <template #default="scope">
                    <div>{{ scope.row.name }}</div>
                    <div class="sub-text">{{ scope.row.path }}</div>
                  </template>
                </el-table-column>
                <el-table-column label="类型" width="90">
                  <template #default="scope">
                    <el-tag :type="scope.row.sourceType === 'pdf' ? 'primary' : 'success'">
                      {{ scope.row.sourceType === 'pdf' ? 'PDF' : '图片' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="页码范围" min-width="170">
                  <template #default="scope">
                    <el-input
                      v-model="scope.row.pageRange"
                      :disabled="scope.row.sourceType !== 'pdf'"
                      placeholder="留空为全部，如 1-3,5"
                      clearable
                    />
                  </template>
                </el-table-column>
                <el-table-column label="打开密码" min-width="150">
                  <template #default="scope">
                    <el-input
                      v-model="scope.row.password"
                      :disabled="scope.row.sourceType !== 'pdf'"
                      type="password"
                      show-password
                      placeholder="加密 PDF 可填写"
                      clearable
                    />
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="230">
                  <template #default="scope">
                    <div class="row-actions">
                      <el-button size="small" @click="moveMergeItemUp(scope.$index)" :disabled="scope.$index === 0">上移</el-button>
                      <el-button size="small" @click="moveMergeItemDown(scope.$index)" :disabled="scope.$index === mergeItems.length - 1">下移</el-button>
                      <el-button type="danger" size="small" @click="removeMergeItem(scope.$index)">移除</el-button>
                    </div>
                  </template>
                </el-table-column>
              </el-table>

              <div class="inspection-panel" v-if="mergeInspection">
                <el-divider content-position="left">预检查结果</el-divider>
                <div class="summary-row">
                  <div class="summary-item">文件总数：{{ mergeInspection.summary.total_files }}</div>
                  <div class="summary-item">可用文件：{{ mergeInspection.summary.valid_files }}</div>
                  <div class="summary-item">异常文件：{{ mergeInspection.summary.invalid_files }}</div>
                  <div class="summary-item">预计输出页数：{{ mergeInspection.summary.estimated_output_pages }}</div>
                </div>

                <el-table :data="mergeInspection.files" style="width: 100%; margin-top: 12px" max-height="260">
                  <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
                  <el-table-column prop="source_type" label="类型" width="90" />
                  <el-table-column prop="page_count" label="原始页数" width="100" />
                  <el-table-column prop="selected_page_count" label="参与输出页数" width="120" />
                  <el-table-column label="状态" width="100">
                    <template #default="scope">
                      <el-tag :type="scope.row.valid ? 'success' : 'danger'">
                        {{ scope.row.valid ? '可用' : '异常' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="message" label="说明" min-width="220" show-overflow-tooltip />
                </el-table>
              </div>
            </template>

            <template v-else>
              <div class="smart-guide-grid">
                <div class="guide-card">
                  <div class="guide-title">场景 1：按子目录批量生成</div>
                  <div class="guide-desc">选择一个总目录，系统会把每个子目录当成一个输出 PDF，子目录里的 PDF/图片按文件名顺序自动合并。</div>
                </div>
                <div class="guide-card">
                  <div class="guide-title">场景 2：按首页文件关键字关联</div>
                  <div class="guide-desc">先从“首页目录”取每个文件作为封面，再按文件名关键字去“匹配目录”中查找关联文件，并自动拼接到封面后面。</div>
                </div>
              </div>

              <div class="settings smart-settings">
                <el-divider content-position="left">智能合并配置</el-divider>
                <el-form label-width="150px">
                  <el-form-item label="合并场景">
                    <el-radio-group v-model="smartMergeMode" @change="resetSmartMergeState">
                      <el-radio value="subfolders">按子目录生成 PDF</el-radio>
                      <el-radio value="keyword_match">按首页关键字关联合并</el-radio>
                    </el-radio-group>
                  </el-form-item>

                  <template v-if="smartMergeMode === 'subfolders'">
                    <el-form-item label="来源根目录">
                      <div class="path-picker">
                        <el-button type="primary" plain @click="selectSmartRootDir">选择目录</el-button>
                        <el-input :model-value="smartMergeRootDir" placeholder="选择后将按每个子目录生成一个 PDF" readonly />
                        <el-button @click="clearSmartRootDir" :disabled="!smartMergeRootDir">清空</el-button>
                      </div>
                      <div class="tip">适合“客户A/客户B/客户C”这种目录结构。根目录下的直属子目录会各生成一个 PDF。</div>
                    </el-form-item>
                    <el-form-item label="读取子目录层级">
                      <el-switch v-model="smartMergeRecursive" active-text="递归读取" inactive-text="只读当前层" @change="resetSmartMergeState" />
                      <div class="tip">开启后，会把每个子目录中的更深层子文件夹也一起扫描并参与合并。</div>
                    </el-form-item>
                  </template>

                  <template v-else>
                    <el-form-item label="首页来源目录">
                      <div class="path-picker">
                        <el-button type="primary" plain @click="selectSmartCoverDir">选择目录</el-button>
                        <el-input :model-value="smartMergeCoverDir" placeholder="每个文件都会作为一个输出 PDF 的首页" readonly />
                        <el-button @click="clearSmartCoverDir" :disabled="!smartMergeCoverDir">清空</el-button>
                      </div>
                    </el-form-item>
                    <el-form-item label="匹配来源目录">
                      <div class="path-picker">
                        <el-button type="primary" plain @click="selectSmartMatchDir">选择目录</el-button>
                        <el-input :model-value="smartMergeMatchDir" placeholder="按首页文件名关键字在这里查找关联文件" readonly />
                        <el-button @click="clearSmartMatchDir" :disabled="!smartMergeMatchDir">清空</el-button>
                      </div>
                    </el-form-item>
                    <el-form-item label="关键字匹配方式">
                      <el-select v-model="smartMergeMatchType" style="width: 260px" @change="resetSmartMergeState">
                        <el-option label="包含关键字" value="contains" />
                        <el-option label="完全相同" value="exact" />
                        <el-option label="关键字开头匹配" value="starts_with" />
                      </el-select>
                      <div class="tip">例如首页文件名是“项目A”，选择“包含关键字”后，会匹配名称中带“项目A”的文件。</div>
                    </el-form-item>
                    <el-form-item label="首页目录层级">
                      <el-switch v-model="smartMergeCoverRecursive" active-text="递归读取" inactive-text="只读当前层" @change="resetSmartMergeState" />
                    </el-form-item>
                    <el-form-item label="匹配目录层级">
                      <el-switch v-model="smartMergeMatchRecursive" active-text="递归读取" inactive-text="只读当前层" @change="resetSmartMergeState" />
                    </el-form-item>
                    <el-form-item label="匹配细节">
                      <div class="toggle-group">
                        <el-switch v-model="smartMergeIgnoreCase" active-text="忽略大小写" inactive-text="区分大小写" @change="resetSmartMergeState" />
                        <el-switch
                          v-model="smartMergeIncludeCoverWhenNoMatch"
                          active-text="无匹配时仍生成封面 PDF"
                          inactive-text="无匹配时跳过该组"
                          @change="resetSmartMergeState"
                        />
                      </div>
                    </el-form-item>
                  </template>
                </el-form>
              </div>

              <div class="action-bar">
                <el-button type="primary" @click="inspectSmartMerge" :loading="isInspectingSmartMerge">预检查智能合并</el-button>
                <el-button type="success" @click="startSmartMerge" :loading="isSmartMerging">开始生成并选择输出目录</el-button>
              </div>

              <div class="inspection-panel" v-if="smartMergeInspection">
                <el-divider content-position="left">预检查结果</el-divider>
                <div class="summary-row">
                  <div class="summary-item">识别分组：{{ smartMergeInspection.summary.total_groups }}</div>
                  <div class="summary-item">可执行分组：{{ smartMergeInspection.summary.valid_groups }}</div>
                  <div class="summary-item">异常分组：{{ smartMergeInspection.summary.invalid_groups }}</div>
                  <div class="summary-item">源文件总数：{{ smartMergeInspection.summary.total_source_files }}</div>
                  <div class="summary-item">预计输出页数：{{ smartMergeInspection.summary.estimated_output_pages }}</div>
                </div>

                <el-table :data="smartMergeInspection.groups" style="width: 100%; margin-top: 12px" max-height="320">
                  <el-table-column type="expand">
                    <template #default="scope">
                      <el-table :data="scope.row.files" size="small" style="width: 100%">
                        <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
                        <el-table-column prop="source_type" label="类型" width="90" />
                        <el-table-column prop="selected_page_count" label="参与页数" width="100" />
                        <el-table-column label="状态" width="90">
                          <template #default="fileScope">
                            <el-tag :type="fileScope.row.valid ? 'success' : 'danger'">
                              {{ fileScope.row.valid ? '可用' : '异常' }}
                            </el-tag>
                          </template>
                        </el-table-column>
                        <el-table-column prop="message" label="说明" min-width="220" show-overflow-tooltip />
                      </el-table>
                    </template>
                  </el-table-column>
                  <el-table-column prop="group_name" label="输出分组" min-width="180" show-overflow-tooltip />
                  <el-table-column prop="keyword" label="关键字" min-width="120" show-overflow-tooltip />
                  <el-table-column prop="source_file_count" label="源文件数" width="100" />
                  <el-table-column prop="matched_file_count" label="匹配数" width="100" />
                  <el-table-column prop="estimated_output_pages" label="预计页数" width="100" />
                  <el-table-column label="状态" width="100">
                    <template #default="scope">
                      <el-tag :type="scope.row.valid ? 'success' : 'danger'">
                        {{ scope.row.valid ? '可执行' : '异常' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="message" label="说明" min-width="240" show-overflow-tooltip />
                </el-table>
              </div>
            </template>

            <div class="settings" v-if="mergeMode === 'manual' ? mergeItems.length > 0 : true">
              <el-divider content-position="left">合成设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="图片页面尺寸">
                  <el-radio-group v-model="mergePageSizeMode">
                    <el-radio value="a4">A4</el-radio>
                    <el-radio value="letter">Letter</el-radio>
                    <el-radio value="original">按图片原尺寸</el-radio>
                    <el-radio value="first_pdf">跟随首个 PDF 页尺寸</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="图片页面方向">
                  <el-radio-group v-model="mergeOrientation">
                    <el-radio value="portrait">纵向</el-radio>
                    <el-radio value="landscape">横向</el-radio>
                    <el-radio value="auto">自动</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="图片适配模式">
                  <el-radio-group v-model="mergeFitMode">
                    <el-radio value="contain">完整显示</el-radio>
                    <el-radio value="fill">铺满页面</el-radio>
                    <el-radio value="stretch">拉伸填充</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="图片边距">
                  <el-input-number v-model="mergeImageMargin" :min="0" :max="200" />
                  <div class="tip">当源文件为图片时生效，单位为 PDF 点。</div>
                </el-form-item>
                <el-form-item label="背景颜色">
                  <el-input v-model="mergeBackgroundColor" placeholder="#FFFFFF" style="width: 180px" />
                  <div class="tip">用于图片转 PDF 页面背景色。</div>
                </el-form-item>
                <el-form-item label="保存冲突策略">
                  <el-select v-model="mergeExistStrategy" style="width: 220px;">
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="跳过保存" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="tip" v-if="mergeMode === 'smart'">智能合并也会使用这里的图片转 PDF 参数和同名文件处理策略。</div>

              <div class="submit-bar" v-if="mergeMode === 'manual'">
                <el-button type="success" size="large" @click="startMerge" :loading="isMerging">开始合成并选择保存位置</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="mergeMode === 'manual' && mergeResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="mergeResult.success ? '合成完成' : '合成失败'" :type="mergeResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ mergeResult.message }}</div>
                  <div class="summary-row" v-if="mergeResult.success">
                    <div class="summary-item">输出页数：{{ mergeResult.created_pages || 0 }}</div>
                    <div class="summary-item">输出文件：{{ mergeResult.save_path || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="mergeResult.save_path">
                    <el-button plain @click="openPath(mergeResult.save_path)">打开输出文件</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="mergeResult.skipped_sources?.length" :data="mergeResult.skipped_sources" style="width: 100%; margin-top: 12px" max-height="220">
                <el-table-column prop="name" label="跳过文件" min-width="180" show-overflow-tooltip />
                <el-table-column prop="reason" label="原因" min-width="260" show-overflow-tooltip />
              </el-table>
            </div>

            <div class="result-panel" v-if="mergeMode === 'smart' && smartMergeResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="smartMergeResult.success ? '智能合并完成' : '智能合并失败'" :type="smartMergeResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ smartMergeResult.message }}</div>
                  <div class="summary-row" v-if="smartMergeResult.success">
                    <div class="summary-item">生成 PDF：{{ smartMergeResult.created_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ smartMergeResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="smartMergeResult.output_dir">
                    <el-button plain @click="openPath(smartMergeResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="smartMergeResult.created_files?.length" :data="smartMergeResult.created_files" style="width: 100%; margin-top: 12px" max-height="240">
                <el-table-column prop="group_name" label="输出分组" min-width="180" show-overflow-tooltip />
                <el-table-column prop="keyword" label="关键字" min-width="120" show-overflow-tooltip />
                <el-table-column prop="source_file_count" label="源文件数" width="100" />
                <el-table-column prop="created_pages" label="输出页数" width="100" />
                <el-table-column prop="save_path" label="保存路径" min-width="280" show-overflow-tooltip />
              </el-table>

              <el-table v-if="smartMergeResult.skipped_groups?.length" :data="smartMergeResult.skipped_groups" style="width: 100%; margin-top: 12px" max-height="220">
                <el-table-column prop="group_name" label="跳过分组" min-width="180" show-overflow-tooltip />
                <el-table-column prop="reason" label="原因" min-width="260" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="PDF 拆分" name="split">
          <div class="tool-section">
            <el-alert title="支持按固定页数、自定义范围、奇偶页、单页四种方式拆分，并统一支持命名模板、子目录和同名策略。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectSplitFile">选择 PDF</el-button>
              <el-button :disabled="!splitFilePath" @click="inspectSplitPdf" :loading="isInspectingSplit">读取 PDF 信息</el-button>
              <span class="file-info" v-if="splitFilePath">已选择: {{ splitFileName }}</span>
            </div>

            <div class="pdf-info" v-if="splitPdfInfo">
              <el-divider content-position="left">PDF 信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">总页数</span>
                  <span class="info-value">{{ splitPdfInfo.page_count }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">文件大小</span>
                  <span class="info-value">{{ formatFileSize(splitPdfInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">加密状态</span>
                  <span class="info-value">{{ splitPdfInfo.is_encrypted ? '已加密' : '未加密' }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="splitFilePath">
              <el-divider content-position="left">拆分设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="PDF 打开密码">
                  <el-input v-model="splitPassword" type="password" show-password clearable placeholder="加密 PDF 可填写" />
                </el-form-item>
                <el-form-item label="拆分前页码范围">
                  <el-input v-model="splitPageRange" placeholder="留空为全部，如 1-20" clearable />
                  <div class="tip">先筛选参与拆分的页码，再按下方规则拆分。</div>
                </el-form-item>
                <el-form-item label="拆分方式">
                  <el-radio-group v-model="splitMode">
                    <el-radio value="fixed">按固定页数</el-radio>
                    <el-radio value="ranges">按自定义范围</el-radio>
                    <el-radio value="odd_even">按奇偶页</el-radio>
                    <el-radio value="single">按单页</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="每份页数" v-if="splitMode === 'fixed'">
                  <el-input-number v-model="splitChunkSize" :min="1" :max="500" />
                </el-form-item>
                <el-form-item label="范围配置" v-if="splitMode === 'ranges'">
                  <el-input
                    v-model="splitRangesText"
                    type="textarea"
                    :rows="5"
                    placeholder="每行一个范围，支持 label=1-3 或直接 1-3。示例：&#10;封面=1&#10;正文=2-10&#10;附件=11-15"
                  />
                </el-form-item>
                <el-form-item label="命名模板">
                  <el-input v-model="splitNamingTemplate" placeholder="{pdf_name}_{index}_{range_label}" />
                  <div class="tip">可用变量：{pdf_name}、{index}、{range_label}、{start_page}、{end_page}</div>
                </el-form-item>
                <el-form-item label="创建子文件夹">
                  <el-switch v-model="splitCreateSubfolder" active-text="是" inactive-text="否" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="splitExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过已存在文件" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startSplit" :loading="isSplitting">开始拆分并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="splitResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="splitResult.success ? '拆分完成' : '拆分失败'" :type="splitResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ splitResult.message }}</div>
                  <div class="summary-row" v-if="splitResult.success">
                    <div class="summary-item">生成文件：{{ splitResult.created_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ splitResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="splitResult.output_dir">
                    <el-button plain @click="openPath(splitResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="splitResult.created_files?.length" :data="splitResult.created_files" style="width: 100%; margin-top: 12px" max-height="240">
                <el-table-column prop="label" label="拆分项" min-width="160" show-overflow-tooltip />
                <el-table-column prop="page_count" label="页数" width="100" />
                <el-table-column prop="save_path" label="保存路径" min-width="320" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="PDF 水印" name="watermark">
          <div class="tool-section">
            <el-alert title="支持文字水印与图片水印，可单点放置或平铺覆盖，并支持按页码范围处理。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectWatermarkFile">选择 PDF</el-button>
              <el-button :disabled="!watermarkFilePath" @click="inspectWatermarkPdf" :loading="isInspectingWatermark">读取 PDF 信息</el-button>
              <span class="file-info" v-if="watermarkFilePath">已选择: {{ watermarkFileName }}</span>
            </div>

            <div class="pdf-info" v-if="watermarkPdfInfo">
              <el-divider content-position="left">PDF 信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">总页数</span>
                  <span class="info-value">{{ watermarkPdfInfo.page_count }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">文件大小</span>
                  <span class="info-value">{{ formatFileSize(watermarkPdfInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">加密状态</span>
                  <span class="info-value">{{ watermarkPdfInfo.is_encrypted ? '已加密' : '未加密' }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="watermarkFilePath">
              <el-divider content-position="left">水印设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="PDF 打开密码">
                  <el-input v-model="watermarkPassword" type="password" show-password clearable placeholder="加密 PDF 可填写" />
                </el-form-item>
                <el-form-item label="页码范围">
                  <el-input v-model="watermarkPageRange" placeholder="留空为全部，如 1-3,5" clearable />
                </el-form-item>
                <el-form-item label="水印类型">
                  <el-radio-group v-model="watermarkType">
                    <el-radio value="text">文字水印</el-radio>
                    <el-radio value="image">图片水印</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="文字内容" v-if="watermarkType === 'text'">
                  <el-input v-model="watermarkText" placeholder="如：内部资料，请勿外传" clearable />
                </el-form-item>
                <el-form-item label="图片文件" v-if="watermarkType === 'image'">
                  <div class="inline-actions">
                    <el-button @click="selectWatermarkImage">选择图片</el-button>
                    <span class="file-info" v-if="watermarkImagePath">{{ watermarkImageName }}</span>
                  </div>
                </el-form-item>
                <el-form-item label="布局模式">
                  <el-radio-group v-model="watermarkMode">
                    <el-radio value="single">单点放置</el-radio>
                    <el-radio value="tiled">平铺</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="位置" v-if="watermarkMode === 'single'">
                  <el-select v-model="watermarkPosition" style="width: 220px;">
                    <el-option label="居中" value="center" />
                    <el-option label="左上" value="top_left" />
                    <el-option label="上中" value="top_center" />
                    <el-option label="右上" value="top_right" />
                    <el-option label="左中" value="center_left" />
                    <el-option label="右中" value="center_right" />
                    <el-option label="左下" value="bottom_left" />
                    <el-option label="下中" value="bottom_center" />
                    <el-option label="右下" value="bottom_right" />
                  </el-select>
                </el-form-item>
                <el-form-item label="文字字号" v-if="watermarkType === 'text'">
                  <el-input-number v-model="watermarkFontSize" :min="8" :max="120" />
                </el-form-item>
                <el-form-item label="文字颜色" v-if="watermarkType === 'text'">
                  <el-input v-model="watermarkTextColor" placeholder="#999999" style="width: 180px" />
                </el-form-item>
                <el-form-item label="旋转角度" v-if="watermarkType === 'text'">
                  <el-input-number v-model="watermarkRotation" :step="15" :min="-180" :max="180" style="width: 180px" />
                  <div class="tip">点击上下按钮每次调整 15°，也可以直接输入任意角度。</div>
                </el-form-item>
                <el-form-item label="图片缩放比例" v-if="watermarkType === 'image'">
                  <el-slider v-model="watermarkScalePercent" :min="5" :max="80" :step="5" show-input />
                </el-form-item>
                <el-form-item label="页面边距">
                  <el-input-number v-model="watermarkMargin" :min="0" :max="200" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="watermarkExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过保存" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startWatermark" :loading="isApplyingWatermark">开始添加水印并另存为</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="watermarkResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="watermarkResult.success ? '处理完成' : '处理失败'" :type="watermarkResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ watermarkResult.message }}</div>
                  <div class="summary-row" v-if="watermarkResult.success">
                    <div class="summary-item">处理页数：{{ watermarkResult.processed_pages?.length || 0 }}</div>
                    <div class="summary-item">输出文件：{{ watermarkResult.save_path || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="watermarkResult.save_path">
                    <el-button plain @click="openPath(watermarkResult.save_path)">打开输出文件</el-button>
                  </div>
                </template>
              </el-alert>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="PDF 压缩" name="compress">
          <div class="tool-section">
            <el-alert title="提供平衡压缩、高压缩和无损整理三种档位，适合邮件发送、归档上传和内部流转。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectCompressFile">选择 PDF</el-button>
              <el-button :disabled="!compressFilePath" @click="inspectCompressPdf" :loading="isInspectingCompress">读取 PDF 信息</el-button>
              <span class="file-info" v-if="compressFilePath">已选择: {{ compressFileName }}</span>
            </div>

            <div class="pdf-info" v-if="compressPdfInfo">
              <el-divider content-position="left">PDF 信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">总页数</span>
                  <span class="info-value">{{ compressPdfInfo.page_count }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">原始大小</span>
                  <span class="info-value">{{ formatFileSize(compressPdfInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">加密状态</span>
                  <span class="info-value">{{ compressPdfInfo.is_encrypted ? '已加密' : '未加密' }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="compressFilePath">
              <el-divider content-position="left">压缩设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="PDF 打开密码">
                  <el-input v-model="compressPassword" type="password" show-password clearable placeholder="加密 PDF 可填写" />
                </el-form-item>
                <el-form-item label="压缩档位">
                  <el-radio-group v-model="compressProfile">
                    <el-radio value="balanced">平衡压缩</el-radio>
                    <el-radio value="strong">高压缩</el-radio>
                    <el-radio value="lossless">无损整理</el-radio>
                  </el-radio-group>
                  <div class="tip">平衡压缩适合大多数业务文件，高压缩更偏向减小体积，无损整理适合尽量保留原始质量。</div>
                </el-form-item>
                <el-form-item label="线性化优化">
                  <el-switch v-model="compressLinearize" active-text="开启" inactive-text="关闭" />
                  <div class="tip">开启后更适合网页预览和边下边看。</div>
                </el-form-item>
                <el-form-item label="保留元数据">
                  <el-switch v-model="compressPreserveMetadata" active-text="保留" inactive-text="移除" />
                </el-form-item>
                <el-form-item label="字体子集化">
                  <el-switch v-model="compressSubsetFonts" active-text="开启" inactive-text="关闭" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="compressExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过保存" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startCompress" :loading="isCompressing">开始压缩并另存为</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="compressResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="compressResult.success ? '压缩完成' : '压缩失败'" :type="compressResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ compressResult.message }}</div>
                  <div class="summary-row" v-if="compressResult.success">
                    <div class="summary-item">原始大小：{{ formatFileSize(compressResult.original_size) }}</div>
                    <div class="summary-item">压缩后：{{ formatFileSize(compressResult.compressed_size) }}</div>
                    <div class="summary-item">节省体积：{{ formatFileSize(compressResult.saved_bytes) }}</div>
                    <div class="summary-item">压缩比例：{{ compressResult.reduced_percent || 0 }}%</div>
                  </div>
                  <div class="result-actions" v-if="compressResult.save_path">
                    <el-button plain @click="openPath(compressResult.save_path)">打开输出文件</el-button>
                  </div>
                </template>
              </el-alert>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="设置/移除打开密码" name="security">
          <div class="tool-section">
            <el-alert title="支持为 PDF 设置打开密码，或移除已有的打开密码，适合资料保护、对外交付和内部文档流转。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectSecurityFile">选择 PDF</el-button>
              <el-button :disabled="!securityFilePath" @click="inspectSecurityPdf" :loading="isInspectingSecurity">读取 PDF 信息</el-button>
              <span class="file-info" v-if="securityFilePath">已选择: {{ securityFileName }}</span>
            </div>

            <div class="pdf-info" v-if="securityPdfInfo">
              <el-divider content-position="left">PDF 信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">总页数</span>
                  <span class="info-value">{{ securityPdfInfo.page_count }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">文件大小</span>
                  <span class="info-value">{{ formatFileSize(securityPdfInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">加密状态</span>
                  <span class="info-value">{{ securityPdfInfo.is_encrypted ? '已加密' : '未加密' }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="securityFilePath">
              <el-divider content-position="left">安全设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="处理模式">
                  <el-radio-group v-model="securityMode">
                    <el-radio value="encrypt">设置打开密码</el-radio>
                    <el-radio value="decrypt">移除打开密码</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="源文件打开密码">
                  <el-input
                    v-model="securityOpenPassword"
                    type="password"
                    show-password
                    clearable
                    placeholder="源文件本身已加密时需要填写"
                  />
                  <div class="tip">加密已有文件或执行解密时，如果原文件有打开密码，需要先填写这里。</div>
                </el-form-item>
                <template v-if="securityMode === 'encrypt'">
                  <el-form-item label="打开密码">
                    <el-input
                      v-model="securityUserPassword"
                      type="password"
                      show-password
                      clearable
                      placeholder="用户打开 PDF 时需要输入的密码"
                    />
                    <div class="tip">设置后，打开输出 PDF 时需要先输入这个密码。</div>
                  </el-form-item>
                  <el-form-item label="加密级别">
                    <el-radio-group v-model="securityEncryptionLevel">
                      <el-radio value="aes256">AES-256</el-radio>
                      <el-radio value="aes128">AES-128</el-radio>
                    </el-radio-group>
                  </el-form-item>
                </template>
                <el-form-item label="同名文件策略">
                  <el-select v-model="securityExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过保存" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startSecurityProcess" :loading="isProcessingSecurity">
                  {{ securityMode === 'encrypt' ? '开始设置打开密码并另存为' : '开始移除打开密码并另存为' }}
                </el-button>
              </div>
            </div>

            <div class="result-panel" v-if="securityResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="securityResult.success ? '处理完成' : '处理失败'" :type="securityResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ securityResult.message }}</div>
                  <div class="summary-row" v-if="securityResult.success">
                    <div class="summary-item">处理模式：{{ (securityResult.mode || securityMode) === 'encrypt' ? '设置打开密码' : '移除打开密码' }}</div>
                    <div class="summary-item" v-if="securityResult.algorithm">加密级别：{{ String(securityResult.algorithm).toUpperCase() }}</div>
                    <div class="summary-item" v-if="typeof securityResult.was_encrypted === 'boolean'">原文件加密：{{ securityResult.was_encrypted ? '是' : '否' }}</div>
                  </div>
                  <div class="result-actions" v-if="securityResult.save_path">
                    <el-button plain @click="openPath(securityResult.save_path)">打开输出文件</el-button>
                  </div>
                </template>
              </el-alert>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="PDF 转图片" name="to-image">
          <div class="tool-section">
            <el-alert title="支持将 PDF 指定页面批量导出为 PNG 或 JPG，适合销售资料、合同附件、培训内容等场景。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectPdfFile">选择 PDF</el-button>
              <el-button :disabled="!filePath" @click="inspectPdf" :loading="isInspecting">读取 PDF 信息</el-button>
              <span class="file-info" v-if="filePath">已选择: {{ fileName }}</span>
            </div>

            <el-alert
              v-if="inspectMessage"
              :title="inspectMessage"
              :type="inspectSuccess ? 'success' : 'warning'"
              :closable="false"
              class="status-alert"
            />

            <div class="pdf-info" v-if="pdfInfo">
              <el-divider content-position="left">PDF 信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">文件名</span>
                  <span class="info-value">{{ pdfInfo.file_name }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">总页数</span>
                  <span class="info-value">{{ pdfInfo.page_count }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">文件大小</span>
                  <span class="info-value">{{ formatFileSize(pdfInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">加密状态</span>
                  <span class="info-value">{{ pdfInfo.is_encrypted ? '已加密' : '未加密' }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="filePath">
              <el-divider content-position="left">转换设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="PDF 打开密码">
                  <el-input
                    v-model="password"
                    type="password"
                    show-password
                    clearable
                    placeholder="如 PDF 已加密，请输入打开密码"
                  />
                </el-form-item>
                <el-form-item label="页码范围">
                  <el-input v-model="pageRange" placeholder="留空表示全部页面，例如：1-3,5,8" clearable />
                </el-form-item>
                <el-form-item label="输出图片格式">
                  <el-radio-group v-model="imageFormat">
                    <el-radio value="png">PNG</el-radio>
                    <el-radio value="jpg">JPG</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="清晰度 DPI">
                  <el-input-number v-model="dpi" :min="72" :max="600" :step="30" />
                </el-form-item>
                <el-form-item label="JPG 质量" v-if="isJpg">
                  <el-slider v-model="quality" :min="30" :max="100" :step="5" show-input />
                </el-form-item>
                <el-form-item label="颜色模式">
                  <el-radio-group v-model="colorMode">
                    <el-radio value="color">彩色</el-radio>
                    <el-radio value="gray">灰度</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="输出命名规则">
                  <el-input v-model="outputNameTemplate" placeholder="{pdf_name}_page_{page_no}" />
                  <div class="tip">可用变量：{pdf_name}、{page_no}、{page_index}</div>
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
                <el-button type="success" size="large" @click="startConvert" :loading="isConverting">开始转换并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="convertResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="convertResult.success ? '转换完成' : '转换失败'" :type="convertResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ convertResult.message }}</div>
                  <div class="summary-row" v-if="convertResult.success">
                    <div class="summary-item">成功生成：{{ convertResult.created_count || 0 }}</div>
                    <div class="summary-item">跳过页面：{{ convertResult.skipped_count || 0 }}</div>
                    <div class="summary-item">失败页面：{{ convertResult.failed_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ convertResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="convertResult.output_dir">
                    <el-button plain @click="openPath(convertResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table
                v-if="convertResult.failed_pages && convertResult.failed_pages.length > 0"
                :data="convertResult.failed_pages"
                style="width: 100%; margin-top: 12px"
                max-height="240"
              >
                <el-table-column prop="page_no" label="失败页码" width="120" />
                <el-table-column prop="reason" label="失败原因" min-width="260" show-overflow-tooltip />
              </el-table>

              <el-table
                v-if="previewCreatedFiles.length > 0"
                :data="previewCreatedFiles"
                style="width: 100%; margin-top: 12px"
                max-height="240"
              >
                <el-table-column type="index" label="序号" width="70" />
                <el-table-column prop="path" label="已生成文件（前 10 项）" min-width="420" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>

      <div class="roadmap-panel">
        <el-divider content-position="left">后续可扩展能力</el-divider>
        <div class="roadmap-grid">
          <div v-for="item in roadmapItems" :key="item.title" class="roadmap-item">
            <div class="roadmap-title">{{ item.title }}</div>
            <div class="roadmap-desc">{{ item.description }}</div>
          </div>
        </div>
      </div>

      <LeadCaptureCard
        title="想把 PDF 流程做成更完整的业务工具？"
        description="如果你需要把 PDF 合成、拆分、水印、压缩、权限控制和批量处理规则接入到项目交付、合同资料、档案管理或客户服务流程里，可以继续做定制化开发。"
        :scene-tags="['合同资料', '档案管理', '批量盖章', '交付文档处理']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute, useRouter } from 'vue-router'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'

const route = useRoute()
const router = useRouter()

const toolRouteMap = {
  merge: '/pdf/merge',
  split: '/pdf/split',
  watermark: '/pdf/watermark',
  compress: '/pdf/compress',
  security: '/pdf/security',
  'to-image': '/pdf/to-image'
}

const activeTool = computed({
  get() {
    if (route.path === '/pdf/merge') return 'merge'
    if (route.path === '/pdf/split') return 'split'
    if (route.path === '/pdf/watermark') return 'watermark'
    if (route.path === '/pdf/compress') return 'compress'
    if (route.path === '/pdf/security') return 'security'
    return 'to-image'
  },
  set(value) {
    const nextPath = toolRouteMap[value] || '/pdf/to-image'
    if (route.path !== nextPath) {
      router.push(nextPath)
    }
  }
})

const roadmapItems = [
  { title: '页码编排', description: '支持插入页码、重排页面、旋转页面、删除空白页。' },
  { title: 'OCR 识别', description: '为扫描件识别文本，支持后续搜索与导出。' },
  { title: '批量任务', description: '支持一次导入多个 PDF 执行同类操作，适合企业批处理场景。' },
  { title: '电子签章', description: '支持签章图片、签署位置模板和批量盖章流程。' }
]

const watermarkRotationOptions = Array.from({ length: 24 }, (_, index) => index * 15)

const isDesktopEnv = () => {
  return !!(window.pywebview && window.pywebview.api)
}

const getFileName = (path) => {
  return path ? path.split('\\').pop().split('/').pop() : ''
}

const detectSourceType = (path) => {
  const ext = (path.split('.').pop() || '').toLowerCase()
  if (ext === 'pdf') return 'pdf'
  return 'image'
}

const formatFileSize = (size) => {
  const value = Number(size || 0)
  if (value < 1024) return `${value} B`
  if (value < 1024 * 1024) return `${(value / 1024).toFixed(1)} KB`
  if (value < 1024 * 1024 * 1024) return `${(value / 1024 / 1024).toFixed(1)} MB`
  return `${(value / 1024 / 1024 / 1024).toFixed(2)} GB`
}

const openPath = async (path) => {
  if (!path) return
  if (!isDesktopEnv()) {
    ElMessage.warning('请在桌面客户端环境中运行以打开文件位置')
    return
  }
  const result = await window.pywebview.api.pdf.open_in_explorer(path)
  if (result?.success) {
    ElMessage.success(result.message || '已打开目标位置')
  } else {
    ElMessage.error(result?.message || '打开失败')
  }
}

const ensureDesktopEnv = () => {
  if (!isDesktopEnv()) {
    ElMessage.warning('请在桌面客户端环境中运行此功能')
    return false
  }
  return true
}

const selectDirectory = async () => {
  if (!ensureDesktopEnv()) return ''
  if (window.pywebview.api.pdf.select_directory) {
    return (await window.pywebview.api.pdf.select_directory()) || ''
  }
  return (await window.pywebview.api.pdf.select_output_directory()) || ''
}

const cloneMergeItemsPayload = () => {
  return mergeItems.value.map(item => ({
    path: item.path,
    page_range: item.pageRange || '',
    password: item.password || ''
  }))
}

const mergeItems = ref([])
const mergeInspection = ref(null)
const mergeResult = ref(null)
const mergeMode = ref('manual')
const isInspectingMerge = ref(false)
const isMerging = ref(false)
const mergePageSizeMode = ref('a4')
const mergeOrientation = ref('portrait')
const mergeFitMode = ref('contain')
const mergeImageMargin = ref(20)
const mergeBackgroundColor = ref('#FFFFFF')
const mergeExistStrategy = ref('overwrite')
const smartMergeMode = ref('subfolders')
const smartMergeRootDir = ref('')
const smartMergeRecursive = ref(true)
const smartMergeCoverDir = ref('')
const smartMergeMatchDir = ref('')
const smartMergeCoverRecursive = ref(false)
const smartMergeMatchRecursive = ref(true)
const smartMergeMatchType = ref('contains')
const smartMergeIgnoreCase = ref(true)
const smartMergeIncludeCoverWhenNoMatch = ref(true)
const smartMergeInspection = ref(null)
const smartMergeResult = ref(null)
const isInspectingSmartMerge = ref(false)
const isSmartMerging = ref(false)

const resetSmartMergeState = () => {
  smartMergeInspection.value = null
  smartMergeResult.value = null
}

const handleMergeModeChange = () => {
  mergeResult.value = null
  mergeInspection.value = null
  resetSmartMergeState()
}

const buildSmartMergeConfig = () => {
  if (smartMergeMode.value === 'subfolders') {
    return {
      mode: 'subfolders',
      root_dir: smartMergeRootDir.value,
      recursive: smartMergeRecursive.value
    }
  }

  return {
    mode: 'keyword_match',
    cover_dir: smartMergeCoverDir.value,
    match_dir: smartMergeMatchDir.value,
    cover_recursive: smartMergeCoverRecursive.value,
    match_recursive: smartMergeMatchRecursive.value,
    match_type: smartMergeMatchType.value,
    ignore_case: smartMergeIgnoreCase.value,
    include_cover_when_no_match: smartMergeIncludeCoverWhenNoMatch.value
  }
}

const ensureSmartMergeConfig = () => {
  if (smartMergeMode.value === 'subfolders' && !smartMergeRootDir.value) {
    ElMessage.warning('请先选择来源根目录')
    return false
  }
  if (smartMergeMode.value === 'keyword_match' && !smartMergeCoverDir.value) {
    ElMessage.warning('请先选择首页来源目录')
    return false
  }
  if (smartMergeMode.value === 'keyword_match' && !smartMergeMatchDir.value) {
    ElMessage.warning('请先选择匹配来源目录')
    return false
  }
  return true
}

const selectSmartRootDir = async () => {
  const selected = await selectDirectory()
  if (selected) {
    smartMergeRootDir.value = selected
    resetSmartMergeState()
  }
}

const selectSmartCoverDir = async () => {
  const selected = await selectDirectory()
  if (selected) {
    smartMergeCoverDir.value = selected
    resetSmartMergeState()
  }
}

const selectSmartMatchDir = async () => {
  const selected = await selectDirectory()
  if (selected) {
    smartMergeMatchDir.value = selected
    resetSmartMergeState()
  }
}

const clearSmartRootDir = () => {
  smartMergeRootDir.value = ''
  resetSmartMergeState()
}

const clearSmartCoverDir = () => {
  smartMergeCoverDir.value = ''
  resetSmartMergeState()
}

const clearSmartMatchDir = () => {
  smartMergeMatchDir.value = ''
  resetSmartMergeState()
}

const selectMergeFiles = async () => {
  if (!ensureDesktopEnv()) return
  const files = await window.pywebview.api.pdf.select_pdf_or_image_files()
  if (files && files.length > 0) {
    mergeResult.value = null
    mergeInspection.value = null
    files.forEach(path => {
      if (!mergeItems.value.some(item => item.path === path)) {
        mergeItems.value.push({
          path,
          name: getFileName(path),
          sourceType: detectSourceType(path),
          pageRange: '',
          password: ''
        })
      }
    })
  }
}

const removeMergeItem = (index) => {
  mergeItems.value.splice(index, 1)
  mergeInspection.value = null
  mergeResult.value = null
}

const moveMergeItemUp = (index) => {
  if (index <= 0) return
  const temp = mergeItems.value[index - 1]
  mergeItems.value[index - 1] = mergeItems.value[index]
  mergeItems.value[index] = temp
  mergeInspection.value = null
}

const moveMergeItemDown = (index) => {
  if (index >= mergeItems.value.length - 1) return
  const temp = mergeItems.value[index + 1]
  mergeItems.value[index + 1] = mergeItems.value[index]
  mergeItems.value[index] = temp
  mergeInspection.value = null
}

const inspectMergeSources = async (showSuccessMessage = true) => {
  if (mergeItems.value.length === 0) {
    ElMessage.warning('请先选择待合成文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingMerge.value = true
    const result = await window.pywebview.api.pdf.inspect_merge_sources(cloneMergeItemsPayload())
    if (result.success) {
      mergeInspection.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || '检查完成')
      }
    } else {
      ElMessage.error(result.message || '检查失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingMerge.value = false
  }
}

const startMerge = async () => {
  if (mergeItems.value.length === 0) {
    ElMessage.warning('请先选择待合成文件')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isMerging.value = true
    const savePath = await window.pywebview.api.pdf.select_save_pdf_path('PDF合成结果.pdf')
    if (!savePath) {
      isMerging.value = false
      return
    }

    const result = await window.pywebview.api.pdf.merge_to_pdf(cloneMergeItemsPayload(), savePath, {
      image_page_size: mergePageSizeMode.value,
      page_orientation: mergeOrientation.value,
      image_fit_mode: mergeFitMode.value,
      image_margin: mergeImageMargin.value,
      background_color: mergeBackgroundColor.value,
      exist_strategy: mergeExistStrategy.value
    })
    mergeResult.value = result
    if (result.success) {
      ElMessage.success(result.message || 'PDF 合成完成')
    } else {
      ElMessage.error(result.message || 'PDF 合成失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isMerging.value = false
  }
}

const inspectSmartMerge = async (showSuccessMessage = true) => {
  if (!ensureSmartMergeConfig()) return null
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingSmartMerge.value = true
    const result = await window.pywebview.api.pdf.inspect_smart_merge(buildSmartMergeConfig())
    if (result.success) {
      smartMergeInspection.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || '智能合并预检查完成')
      }
    } else {
      smartMergeInspection.value = null
      ElMessage.error(result.message || '智能合并预检查失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingSmartMerge.value = false
  }
}

const startSmartMerge = async () => {
  if (!ensureSmartMergeConfig()) return
  if (!ensureDesktopEnv()) return

  const inspection = await inspectSmartMerge(false)
  if (!inspection?.success) {
    return
  }
  if ((inspection.summary?.valid_groups || 0) <= 0) {
    ElMessage.warning('当前没有可执行分组，请先根据预检查结果调整配置')
    return
  }

  try {
    isSmartMerging.value = true
    const outputDir = await selectDirectory()
    if (!outputDir) {
      isSmartMerging.value = false
      return
    }

    const result = await window.pywebview.api.pdf.smart_merge_pdfs(buildSmartMergeConfig(), outputDir, {
      image_page_size: mergePageSizeMode.value,
      page_orientation: mergeOrientation.value,
      image_fit_mode: mergeFitMode.value,
      image_margin: mergeImageMargin.value,
      background_color: mergeBackgroundColor.value,
      exist_strategy: mergeExistStrategy.value
    })
    smartMergeResult.value = result
    if (result.success) {
      ElMessage.success(result.message || '智能合并完成')
    } else {
      ElMessage.error(result.message || '智能合并失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isSmartMerging.value = false
  }
}

const splitFilePath = ref('')
const splitFileName = ref('')
const splitPassword = ref('')
const splitPageRange = ref('')
const splitMode = ref('fixed')
const splitChunkSize = ref(1)
const splitRangesText = ref('')
const splitNamingTemplate = ref('{pdf_name}_{index}_{range_label}')
const splitCreateSubfolder = ref(true)
const splitExistStrategy = ref('rename')
const splitPdfInfo = ref(null)
const splitResult = ref(null)
const isInspectingSplit = ref(false)
const isSplitting = ref(false)

const selectSplitFile = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.pdf.select_pdf_file()
  if (file) {
    splitFilePath.value = file
    splitFileName.value = getFileName(file)
    splitPassword.value = ''
    splitPageRange.value = ''
    splitMode.value = 'fixed'
    splitChunkSize.value = 1
    splitRangesText.value = ''
    splitNamingTemplate.value = '{pdf_name}_{index}_{range_label}'
    splitCreateSubfolder.value = true
    splitExistStrategy.value = 'rename'
    splitResult.value = null
    splitPdfInfo.value = null
    await inspectSplitPdf(false)
  }
}

const inspectSplitPdf = async (showSuccessMessage = true) => {
  if (!splitFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingSplit.value = true
    const result = await window.pywebview.api.pdf.inspect_pdf(splitFilePath.value, splitPassword.value)
    if (result.success) {
      splitPdfInfo.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || 'PDF 信息读取成功')
      }
    } else {
      splitPdfInfo.value = null
      ElMessage.error(result.message || '读取 PDF 信息失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingSplit.value = false
  }
}

const startSplit = async () => {
  if (!splitFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return
  }
  if (splitMode.value === 'fixed' && splitChunkSize.value < 1) {
    ElMessage.warning('每份页数必须大于等于 1')
    return
  }
  if (splitMode.value === 'ranges' && !splitRangesText.value.trim()) {
    ElMessage.warning('请填写自定义页码范围')
    return
  }
  if (!splitNamingTemplate.value.trim()) {
    ElMessage.warning('请输入命名模板')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isSplitting.value = true
    const outputDir = await window.pywebview.api.pdf.select_output_directory()
    if (!outputDir) {
      isSplitting.value = false
      return
    }

    const result = await window.pywebview.api.pdf.split_pdf(splitFilePath.value, outputDir, {
      password: splitPassword.value,
      page_range: splitPageRange.value,
      split_mode: splitMode.value,
      chunk_size: splitChunkSize.value,
      ranges_text: splitRangesText.value,
      naming_template: splitNamingTemplate.value.trim(),
      create_subfolder: splitCreateSubfolder.value,
      exist_strategy: splitExistStrategy.value
    })
    splitResult.value = result
    if (result.success) {
      ElMessage.success(result.message || 'PDF 拆分完成')
    } else {
      ElMessage.error(result.message || 'PDF 拆分失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isSplitting.value = false
  }
}

const watermarkFilePath = ref('')
const watermarkFileName = ref('')
const watermarkPassword = ref('')
const watermarkPageRange = ref('')
const watermarkType = ref('text')
const watermarkText = ref('内部资料')
const watermarkImagePath = ref('')
const watermarkImageName = ref('')
const watermarkMode = ref('single')
const watermarkPosition = ref('center')
const watermarkFontSize = ref(36)
const watermarkTextColor = ref('#999999')
const watermarkRotation = ref(0)
const watermarkScalePercent = ref(25)
const watermarkMargin = ref(20)
const watermarkExistStrategy = ref('rename')
const watermarkPdfInfo = ref(null)
const watermarkResult = ref(null)
const isInspectingWatermark = ref(false)
const isApplyingWatermark = ref(false)

const selectWatermarkFile = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.pdf.select_pdf_file()
  if (file) {
    watermarkFilePath.value = file
    watermarkFileName.value = getFileName(file)
    watermarkPassword.value = ''
    watermarkPageRange.value = ''
    watermarkType.value = 'text'
    watermarkText.value = '内部资料'
    watermarkImagePath.value = ''
    watermarkImageName.value = ''
    watermarkMode.value = 'single'
    watermarkPosition.value = 'center'
    watermarkFontSize.value = 36
    watermarkTextColor.value = '#999999'
    watermarkRotation.value = 0
    watermarkScalePercent.value = 25
    watermarkMargin.value = 20
    watermarkExistStrategy.value = 'rename'
    watermarkPdfInfo.value = null
    watermarkResult.value = null
    await inspectWatermarkPdf(false)
  }
}

const selectWatermarkImage = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.pdf.select_image_file()
  if (file) {
    watermarkImagePath.value = file
    watermarkImageName.value = getFileName(file)
  }
}

const inspectWatermarkPdf = async (showSuccessMessage = true) => {
  if (!watermarkFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingWatermark.value = true
    const result = await window.pywebview.api.pdf.inspect_pdf(watermarkFilePath.value, watermarkPassword.value)
    if (result.success) {
      watermarkPdfInfo.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || 'PDF 信息读取成功')
      }
    } else {
      watermarkPdfInfo.value = null
      ElMessage.error(result.message || '读取 PDF 信息失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingWatermark.value = false
  }
}

const startWatermark = async () => {
  if (!watermarkFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return
  }
  if (watermarkType.value === 'text' && !watermarkText.value.trim()) {
    ElMessage.warning('请输入文字水印内容')
    return
  }
  if (watermarkType.value === 'image' && !watermarkImagePath.value) {
    ElMessage.warning('请选择图片水印文件')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isApplyingWatermark.value = true
    const savePath = await window.pywebview.api.pdf.select_save_pdf_path('PDF水印结果.pdf')
    if (!savePath) {
      isApplyingWatermark.value = false
      return
    }

    const result = await window.pywebview.api.pdf.add_watermark(watermarkFilePath.value, savePath, {
      password: watermarkPassword.value,
      page_range: watermarkPageRange.value,
      watermark_type: watermarkType.value,
      text: watermarkText.value.trim(),
      image_path: watermarkImagePath.value,
      mode: watermarkMode.value,
      position: watermarkPosition.value,
      font_size: watermarkFontSize.value,
      text_color: watermarkTextColor.value,
      rotation: watermarkRotation.value,
      scale_percent: watermarkScalePercent.value,
      margin: watermarkMargin.value,
      exist_strategy: watermarkExistStrategy.value
    })
    watermarkResult.value = result
    if (result.success) {
      ElMessage.success(result.message || 'PDF 水印处理完成')
    } else {
      ElMessage.error(result.message || 'PDF 水印处理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isApplyingWatermark.value = false
  }
}

const compressFilePath = ref('')
const compressFileName = ref('')
const compressPassword = ref('')
const compressProfile = ref('balanced')
const compressLinearize = ref(true)
const compressPreserveMetadata = ref(true)
const compressSubsetFonts = ref(true)
const compressExistStrategy = ref('rename')
const compressPdfInfo = ref(null)
const compressResult = ref(null)
const isInspectingCompress = ref(false)
const isCompressing = ref(false)

const selectCompressFile = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.pdf.select_pdf_file()
  if (file) {
    compressFilePath.value = file
    compressFileName.value = getFileName(file)
    compressPassword.value = ''
    compressProfile.value = 'balanced'
    compressLinearize.value = true
    compressPreserveMetadata.value = true
    compressSubsetFonts.value = true
    compressExistStrategy.value = 'rename'
    compressPdfInfo.value = null
    compressResult.value = null
    await inspectCompressPdf(false)
  }
}

const inspectCompressPdf = async (showSuccessMessage = true) => {
  if (!compressFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingCompress.value = true
    const result = await window.pywebview.api.pdf.inspect_pdf(compressFilePath.value, compressPassword.value)
    if (result.success) {
      compressPdfInfo.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || 'PDF 信息读取成功')
      }
    } else {
      compressPdfInfo.value = null
      ElMessage.error(result.message || '读取 PDF 信息失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingCompress.value = false
  }
}

const startCompress = async () => {
  if (!compressFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isCompressing.value = true
    const savePath = await window.pywebview.api.pdf.select_save_pdf_path('PDF压缩结果.pdf')
    if (!savePath) {
      isCompressing.value = false
      return
    }

    const result = await window.pywebview.api.pdf.compress_pdf(compressFilePath.value, savePath, {
      password: compressPassword.value,
      profile: compressProfile.value,
      linearize: compressLinearize.value,
      preserve_metadata: compressPreserveMetadata.value,
      subset_fonts: compressSubsetFonts.value,
      exist_strategy: compressExistStrategy.value
    })
    compressResult.value = result
    if (result.success) {
      ElMessage.success(result.message || 'PDF 压缩完成')
    } else {
      ElMessage.error(result.message || 'PDF 压缩失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isCompressing.value = false
  }
}

const securityFilePath = ref('')
const securityFileName = ref('')
const securityOpenPassword = ref('')
const securityMode = ref('encrypt')
const securityUserPassword = ref('')
const securityEncryptionLevel = ref('aes256')
const securityExistStrategy = ref('rename')
const securityPdfInfo = ref(null)
const securityResult = ref(null)
const isInspectingSecurity = ref(false)
const isProcessingSecurity = ref(false)

const selectSecurityFile = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.pdf.select_pdf_file()
  if (file) {
    securityFilePath.value = file
    securityFileName.value = getFileName(file)
    securityOpenPassword.value = ''
    securityMode.value = 'encrypt'
    securityUserPassword.value = ''
    securityEncryptionLevel.value = 'aes256'
    securityExistStrategy.value = 'rename'
    securityPdfInfo.value = null
    securityResult.value = null
    await inspectSecurityPdf(false)
  }
}

const inspectSecurityPdf = async (showSuccessMessage = true) => {
  if (!securityFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspectingSecurity.value = true
    const result = await window.pywebview.api.pdf.inspect_pdf(securityFilePath.value, securityOpenPassword.value)
    if (result.success) {
      securityPdfInfo.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || 'PDF 信息读取成功')
      }
    } else {
      securityPdfInfo.value = null
      ElMessage.error(result.message || '读取 PDF 信息失败')
    }
    return result
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspectingSecurity.value = false
  }
}

const startSecurityProcess = async () => {
  if (!securityFilePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return
  }
  if (securityMode.value === 'encrypt' && !securityUserPassword.value.trim()) {
    ElMessage.warning('请填写打开密码')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isProcessingSecurity.value = true
    const savePath = await window.pywebview.api.pdf.select_save_pdf_path(
      securityMode.value === 'encrypt' ? 'PDF加密结果.pdf' : 'PDF解密结果.pdf'
    )
    if (!savePath) {
      isProcessingSecurity.value = false
      return
    }

    let result = null
    if (securityMode.value === 'encrypt') {
      result = await window.pywebview.api.pdf.encrypt_pdf(securityFilePath.value, savePath, {
        open_password: securityOpenPassword.value,
        user_password: securityUserPassword.value,
        algorithm: securityEncryptionLevel.value,
        exist_strategy: securityExistStrategy.value
      })
    } else {
      result = await window.pywebview.api.pdf.decrypt_pdf(securityFilePath.value, savePath, {
        open_password: securityOpenPassword.value,
        exist_strategy: securityExistStrategy.value
      })
    }

    securityResult.value = result ? { ...result, mode: securityMode.value } : result
    if (result.success) {
      ElMessage.success(result.message || 'PDF 安全处理完成')
    } else {
      ElMessage.error(result.message || 'PDF 安全处理失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isProcessingSecurity.value = false
  }
}

const filePath = ref('')
const fileName = ref('')
const password = ref('')
const pageRange = ref('')
const imageFormat = ref('png')
const dpi = ref(150)
const quality = ref(90)
const colorMode = ref('color')
const outputNameTemplate = ref('{pdf_name}_page_{page_no}')
const createSubfolder = ref(true)
const existStrategy = ref('rename')
const pdfInfo = ref(null)
const convertResult = ref(null)
const isInspecting = ref(false)
const isConverting = ref(false)
const inspectMessage = ref('')
const inspectSuccess = ref(false)

const isJpg = computed(() => imageFormat.value === 'jpg')
const previewCreatedFiles = computed(() => {
  const files = convertResult.value?.created_files || []
  return files.slice(0, 10).map(path => ({ path }))
})

const resetToImageResultState = () => {
  pdfInfo.value = null
  convertResult.value = null
  inspectMessage.value = ''
  inspectSuccess.value = false
}

const selectPdfFile = async () => {
  if (!ensureDesktopEnv()) return
  const selectedFile = await window.pywebview.api.pdf.select_pdf_file()
  if (selectedFile) {
    filePath.value = selectedFile
    fileName.value = getFileName(selectedFile)
    password.value = ''
    pageRange.value = ''
    imageFormat.value = 'png'
    dpi.value = 150
    quality.value = 90
    colorMode.value = 'color'
    outputNameTemplate.value = '{pdf_name}_page_{page_no}'
    createSubfolder.value = true
    existStrategy.value = 'rename'
    resetToImageResultState()
    await inspectPdf(false)
  }
}

const inspectPdf = async (showSuccessMessage = true) => {
  if (!filePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    isInspecting.value = true
    const result = await window.pywebview.api.pdf.inspect_pdf(filePath.value, password.value)
    inspectMessage.value = result.message || ''
    inspectSuccess.value = !!result.success

    if (result.success) {
      pdfInfo.value = result
      if (showSuccessMessage) {
        ElMessage.success(result.message || 'PDF 信息读取成功')
      }
    } else {
      pdfInfo.value = null
      ElMessage.warning(result.message || '读取 PDF 信息失败')
    }
    return result
  } catch (error) {
    pdfInfo.value = null
    inspectMessage.value = '读取 PDF 信息时发生异常'
    inspectSuccess.value = false
    ElMessage.error(`发生异常: ${error}`)
    return null
  } finally {
    isInspecting.value = false
  }
}

const startConvert = async () => {
  if (!filePath.value) {
    ElMessage.warning('请先选择 PDF 文件')
    return
  }
  if (!outputNameTemplate.value.trim()) {
    ElMessage.warning('请输入输出命名规则')
    return
  }
  if (!outputNameTemplate.value.includes('{page_no}')) {
    ElMessage.warning('输出命名规则必须包含 {page_no}')
    return
  }
  if (dpi.value < 72 || dpi.value > 600) {
    ElMessage.warning('DPI 需在 72 到 600 之间')
    return
  }
  if (isJpg.value && (quality.value < 30 || quality.value > 100)) {
    ElMessage.warning('JPG 质量需在 30 到 100 之间')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isConverting.value = true
    const outputDir = await window.pywebview.api.pdf.select_output_directory()
    if (!outputDir) {
      isConverting.value = false
      return
    }

    const result = await window.pywebview.api.pdf.convert_pdf_to_images(filePath.value, outputDir, {
      password: password.value,
      page_range: pageRange.value,
      image_format: imageFormat.value,
      dpi: dpi.value,
      quality: quality.value,
      color_mode: colorMode.value,
      output_name_template: outputNameTemplate.value.trim(),
      create_subfolder: createSubfolder.value,
      exist_strategy: existStrategy.value
    })
    convertResult.value = result
    if (result.success) {
      ElMessage.success({ message: result.message, duration: 5000 })
      if (!pdfInfo.value) {
        await inspectPdf(false)
      }
    } else {
      ElMessage.error(result.message || 'PDF 转图片失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isConverting.value = false
  }
}
</script>

<style scoped>
.pdf-tool {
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

.instruction-alert {
  margin-bottom: 20px;
}

.instruction-content {
  font-size: 13px;
  line-height: 1.7;
  color: #606266;
}

.instruction-content p {
  margin: 6px 0;
}

.tool-tabs {
  margin-top: 10px;
}

.tool-section {
  padding-top: 6px;
}

.mode-panel {
  margin-top: 18px;
}

.action-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 18px;
}

.inline-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.row-actions {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.path-picker {
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 12px;
  width: 100%;
  align-items: center;
}

.toggle-group {
  display: flex;
  flex-wrap: wrap;
  gap: 18px;
}

.file-info {
  color: #606266;
  font-size: 14px;
}

.sub-text {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  word-break: break-all;
}

.inspection-panel,
.pdf-info,
.settings,
.result-panel,
.roadmap-panel,
.smart-settings {
  margin-top: 22px;
}

.smart-guide-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
  margin-top: 18px;
}

.guide-card {
  padding: 14px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fafafa;
}

.guide-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.guide-desc {
  color: #606266;
  font-size: 13px;
  line-height: 1.7;
}

.summary-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px 18px;
}

.summary-item {
  color: #606266;
}

.status-alert {
  margin-top: 16px;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 12px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  background: #fafafa;
}

.info-label {
  font-size: 12px;
  color: #909399;
}

.info-value {
  color: #303133;
  word-break: break-all;
}

.tip {
  margin-top: 5px;
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
}

.submit-bar {
  margin-top: 30px;
  text-align: center;
}

.result-message {
  line-height: 1.6;
}

.result-actions {
  margin-top: 12px;
}

.roadmap-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.roadmap-item {
  padding: 14px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fafafa;
}

.roadmap-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.roadmap-desc {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}
</style>
