<template>
  <el-card class="lead-card" shadow="hover">
    <div class="lead-content">
      <div class="lead-main">
        <div class="lead-label">CUSTOM SOLUTION</div>
        <h3 class="lead-title">{{ title }}</h3>
        <p class="lead-text">{{ description }}</p>

        <div class="scene-tags" v-if="sceneTags.length > 0">
          <el-tag
            v-for="tag in sceneTags"
            :key="tag"
            type="info"
            effect="plain"
            round
          >
            {{ tag }}
          </el-tag>
        </div>

        <div class="lead-actions">
          <el-button type="primary" @click="goToAboutPage">查看关于页面</el-button>
          <el-button plain @click="goToAboutPage">了解自动化升级</el-button>
        </div>
      </div>

      <div class="capability-panel">
        <div class="capability-title">可继续升级的方向</div>
        <div class="capability-list">
          <div v-for="item in capabilityItems" :key="item.title" class="capability-item">
            <div class="capability-step">{{ item.title }}</div>
            <div class="capability-desc">{{ item.description }}</div>
          </div>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  title: {
    type: String,
    default: '这个功能还可以继续扩展成更高效的业务工具'
  },
  description: {
    type: String,
    default: '如果你希望把当前能力延伸为自动化处理、跨系统对接和更高效率的业务流程，可以进一步查看关于页面了解支持范围。'
  },
  sceneTags: {
    type: Array,
    default: () => []
  }
})

const router = useRouter()

const capabilityItems = computed(() => [
  {
    title: '自动化批处理',
    description: '把重复操作做成一键执行，减少手工整理、复制、校对和导出时间。'
  },
  {
    title: '系统能力对接',
    description: '可与 ERP、CRM、OA、WMS、财务系统、内部平台或数据库做数据联动。'
  },
  {
    title: '规则标准化',
    description: '把命名规则、审批逻辑、字段校验、模板输出等要求固化到工具里。'
  },
  {
    title: '效率持续提升',
    description: '围绕你的真实使用场景，继续叠加报表、通知、日志、权限和任务流能力。'
  }
])

const goToAboutPage = () => {
  router.push('/settings')
}
</script>

<style scoped>
.lead-card {
  margin-top: 24px;
  border: 1px solid #e7eef8;
  border-radius: 16px;
  background: linear-gradient(135deg, #f8fbff 0%, #ffffff 100%);
}

.lead-content {
  display: grid;
  grid-template-columns: 1.5fr 1fr;
  gap: 20px;
  align-items: stretch;
}

.lead-main,
.capability-panel {
  border-radius: 14px;
  padding: 20px;
  box-sizing: border-box;
}

.lead-main {
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid #ebf2fb;
}

.capability-panel {
  background: linear-gradient(180deg, #f5f9ff 0%, #eef5ff 100%);
  border: 1px solid #dfeafb;
}

.lead-label {
  margin-bottom: 8px;
  color: #409eff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 1px;
}

.lead-title {
  margin: 0 0 12px;
  color: #303133;
  font-size: 22px;
}

.lead-text {
  margin: 0;
  color: #606266;
  line-height: 1.8;
}

.scene-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 16px;
}

.lead-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 20px;
}

.capability-title {
  margin-bottom: 14px;
  color: #303133;
  font-size: 16px;
  font-weight: 600;
}

.capability-list {
  display: grid;
  gap: 12px;
}

.capability-item {
  padding: 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.86);
  border: 1px solid #e3ecfa;
}

.capability-step {
  margin-bottom: 6px;
  color: #303133;
  font-size: 14px;
  font-weight: 600;
}

.capability-desc {
  color: #606266;
  font-size: 13px;
  line-height: 1.7;
}

@media (max-width: 900px) {
  .lead-content {
    grid-template-columns: 1fr;
  }
}
</style>
