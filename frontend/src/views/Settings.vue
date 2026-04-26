<template>
  <div class="about-page">
    <el-card class="hero-card" shadow="never">
      <div class="hero-content">
        <div class="hero-main">
          <div class="hero-label">ABOUT THE AUTHOR</div>
          <h2>关于作者</h2>
          <p class="hero-text">
            你好，我是一名专注于企业数字化落地的全栈开发，长期参与办公系统、办公工具和业务系统建设。
            同时也可承接 APP、小程序、AI 工具与企业内部平台等多类型项目开发。
            这个工具箱就是我在真实项目与日常效率场景中不断打磨出来的成果，希望帮你把重复工作变得更轻松。
          </p>
          <p class="hero-text">
            如果你正在寻找靠谱的技术合作伙伴，欢迎进一步沟通需求。我可以承接从方案梳理、原型设计、
            前后端开发到上线交付的一体化项目建设，也可以针对现有系统做功能升级、效率优化与 AI 能力接入。
          </p>

          <div class="hero-points">
            <div class="point-item">
              <strong>交付方向</strong>
              <span>办公系统、业务平台、APP、小程序、AI 工具</span>
            </div>
            <div class="point-item">
              <strong>合作方式</strong>
              <span>新项目定制、老系统重构、功能扩展、技术顾问支持</span>
            </div>
          </div>
        </div>

        <div class="qrcode-panel">
          <div class="qrcode-box">
            <div class="qrcode-placeholder">
              <img src="../assets/wechat_qrcode.png" style="max-width: 200px;" alt="微信二维码" />
            </div>
          </div>
          <div class="contact-mini">
            <div class="contact-mini-item">
              <span class="contact-mini-label">邮箱</span>
              <span class="contact-mini-value"><a href="mailto:2055144628@qq.com">2055144628@qq.com</a></span>
            </div>
            <div class="contact-mini-item">
              <span class="contact-mini-label">版本号</span>
              <span class="contact-mini-value">{{ appVersion }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">全栈开发</div>
          <div class="stat-label">覆盖前端、后端、移动端与部署上线</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">企业数字化</div>
          <div class="stat-label">聚焦办公流程、业务协同与效率优化</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">定制交付</div>
          <div class="stat-label">支持按实际场景设计、开发与持续迭代</div>
        </div>
      </div>
    </el-card>

    <div class="about-grid">
      <el-card class="section-card" shadow="hover">
        <template #header>
          <span>我能做什么</span>
        </template>
        <div class="tag-list">
          <el-tag>办公系统开发</el-tag>
          <el-tag>办公工具开发</el-tag>
          <el-tag>业务系统建设</el-tag>
          <el-tag>APP 开发</el-tag>
          <el-tag>小程序开发</el-tag>
          <el-tag>AI 工具开发</el-tag>
          <el-tag>管理后台搭建</el-tag>
          <el-tag>流程效率优化</el-tag>
          <el-tag>前后端一体化交付</el-tag>
        </div>
      </el-card>

      <el-card class="section-card" shadow="hover">
        <template #header>
          <span>适合合作的场景</span>
        </template>
        <ul class="feature-list">
          <li>企业内部办公平台、数据台账、审批流与权限管理系统建设</li>
          <li>Excel、PDF、图片、文件处理等高频办公工具定制开发</li>
          <li>APP、小程序、H5 页面及管理后台联动开发</li>
          <li>AI 助手、智能问答、流程自动化、知识库等 AI 工具落地</li>
          <li>销售、运营、财务、行政等业务流程数字化改造</li>
          <li>老系统功能迭代、界面重构、性能优化与体验升级</li>
        </ul>
      </el-card>
    </div>

    <el-card class="section-card" shadow="hover">
      <template #header>
        <span>常用技术栈</span>
      </template>
      <div class="stack-grid">
        <div class="stack-group">
          <div class="stack-title">前端技术</div>
          <div class="tag-list">
            <el-tag>HTML5</el-tag>
            <el-tag>CSS3</el-tag>
            <el-tag>JavaScript</el-tag>
            <el-tag>TypeScript</el-tag>
            <el-tag>Vue</el-tag>
            <el-tag>React</el-tag>
            <el-tag>Element Plus</el-tag>
            <el-tag>Vite</el-tag>
          </div>
        </div>

        <div class="stack-group">
          <div class="stack-title">后端技术</div>
          <div class="tag-list">
            <el-tag>Java</el-tag>
            <el-tag>Python</el-tag>
            <el-tag>Go</el-tag>
            <el-tag>Spring Boot</el-tag>
            <el-tag>Spring Cloud</el-tag>
            <el-tag>FastAPI</el-tag>
            <el-tag>Gin</el-tag>
            <el-tag>RESTful API</el-tag>
          </div>
        </div>

        <div class="stack-group">
          <div class="stack-title">移动端与小程序</div>
          <div class="tag-list">
            <el-tag>Swift</el-tag>
            <el-tag>UniApp</el-tag>
            <el-tag>微信小程序</el-tag>
            <el-tag>H5</el-tag>
            <el-tag>混合应用</el-tag>
          </div>
        </div>

        <div class="stack-group">
          <div class="stack-title">数据与部署运维</div>
          <div class="tag-list">
            <el-tag>MySQL</el-tag>
            <el-tag>Redis</el-tag>
            <el-tag>MongoDB</el-tag>
            <el-tag>Docker</el-tag>
            <el-tag>Nginx</el-tag>
            <el-tag>Linux</el-tag>
            <el-tag>1Panel</el-tag>
            <el-tag>宝塔面板</el-tag>
          </div>
        </div>
      </div>
    </el-card>

    <el-card class="contact-card" shadow="never">
      <template #header>
        <span>合作说明</span>
      </template>
      <p class="contact-text">
        如果你有项目想法、已有系统需要升级，或者想做一个真正能提升效率的办公工具、APP、小程序或 AI 应用，欢迎扫码联系我。
        无论是从 0 到 1 的系统建设，还是基于现有业务进行模块扩展，我都可以根据你的实际场景提供合适的技术方案与交付支持。
      </p>
      <div class="contact-methods">
        <div class="contact-method">
          <div class="contact-method-label">微信联系</div>
          <div class="contact-method-value">扫码添加，适合快速沟通需求</div>
        </div>
        <div class="contact-method">
          <div class="contact-method-label">邮箱联系</div>
          <div class="contact-method-value">2055144628@qq.com</div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import packageInfo from '../../package.json'

const appVersion = packageInfo.version || '0.0.0'
</script>

<style scoped>
.about-page {
  display: flex;
  flex-direction: column;
  gap: 22px;
}

.hero-card,
.contact-card {
  border: none;
}

.hero-card :deep(.el-card__body) {
  padding: 28px;
}

.hero-content {
  display: grid;
  grid-template-columns: 1.8fr 1fr;
  gap: 28px;
  align-items: stretch;
}

.hero-main {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.hero-label {
  color: #409eff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 1px;
  margin-bottom: 8px;
}

h2 {
  margin: 0 0 16px;
  font-size: 28px;
  color: #303133;
}

.hero-text,
.contact-text {
  margin: 0 0 12px;
  line-height: 1.8;
  color: #606266;
}

.hero-points {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 12px;
}

.point-item {
  padding: 16px 18px;
  border-radius: 12px;
  background: #f7faff;
  border: 1px solid #e4efff;
}

.point-item strong {
  display: block;
  margin-bottom: 8px;
  color: #303133;
  font-size: 15px;
}

.point-item span {
  color: #606266;
  line-height: 1.7;
  font-size: 14px;
}

.qrcode-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 20px;
  border-radius: 18px;
  background: linear-gradient(180deg, #f8fbff 0%, #eef5ff 100%);
}

.qrcode-box {
  width: 220px;
  height: 220px;
  padding: 12px;
  border-radius: 16px;
  background: linear-gradient(135deg, #ecf5ff, #f4f9ff);
  border: 1px dashed #409eff;
  box-sizing: border-box;
}

.qrcode-placeholder {
  width: 100%;
  height: 100%;
  border-radius: 12px;
  background-color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #909399;
  font-size: 14px;
}

.qrcode-tip {
  margin: 0;
  color: #909399;
  font-size: 13px;
  text-align: center;
}

.contact-mini {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.contact-mini-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  padding: 12px 14px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.9);
  border: 1px solid #e4eaf3;
  box-sizing: border-box;
}

.contact-mini-label,
.contact-method-label {
  color: #909399;
  font-size: 12px;
}

.contact-mini-value,
.contact-method-value {
  color: #303133;
  font-size: 14px;
  line-height: 1.7;
  word-break: break-all;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 22px;
}

.stat-card {
  padding: 18px 20px;
  border-radius: 14px;
  background: #ffffff;
  border: 1px solid #ebeef5;
  box-shadow: 0 6px 18px rgba(31, 35, 41, 0.05);
}

.stat-value {
  color: #303133;
  font-size: 18px;
  font-weight: 700;
  margin-bottom: 8px;
}

.stat-label {
  color: #606266;
  line-height: 1.7;
  font-size: 14px;
}

.about-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.section-card {
  border-radius: 16px;
}

.tag-list {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.stack-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}

.stack-group {
  padding: 18px;
  border-radius: 14px;
  background: #fafcff;
  border: 1px solid #edf1f7;
}

.stack-title {
  margin-bottom: 14px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.feature-list {
  margin: 0;
  padding-left: 18px;
  color: #606266;
  line-height: 1.9;
}

.contact-methods {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-top: 18px;
}

.contact-method {
  padding: 16px 18px;
  border-radius: 14px;
  background: #fafcff;
  border: 1px solid #e8eef7;
}

@media (max-width: 900px) {
  .hero-content,
  .about-grid,
  .stack-grid,
  .stats-grid,
  .hero-points,
  .contact-methods {
    grid-template-columns: 1fr;
  }

  .qrcode-box {
    width: 200px;
    height: 200px;
  }
}
</style>
