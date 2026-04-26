<template>
  <div class="file-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>文件处理工作台</span>
        </div>
      </template>



      <el-tabs v-model="activeTool" class="tool-tabs">
        <el-tab-pane label="批量创建文件夹" name="create-folders">
          <CreateFoldersTool />
        </el-tab-pane>
        <el-tab-pane label="批量重命名" name="rename">
          <RenameTool />
        </el-tab-pane>
        <el-tab-pane label="批量创建文件" name="create-files">
          <CreateFilesTool />
        </el-tab-pane>
        <el-tab-pane label="文件整理归类" name="organize">
          <OrganizeTool />
        </el-tab-pane>
        <el-tab-pane label="文件清单导出" name="manifest">
          <ManifestTool />
        </el-tab-pane>
        <el-tab-pane label="按文件名提取" name="collect-by-name">
          <CollectByNameTool />
        </el-tab-pane>
      </el-tabs>

      <div class="roadmap-section">
        <el-divider content-position="left">完整功能矩阵</el-divider>
        <div class="roadmap-grid">
          <div v-for="item in capabilityItems" :key="item.title" class="roadmap-card">
            <div class="roadmap-title">{{ item.title }}</div>
            <div class="roadmap-desc">{{ item.description }}</div>
          </div>
        </div>
      </div>

      <LeadCaptureCard
        title="想把文件处理能力做成你的专属版本？"
        description="如果你希望把目录初始化、命名规则、素材归类、结果回执和企业现有流程打通，可以在当前基础上继续做定制化开发，形成适合你团队的桌面工具或内部系统模块。"
        :scene-tags="['交付归档', '素材整理', '台账导出', '批量处理规则']"
      />
    </el-card>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import LeadCaptureCard from '../components/LeadCaptureCard.vue'
import CreateFoldersTool from './file-tools/CreateFoldersTool.vue'
import RenameTool from './file-tools/RenameTool.vue'
import CreateFilesTool from './file-tools/CreateFilesTool.vue'
import OrganizeTool from './file-tools/OrganizeTool.vue'
import ManifestTool from './file-tools/ManifestTool.vue'
import CollectByNameTool from './file-tools/CollectByNameTool.vue'

const route = useRoute()
const router = useRouter()

const toolRouteMap = {
  'create-folders': '/file/create-folders',
  rename: '/file/rename',
  'create-files': '/file/create-files',
  organize: '/file/organize',
  manifest: '/file/manifest',
  'collect-by-name': '/file/collect-by-name'
}

const routeToolMap = {
  '/file/create-folders': 'create-folders',
  '/file/rename': 'rename',
  '/file/create-files': 'create-files',
  '/file/organize': 'organize',
  '/file/manifest': 'manifest',
  '/file/collect-by-name': 'collect-by-name'
}

const activeTool = computed({
  get() {
    return routeToolMap[route.path] || 'create-folders'
  },
  set(value) {
    const nextPath = toolRouteMap[value] || '/file/create-folders'
    if (route.path !== nextPath) {
      router.push(nextPath)
    }
  }
})

const featureCards = [
  { title: '售卖场景', description: '适合行政归档、项目交付、运营素材整理、客户目录初始化与资产盘点。' },
  { title: '当前版本', description: '已覆盖目录创建、命名规范、模板文件生成、归类整理、清单导出和按名称提取六项能力。' },
  { title: '安全策略', description: '所有操作默认在本地执行，不上传数据，适合对隐私与交付安全敏感的企业场景。' },
  { title: '扩展基础', description: '统一目录选择与冲突策略，后续可继续扩展压缩打包、重复文件检测等能力。' }
]

const capabilityItems = [
  { title: '批量创建文件夹', description: '支持手工名单和顺序编号创建，可附带统一子目录结构。' },
  { title: '批量重命名', description: '支持查找替换、前后缀追加、顺序编号，适合交付规范化。' },
  { title: '批量创建文件', description: '支持生成占位文件和模板文件，可写入初始化内容。' },
  { title: '文件整理归类', description: '支持按扩展名、月份、首字母、大小区间做复制或移动归类。' },
  { title: '文件清单导出', description: '支持导出 CSV/JSON 清单，适合资产登记、交付留档和盘点审核。' },
  { title: '按文件名提取', description: '支持多目录搜索、带或不带后缀匹配，并将命中文件汇总到单一结果目录。' }
]
</script>

<style scoped>
.file-tool {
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
  background: linear-gradient(135deg, #f8fbff 0%, #f6f8fb 100%);
  border: 1px solid #ebeef5;
  border-radius: 12px;
  padding: 16px;
}

.feature-title,
.roadmap-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.feature-desc,
.roadmap-desc {
  font-size: 13px;
  line-height: 1.7;
  color: #606266;
}

.tool-tabs :deep(.el-tabs__header) {
  margin-bottom: 16px;
}

.roadmap-section {
  margin-top: 24px;
}
</style>
