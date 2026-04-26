<template>
  <div class="image-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>图片工具中心</span>
        </div>
      </template>

      <el-tabs v-model="activeTool" class="tool-tabs">
        <el-tab-pane label="图片拆分" name="split">
          <div class="tool-section">
            <el-alert title="支持按指定高度、指定宽度、按均分数量拆分图片，并统一提供命名规则、输出格式和同名处理策略。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectSplitFile">选择图片</el-button>
              <el-button :disabled="!splitFilePath" @click="inspectSplitImage" :loading="isInspectingSplit">读取图片信息</el-button>
              <span class="file-info" v-if="splitFilePath">已选择: {{ splitFileName }}</span>
            </div>

            <div class="image-info" v-if="splitImageInfo">
              <el-divider content-position="left">图片信息</el-divider>
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">尺寸</span>
                  <span class="info-value">{{ splitImageInfo.width }} x {{ splitImageInfo.height }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">格式</span>
                  <span class="info-value">{{ splitImageInfo.format }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">大小</span>
                  <span class="info-value">{{ formatFileSize(splitImageInfo.file_size) }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">比例</span>
                  <span class="info-value">{{ splitImageInfo.aspect_ratio }}</span>
                </div>
              </div>
            </div>

            <div class="settings" v-if="splitFilePath">
              <el-divider content-position="left">拆分设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="拆分模式">
                  <el-radio-group v-model="splitMode">
                    <el-radio value="equal">按均分数量</el-radio>
                    <el-radio value="size">按固定尺寸</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="拆分方向">
                  <el-radio-group v-model="splitAxis">
                    <el-radio value="height">按高度横切</el-radio>
                    <el-radio value="width">按宽度竖切</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="均分数量" v-if="splitMode === 'equal'">
                  <el-input-number v-model="splitCount" :min="2" :max="50" />
                </el-form-item>
                <el-form-item label="单段尺寸" v-if="splitMode === 'size'">
                  <el-input-number v-model="splitSegmentSize" :min="1" :max="20000" />
                  <div class="tip">按高度时单位为像素高度，按宽度时单位为像素宽度。</div>
                </el-form-item>
                <el-form-item label="保留尾段" v-if="splitMode === 'size'">
                  <el-switch v-model="splitKeepRemainder" active-text="保留" inactive-text="丢弃" />
                </el-form-item>
                <el-form-item label="输出格式">
                  <el-select v-model="splitOutputFormat" style="width: 220px;">
                    <el-option label="跟随原图" value="same" />
                    <el-option label="PNG" value="png" />
                    <el-option label="JPG" value="jpg" />
                    <el-option label="WEBP" value="webp" />
                    <el-option label="BMP" value="bmp" />
                  </el-select>
                </el-form-item>
                <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(splitOutputFormat)">
                  <el-slider v-model="splitQuality" :min="30" :max="100" show-input />
                </el-form-item>
                <el-form-item label="透明底填充">
                  <el-input v-model="splitBackgroundColor" placeholder="#FFFFFF" style="width: 220px" />
                  <div class="tip">输出为 JPG/BMP 时，用于填充透明区域背景色。</div>
                </el-form-item>
                <el-form-item label="命名模板">
                  <el-input v-model="splitNamingTemplate" placeholder="{image_name}_{axis}_{index}" />
                  <div class="tip">可用变量：{image_name}、{axis}、{index}、{start_px}、{end_px}、{width}、{height}</div>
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
                <el-button type="success" size="large" @click="startSplitImage" :loading="isSplitting">开始拆分并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="splitResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="splitResult.success ? '拆分完成' : '拆分失败'" :type="splitResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ splitResult.message }}</div>
                  <div class="summary-row" v-if="splitResult.success">
                    <div class="summary-item">生成图片：{{ splitResult.created_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ splitResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="splitResult.output_dir">
                    <el-button plain @click="openPath(splitResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="splitResult.created_files?.length" :data="splitResult.created_files" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="index" label="序号" width="80" />
                <el-table-column label="尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width }} x {{ scope.row.height }}
                  </template>
                </el-table-column>
                <el-table-column label="像素区间" width="180">
                  <template #default="scope">
                    {{ scope.row.start_px }} - {{ scope.row.end_px }}
                  </template>
                </el-table-column>
                <el-table-column prop="save_path" label="保存路径" min-width="320" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="格式转换" name="convert">
          <div class="tool-section">
            <el-alert title="支持批量把 PNG、JPG、WEBP、BMP 互相转换，并兼顾透明背景处理、元数据保留与统一命名规则。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectConvertFiles">选择图片</el-button>
              <el-button :disabled="convertFiles.length === 0" @click="inspectConvertFiles" :loading="isInspectingConvert">检查源图片</el-button>
              <span class="file-info" v-if="convertFiles.length > 0">已选择 {{ convertFiles.length }} 张图片</span>
            </div>

            <div class="inspection-panel" v-if="convertInspection">
              <el-divider content-position="left">源文件检查</el-divider>
              <div class="summary-row">
                <div class="summary-item">文件总数：{{ convertInspection.summary.total_files }}</div>
                <div class="summary-item">可用文件：{{ convertInspection.summary.valid_files }}</div>
                <div class="summary-item">异常文件：{{ convertInspection.summary.invalid_files }}</div>
                <div class="summary-item">总大小：{{ formatFileSize(convertInspection.summary.total_size) }}</div>
              </div>

              <el-table :data="convertInspection.items" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
                <el-table-column label="尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width || '-' }} x {{ scope.row.height || '-' }}
                  </template>
                </el-table-column>
                <el-table-column prop="format" label="格式" width="100" />
                <el-table-column prop="mode" label="模式" width="100" />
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

            <div class="settings" v-if="convertFiles.length > 0">
              <el-divider content-position="left">转换设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="目标格式">
                  <el-select v-model="convertTargetFormat" style="width: 220px;">
                    <el-option label="PNG" value="png" />
                    <el-option label="JPG" value="jpg" />
                    <el-option label="WEBP" value="webp" />
                    <el-option label="BMP" value="bmp" />
                  </el-select>
                </el-form-item>
                <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(convertTargetFormat)">
                  <el-slider v-model="convertQuality" :min="30" :max="100" show-input />
                </el-form-item>
                <el-form-item label="透明底填充">
                  <el-input v-model="convertBackgroundColor" placeholder="#FFFFFF" style="width: 220px" />
                  <div class="tip">输出为 JPG/BMP 时，可避免透明背景转黑底。</div>
                </el-form-item>
                <el-form-item label="保留元数据">
                  <el-switch v-model="convertKeepMetadata" active-text="保留" inactive-text="移除" />
                </el-form-item>
                <el-form-item label="命名模板">
                  <el-input v-model="convertNameTemplate" placeholder="{image_name}_converted" />
                  <div class="tip">可用变量：{image_name}、{original_format}</div>
                </el-form-item>
                <el-form-item label="创建子文件夹">
                  <el-switch v-model="convertCreateSubfolder" active-text="是" inactive-text="否" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="convertExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过已存在文件" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startConvertImages" :loading="isConverting">开始转换并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="convertResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="convertResult.success ? '转换完成' : '转换失败'" :type="convertResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ convertResult.message }}</div>
                  <div class="summary-row" v-if="convertResult.success">
                    <div class="summary-item">生成文件：{{ convertResult.created_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ convertResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="convertResult.output_dir">
                    <el-button plain @click="openPath(convertResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="convertResult.created_files?.length" :data="convertResult.created_files" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="源文件" min-width="180" show-overflow-tooltip />
                <el-table-column label="尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width }} x {{ scope.row.height }}
                  </template>
                </el-table-column>
                <el-table-column prop="format" label="输出格式" width="100" />
                <el-table-column prop="save_path" label="保存路径" min-width="320" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="图片压缩" name="compress">
          <div class="tool-section">
            <el-alert title="支持批量压缩图片体积，并可同时限制最大宽高、切换输出格式、移除元数据，适合商品图和活动素材瘦身。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectCompressFiles">选择图片</el-button>
              <el-button :disabled="compressFiles.length === 0" @click="inspectCompressFiles" :loading="isInspectingCompress">检查源图片</el-button>
              <span class="file-info" v-if="compressFiles.length > 0">已选择 {{ compressFiles.length }} 张图片</span>
            </div>

            <div class="inspection-panel" v-if="compressInspection">
              <el-divider content-position="left">源文件检查</el-divider>
              <div class="summary-row">
                <div class="summary-item">文件总数：{{ compressInspection.summary.total_files }}</div>
                <div class="summary-item">可用文件：{{ compressInspection.summary.valid_files }}</div>
                <div class="summary-item">总大小：{{ formatFileSize(compressInspection.summary.total_size) }}</div>
              </div>

              <el-table :data="compressInspection.items" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
                <el-table-column label="尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width || '-' }} x {{ scope.row.height || '-' }}
                  </template>
                </el-table-column>
                <el-table-column prop="format" label="格式" width="100" />
                <el-table-column label="大小" width="120">
                  <template #default="scope">
                    {{ formatFileSize(scope.row.file_size) }}
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="100">
                  <template #default="scope">
                    <el-tag :type="scope.row.valid ? 'success' : 'danger'">
                      {{ scope.row.valid ? '可用' : '异常' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="settings" v-if="compressFiles.length > 0">
              <el-divider content-position="left">压缩设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="输出格式">
                  <el-select v-model="compressTargetFormat" style="width: 220px;">
                    <el-option label="跟随原图" value="same" />
                    <el-option label="JPG" value="jpg" />
                    <el-option label="WEBP" value="webp" />
                    <el-option label="PNG" value="png" />
                    <el-option label="BMP" value="bmp" />
                  </el-select>
                </el-form-item>
                <el-form-item label="压缩质量" v-if="['same', 'jpg', 'webp'].includes(compressTargetFormat)">
                  <el-slider v-model="compressQuality" :min="30" :max="100" show-input />
                </el-form-item>
                <el-form-item label="最大宽度">
                  <el-input-number v-model="compressMaxWidth" :min="0" :max="20000" />
                  <div class="tip">为 0 表示不限制。</div>
                </el-form-item>
                <el-form-item label="最大高度">
                  <el-input-number v-model="compressMaxHeight" :min="0" :max="20000" />
                  <div class="tip">为 0 表示不限制。</div>
                </el-form-item>
                <el-form-item label="透明底填充">
                  <el-input v-model="compressBackgroundColor" placeholder="#FFFFFF" style="width: 220px" />
                </el-form-item>
                <el-form-item label="移除元数据">
                  <el-switch v-model="compressStripMetadata" active-text="移除" inactive-text="保留" />
                </el-form-item>
                <el-form-item label="启用优化">
                  <el-switch v-model="compressOptimize" active-text="开启" inactive-text="关闭" />
                </el-form-item>
                <el-form-item label="命名模板">
                  <el-input v-model="compressNameTemplate" placeholder="{image_name}_compressed" />
                  <div class="tip">可用变量：{image_name}、{original_format}</div>
                </el-form-item>
                <el-form-item label="创建子文件夹">
                  <el-switch v-model="compressCreateSubfolder" active-text="是" inactive-text="否" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="compressExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过已存在文件" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startCompressImages" :loading="isCompressing">开始压缩并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="compressResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="compressResult.success ? '压缩完成' : '压缩失败'" :type="compressResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ compressResult.message }}</div>
                  <div class="summary-row" v-if="compressResult.success">
                    <div class="summary-item">生成文件：{{ compressResult.created_count || 0 }}</div>
                    <div class="summary-item">压缩前：{{ formatFileSize(compressResult.total_before_size) }}</div>
                    <div class="summary-item">压缩后：{{ formatFileSize(compressResult.total_after_size) }}</div>
                    <div class="summary-item">节省空间：{{ formatFileSize(compressResult.saved_bytes) }}</div>
                  </div>
                  <div class="result-actions" v-if="compressResult.output_dir">
                    <el-button plain @click="openPath(compressResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="compressResult.created_files?.length" :data="compressResult.created_files" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="源文件" min-width="180" show-overflow-tooltip />
                <el-table-column label="输出尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width }} x {{ scope.row.height }}
                  </template>
                </el-table-column>
                <el-table-column label="体积变化" min-width="180">
                  <template #default="scope">
                    {{ formatFileSize(scope.row.original_size) }} -> {{ formatFileSize(scope.row.saved_size) }}
                  </template>
                </el-table-column>
                <el-table-column label="压缩比" width="100">
                  <template #default="scope">
                    {{ scope.row.reduction_ratio }}%
                  </template>
                </el-table-column>
                <el-table-column prop="save_path" label="保存路径" min-width="300" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="尺寸调整" name="resize">
          <div class="tool-section">
            <el-alert title="支持批量把图片统一到指定尺寸，并提供完整显示、裁切铺满、拉伸填充三种模式，适合电商主图和社媒素材标准化。" type="success" :closable="false" />

            <div class="action-bar">
              <el-button type="primary" @click="selectResizeFiles">选择图片</el-button>
              <el-button :disabled="resizeFiles.length === 0" @click="inspectResizeFiles" :loading="isInspectingResize">检查源图片</el-button>
              <span class="file-info" v-if="resizeFiles.length > 0">已选择 {{ resizeFiles.length }} 张图片</span>
            </div>

            <div class="inspection-panel" v-if="resizeInspection">
              <el-divider content-position="left">源文件检查</el-divider>
              <div class="summary-row">
                <div class="summary-item">文件总数：{{ resizeInspection.summary.total_files }}</div>
                <div class="summary-item">可用文件：{{ resizeInspection.summary.valid_files }}</div>
                <div class="summary-item">总大小：{{ formatFileSize(resizeInspection.summary.total_size) }}</div>
              </div>

              <el-table :data="resizeInspection.items" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="文件名" min-width="180" show-overflow-tooltip />
                <el-table-column label="原尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width || '-' }} x {{ scope.row.height || '-' }}
                  </template>
                </el-table-column>
                <el-table-column prop="aspect_ratio" label="比例" width="100" />
                <el-table-column prop="format" label="格式" width="100" />
                <el-table-column label="状态" width="100">
                  <template #default="scope">
                    <el-tag :type="scope.row.valid ? 'success' : 'danger'">
                      {{ scope.row.valid ? '可用' : '异常' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div class="settings" v-if="resizeFiles.length > 0">
              <el-divider content-position="left">尺寸设置</el-divider>
              <el-form label-width="150px">
                <el-form-item label="目标宽度">
                  <el-input-number v-model="resizeTargetWidth" :min="1" :max="20000" />
                </el-form-item>
                <el-form-item label="目标高度">
                  <el-input-number v-model="resizeTargetHeight" :min="1" :max="20000" />
                </el-form-item>
                <el-form-item label="缩放模式">
                  <el-radio-group v-model="resizeMode">
                    <el-radio value="contain">完整显示</el-radio>
                    <el-radio value="cover">裁切铺满</el-radio>
                    <el-radio value="stretch">强制拉伸</el-radio>
                  </el-radio-group>
                </el-form-item>
                <el-form-item label="允许放大">
                  <el-switch v-model="resizeAllowEnlarge" active-text="允许" inactive-text="不允许" />
                </el-form-item>
                <el-form-item label="输出格式">
                  <el-select v-model="resizeOutputFormat" style="width: 220px;">
                    <el-option label="跟随原图" value="same" />
                    <el-option label="PNG" value="png" />
                    <el-option label="JPG" value="jpg" />
                    <el-option label="WEBP" value="webp" />
                    <el-option label="BMP" value="bmp" />
                  </el-select>
                </el-form-item>
                <el-form-item label="图片质量" v-if="['jpg', 'webp'].includes(resizeOutputFormat)">
                  <el-slider v-model="resizeQuality" :min="30" :max="100" show-input />
                </el-form-item>
                <el-form-item label="背景颜色">
                  <el-input v-model="resizeBackgroundColor" placeholder="#FFFFFF" style="width: 220px" />
                  <div class="tip">完整显示或输出为 JPG/BMP 时，可用于填充空白背景。</div>
                </el-form-item>
                <el-form-item label="保留元数据">
                  <el-switch v-model="resizeKeepMetadata" active-text="保留" inactive-text="移除" />
                </el-form-item>
                <el-form-item label="命名模板">
                  <el-input v-model="resizeNameTemplate" placeholder="{image_name}_{width}x{height}" />
                  <div class="tip">可用变量：{image_name}、{width}、{height}、{mode}</div>
                </el-form-item>
                <el-form-item label="创建子文件夹">
                  <el-switch v-model="resizeCreateSubfolder" active-text="是" inactive-text="否" />
                </el-form-item>
                <el-form-item label="同名文件策略">
                  <el-select v-model="resizeExistStrategy" style="width: 220px;">
                    <el-option label="自动重命名" value="rename" />
                    <el-option label="覆盖现有文件" value="overwrite" />
                    <el-option label="跳过已存在文件" value="skip" />
                  </el-select>
                </el-form-item>
              </el-form>

              <div class="submit-bar">
                <el-button type="success" size="large" @click="startResizeImages" :loading="isResizing">开始调整并选择输出目录</el-button>
              </div>
            </div>

            <div class="result-panel" v-if="resizeResult">
              <el-divider content-position="left">执行结果</el-divider>
              <el-alert :title="resizeResult.success ? '调整完成' : '调整失败'" :type="resizeResult.success ? 'success' : 'error'" :closable="false">
                <template #default>
                  <div class="result-message">{{ resizeResult.message }}</div>
                  <div class="summary-row" v-if="resizeResult.success">
                    <div class="summary-item">生成文件：{{ resizeResult.created_count || 0 }}</div>
                    <div class="summary-item">输出目录：{{ resizeResult.output_dir || '-' }}</div>
                  </div>
                  <div class="result-actions" v-if="resizeResult.output_dir">
                    <el-button plain @click="openPath(resizeResult.output_dir)">打开输出目录</el-button>
                  </div>
                </template>
              </el-alert>

              <el-table v-if="resizeResult.created_files?.length" :data="resizeResult.created_files" style="width: 100%; margin-top: 12px" max-height="260">
                <el-table-column prop="name" label="源文件" min-width="180" show-overflow-tooltip />
                <el-table-column label="输出尺寸" width="130">
                  <template #default="scope">
                    {{ scope.row.width }} x {{ scope.row.height }}
                  </template>
                </el-table-column>
                <el-table-column prop="resize_mode" label="模式" width="100" />
                <el-table-column prop="format" label="格式" width="100" />
                <el-table-column prop="save_path" label="保存路径" min-width="320" show-overflow-tooltip />
              </el-table>
            </div>
          </div>
        </el-tab-pane>
        <el-tab-pane label="图片水印" name="watermark">
          <WatermarkTool />
        </el-tab-pane>
        <el-tab-pane label="图片裁剪" name="crop">
          <CropTool />
        </el-tab-pane>
        <el-tab-pane label="拼图排版" name="collage">
          <CollageTool />
        </el-tab-pane>
        <el-tab-pane label="证件照" name="id-photo">
          <IdPhotoTool />
        </el-tab-pane>
        <el-tab-pane label="去背景" name="remove-background">
          <RemoveBackgroundTool />
        </el-tab-pane>
        <el-tab-pane label="元数据处理" name="metadata">
          <MetadataTool />
        </el-tab-pane>
      </el-tabs>

      <div class="roadmap-section">
        <el-divider content-position="left">完整功能矩阵</el-divider>
        <div class="roadmap-grid">
          <div v-for="item in roadmapItems" :key="item.title" class="roadmap-card">
            <div class="roadmap-title">{{ item.title }}</div>
            <div class="roadmap-desc">{{ item.description }}</div>
          </div>
        </div>
      </div>

      <LeadCaptureCard
        title="需要更贴合业务的图片处理流程？"
        description="如果你要把图片拆分、压缩、水印、裁剪、证件照或去背景能力嵌入你的实际业务，也可以继续做定制开发，例如增加模板规则、批量任务、审批流或与现有系统联动。"
        :scene-tags="['电商制图', '活动素材', '证件照流程', '企业内部图片工具']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'
import WatermarkTool from './image-tools/WatermarkTool.vue'
import CropTool from './image-tools/CropTool.vue'
import CollageTool from './image-tools/CollageTool.vue'
import IdPhotoTool from './image-tools/IdPhotoTool.vue'
import RemoveBackgroundTool from './image-tools/RemoveBackgroundTool.vue'
import MetadataTool from './image-tools/MetadataTool.vue'

const route = useRoute()
const router = useRouter()

const toolRouteMap = {
  split: '/image/split',
  convert: '/image/convert',
  compress: '/image/compress',
  resize: '/image/resize',
  watermark: '/image/watermark',
  crop: '/image/crop',
  collage: '/image/collage',
  'id-photo': '/image/id-photo',
  'remove-background': '/image/remove-background',
  metadata: '/image/metadata'
}

const routeToolMap = {
  '/image/split': 'split',
  '/image/convert': 'convert',
  '/image/compress': 'compress',
  '/image/resize': 'resize',
  '/image/watermark': 'watermark',
  '/image/crop': 'crop',
  '/image/collage': 'collage',
  '/image/id-photo': 'id-photo',
  '/image/remove-background': 'remove-background',
  '/image/metadata': 'metadata'
}

const activeTool = computed({
  get() {
    return routeToolMap[route.path] || 'split'
  },
  set(value) {
    const nextPath = toolRouteMap[value] || '/image/split'
    if (route.path !== nextPath) {
      router.push(nextPath)
    }
  }
})

const featureCards = [
  { title: '售卖场景', description: '适合电商运营、平面设计、行政文员、市场活动、社媒内容等高频图片处理需求。' },
  { title: '当前版本', description: '已覆盖 10 项高频图片处理能力，形成从预处理、编辑到交付清理的一站式工作台。' },
  { title: '体验原则', description: '统一文件选择、统一命名模板、统一同名策略、统一目录输出，方便后续扩容。' },
  { title: '交付方式', description: '支持桌面端本地处理，数据不上传，适合企业客户和对隐私敏感的用户场景。' }
]

const roadmapItems = [
  { title: '图片拆分', description: '支持按高度、宽度、均分数量拆分，适合长图切片与分页素材输出。' },
  { title: '格式转换', description: '支持 PNG、JPG、WEBP、BMP 互转，兼顾透明背景和元数据策略。' },
  { title: '图片压缩', description: '支持质量压缩、尺寸限制与去元数据，适合网页与社媒发布。' },
  { title: '尺寸调整', description: '支持 contain、cover、stretch 三种模式，便于统一主图尺寸。' },
  { title: '图片水印', description: '支持文字与 Logo 水印、透明度、旋转、九宫格定位和平铺。' },
  { title: '图片裁剪', description: '支持固定比例、固定尺寸和边距裁切，适合批量规范素材。' },
  { title: '拼图排版', description: '支持网格、横向、纵向拼接，可生成九宫格和详情长图。' },
  { title: '证件照工具', description: '支持常见规格模板、底色替换、简易抠图与排版打印。' },
  { title: '去背景', description: '支持透明输出或纯色替换，适合商品图和证件照预处理。' },
  { title: '元数据处理', description: '支持 EXIF 查看、清理、副本导出和元数据报告输出。' }
]

const isDesktopEnv = () => {
  return !!(window.pywebview && window.pywebview.api && window.pywebview.api.image)
}

const ensureDesktopEnv = () => {
  if (!isDesktopEnv()) {
    ElMessage.warning('请在桌面客户端环境中运行此功能')
    return false
  }
  return true
}

const getFileName = (path) => {
  return path ? path.split('\\').pop().split('/').pop() : ''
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
  if (!ensureDesktopEnv()) return
  const result = await window.pywebview.api.image.open_in_explorer(path)
  if (result?.success) {
    ElMessage.success(result.message || '已打开目标位置')
  } else {
    ElMessage.error(result?.message || '打开失败')
  }
}

const inspectImageList = async (files, loadingRef, targetRef, showSuccessMessage = true) => {
  if (!files || files.length === 0) {
    ElMessage.warning('请先选择图片')
    return null
  }
  if (!ensureDesktopEnv()) return null

  try {
    loadingRef.value = true
    const result = await window.pywebview.api.image.inspect_images(files)
    if (result.success) {
      targetRef.value = result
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
    loadingRef.value = false
  }
}

const splitFilePath = ref('')
const splitFileName = ref('')
const splitImageInfo = ref(null)
const splitResult = ref(null)
const isInspectingSplit = ref(false)
const isSplitting = ref(false)
const splitMode = ref('equal')
const splitAxis = ref('height')
const splitCount = ref(2)
const splitSegmentSize = ref(1000)
const splitKeepRemainder = ref(true)
const splitOutputFormat = ref('same')
const splitQuality = ref(90)
const splitBackgroundColor = ref('#FFFFFF')
const splitNamingTemplate = ref('{image_name}_{axis}_{index}')
const splitCreateSubfolder = ref(true)
const splitExistStrategy = ref('rename')

const selectSplitFile = async () => {
  if (!ensureDesktopEnv()) return
  const file = await window.pywebview.api.image.select_image_file()
  if (file) {
    splitFilePath.value = file
    splitFileName.value = getFileName(file)
    splitImageInfo.value = null
    splitResult.value = null
  }
}

const inspectSplitImage = async () => {
  if (!splitFilePath.value) {
    ElMessage.warning('请先选择图片')
    return
  }
  const tempTarget = ref(null)
  const result = await inspectImageList([splitFilePath.value], isInspectingSplit, tempTarget, false)
  if (result?.success && result.items?.length) {
    const firstItem = result.items[0]
    if (firstItem.valid) {
      splitImageInfo.value = firstItem
      ElMessage.success('图片信息读取完成')
    } else {
      splitImageInfo.value = null
      ElMessage.error(firstItem.message || '读取失败')
    }
  }
}

const startSplitImage = async () => {
  if (!splitFilePath.value) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isSplitting.value = true
    const outputDir = await window.pywebview.api.image.select_output_directory()
    if (!outputDir) {
      isSplitting.value = false
      return
    }

    const result = await window.pywebview.api.image.split_image(splitFilePath.value, outputDir, {
      split_mode: splitMode.value,
      split_axis: splitAxis.value,
      split_count: splitCount.value,
      segment_size: splitSegmentSize.value,
      keep_remainder: splitKeepRemainder.value,
      output_format: splitOutputFormat.value,
      quality: splitQuality.value,
      background_color: splitBackgroundColor.value,
      naming_template: splitNamingTemplate.value,
      create_subfolder: splitCreateSubfolder.value,
      exist_strategy: splitExistStrategy.value
    })
    splitResult.value = result
    if (result.success) {
      ElMessage.success(result.message || '图片拆分完成')
    } else {
      ElMessage.error(result.message || '图片拆分失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isSplitting.value = false
  }
}

const convertFiles = ref([])
const convertInspection = ref(null)
const convertResult = ref(null)
const isInspectingConvert = ref(false)
const isConverting = ref(false)
const convertTargetFormat = ref('png')
const convertQuality = ref(90)
const convertBackgroundColor = ref('#FFFFFF')
const convertKeepMetadata = ref(true)
const convertNameTemplate = ref('{image_name}_converted')
const convertCreateSubfolder = ref(true)
const convertExistStrategy = ref('rename')

const selectConvertFiles = async () => {
  if (!ensureDesktopEnv()) return
  const files = await window.pywebview.api.image.select_image_files()
  if (files && files.length > 0) {
    convertFiles.value = Array.from(new Set(files))
    convertInspection.value = null
    convertResult.value = null
  }
}

const inspectConvertFiles = async () => {
  await inspectImageList(convertFiles.value, isInspectingConvert, convertInspection)
}

const startConvertImages = async () => {
  if (convertFiles.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isConverting.value = true
    const outputDir = await window.pywebview.api.image.select_output_directory()
    if (!outputDir) {
      isConverting.value = false
      return
    }

    const result = await window.pywebview.api.image.convert_images(convertFiles.value, outputDir, {
      target_format: convertTargetFormat.value,
      quality: convertQuality.value,
      background_color: convertBackgroundColor.value,
      keep_metadata: convertKeepMetadata.value,
      output_name_template: convertNameTemplate.value,
      create_subfolder: convertCreateSubfolder.value,
      exist_strategy: convertExistStrategy.value
    })
    convertResult.value = result
    if (result.success) {
      ElMessage.success(result.message || '图片格式转换完成')
    } else {
      ElMessage.error(result.message || '图片格式转换失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isConverting.value = false
  }
}

const compressFiles = ref([])
const compressInspection = ref(null)
const compressResult = ref(null)
const isInspectingCompress = ref(false)
const isCompressing = ref(false)
const compressTargetFormat = ref('same')
const compressQuality = ref(82)
const compressMaxWidth = ref(0)
const compressMaxHeight = ref(0)
const compressBackgroundColor = ref('#FFFFFF')
const compressStripMetadata = ref(true)
const compressOptimize = ref(true)
const compressNameTemplate = ref('{image_name}_compressed')
const compressCreateSubfolder = ref(true)
const compressExistStrategy = ref('rename')

const selectCompressFiles = async () => {
  if (!ensureDesktopEnv()) return
  const files = await window.pywebview.api.image.select_image_files()
  if (files && files.length > 0) {
    compressFiles.value = Array.from(new Set(files))
    compressInspection.value = null
    compressResult.value = null
  }
}

const inspectCompressFiles = async () => {
  await inspectImageList(compressFiles.value, isInspectingCompress, compressInspection)
}

const startCompressImages = async () => {
  if (compressFiles.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isCompressing.value = true
    const outputDir = await window.pywebview.api.image.select_output_directory()
    if (!outputDir) {
      isCompressing.value = false
      return
    }

    const result = await window.pywebview.api.image.compress_images(compressFiles.value, outputDir, {
      target_format: compressTargetFormat.value,
      quality: compressQuality.value,
      max_width: compressMaxWidth.value,
      max_height: compressMaxHeight.value,
      background_color: compressBackgroundColor.value,
      strip_metadata: compressStripMetadata.value,
      optimize: compressOptimize.value,
      output_name_template: compressNameTemplate.value,
      create_subfolder: compressCreateSubfolder.value,
      exist_strategy: compressExistStrategy.value
    })
    compressResult.value = result
    if (result.success) {
      ElMessage.success(result.message || '图片压缩完成')
    } else {
      ElMessage.error(result.message || '图片压缩失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isCompressing.value = false
  }
}

const resizeFiles = ref([])
const resizeInspection = ref(null)
const resizeResult = ref(null)
const isInspectingResize = ref(false)
const isResizing = ref(false)
const resizeTargetWidth = ref(1080)
const resizeTargetHeight = ref(1080)
const resizeMode = ref('contain')
const resizeAllowEnlarge = ref(false)
const resizeOutputFormat = ref('same')
const resizeQuality = ref(90)
const resizeBackgroundColor = ref('#FFFFFF')
const resizeKeepMetadata = ref(true)
const resizeNameTemplate = ref('{image_name}_{width}x{height}')
const resizeCreateSubfolder = ref(true)
const resizeExistStrategy = ref('rename')

const selectResizeFiles = async () => {
  if (!ensureDesktopEnv()) return
  const files = await window.pywebview.api.image.select_image_files()
  if (files && files.length > 0) {
    resizeFiles.value = Array.from(new Set(files))
    resizeInspection.value = null
    resizeResult.value = null
  }
}

const inspectResizeFiles = async () => {
  await inspectImageList(resizeFiles.value, isInspectingResize, resizeInspection)
}

const startResizeImages = async () => {
  if (resizeFiles.value.length === 0) {
    ElMessage.warning('请先选择图片')
    return
  }
  if (!ensureDesktopEnv()) return

  try {
    isResizing.value = true
    const outputDir = await window.pywebview.api.image.select_output_directory()
    if (!outputDir) {
      isResizing.value = false
      return
    }

    const result = await window.pywebview.api.image.resize_images(resizeFiles.value, outputDir, {
      target_width: resizeTargetWidth.value,
      target_height: resizeTargetHeight.value,
      resize_mode: resizeMode.value,
      allow_enlarge: resizeAllowEnlarge.value,
      output_format: resizeOutputFormat.value,
      quality: resizeQuality.value,
      background_color: resizeBackgroundColor.value,
      keep_metadata: resizeKeepMetadata.value,
      output_name_template: resizeNameTemplate.value,
      create_subfolder: resizeCreateSubfolder.value,
      exist_strategy: resizeExistStrategy.value
    })
    resizeResult.value = result
    if (result.success) {
      ElMessage.success(result.message || '图片尺寸调整完成')
    } else {
      ElMessage.error(result.message || '图片尺寸调整失败')
    }
  } catch (error) {
    ElMessage.error(`发生异常: ${error}`)
  } finally {
    isResizing.value = false
  }
}
</script>

<style scoped>
.image-tool {
  padding-bottom: 24px;
}

.box-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 18px;
  font-weight: 600;
}

.instruction-alert {
  margin-bottom: 20px;
}

.instruction-content p {
  margin: 6px 0;
  line-height: 1.7;
}

.feature-grid,
.roadmap-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

.feature-card,
.roadmap-card {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  border: 1px solid #e8eef7;
  border-radius: 12px;
  padding: 16px;
}

.feature-title,
.roadmap-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.feature-desc,
.roadmap-desc {
  line-height: 1.7;
  color: #606266;
  font-size: 13px;
}

.tool-tabs {
  margin-top: 8px;
}

.tool-section {
  padding: 8px 0 16px;
}

.action-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin: 16px 0 8px;
}

.file-info {
  color: #606266;
  font-size: 13px;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.info-item {
  background: #f7f9fc;
  border: 1px solid #e8eef7;
  border-radius: 10px;
  padding: 14px 16px;
}

.info-label {
  display: block;
  color: #909399;
  font-size: 12px;
  margin-bottom: 6px;
}

.info-value {
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.tip {
  margin-left: 12px;
  color: #909399;
  font-size: 12px;
}

.submit-bar {
  margin-top: 12px;
  display: flex;
  justify-content: flex-start;
}

.result-panel,
.inspection-panel,
.roadmap-section {
  margin-top: 12px;
}

.result-message {
  line-height: 1.7;
}

.summary-row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 10px;
}

.summary-item {
  padding: 8px 12px;
  background: rgba(64, 158, 255, 0.08);
  color: #409eff;
  border-radius: 8px;
  font-size: 13px;
}

.result-actions {
  margin-top: 12px;
}
</style>
