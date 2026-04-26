<template>
  <div class="ai-tool">
    <el-card class="box-card">
      <template #header>
        <div class="card-header">
          <span>AI 工具</span>
        </div>
      </template>

      <el-alert title="面向客户的 AI 能力入口" type="info" :closable="false" class="instruction-alert">
        <template #default>
          <div class="instruction-content">
            <p><strong>当前定位：</strong>提供 AI 助手与智能化能力入口，适合作为后续业务系统的智能模块雏形。</p>
            <p><strong>可扩展方向：</strong>知识库问答、内容生成、流程自动化、数据分析助手、客服机器人等。</p>
            <p><strong>落地方式：</strong>可按企业流程、角色权限、私有数据和现有系统对接方式做定制开发。</p>
          </div>
        </template>
      </el-alert>

      <LeadCaptureCard
        title="如果你正在评估 AI 定制项目，可以从这里开始沟通"
        description="无论你想做 AI 助手、知识库问答、业务 Copilot，还是把 AI 接到现有办公系统、小程序、APP 或后台里，都可以基于你的场景继续做定制开发。"
        :scene-tags="['AI 助手', '知识库问答', '流程自动化', '企业智能应用']"
      />
    </el-card>
  </div>
</template>
<script setup>
import LeadCaptureCard from '../components/LeadCaptureCard.vue'
</script>

<style scoped>
.ai-tool {
  padding-bottom: 24px;
}

.box-card {
  border: none;
  border-radius: 12px;
  box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
}

.card-header {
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
</style>
