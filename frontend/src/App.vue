<template>
  <el-container class="layout-container">
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="logo-container" :class="{ 'is-collapse': isCollapse }">
        <el-icon class="logo-icon" color="#409EFF" :size="24"><Platform /></el-icon>
        <span v-show="!isCollapse" class="logo-text">办公工具箱</span>
      </div>
      
      <el-scrollbar>
        <el-menu
          router
          :default-active="activeMenu"
          class="el-menu-vertical"
          :collapse="isCollapse"
          :collapse-transition="false"
          unique-opened
        >
          <!-- Excel 工具模块 -->
          <el-sub-menu index="excel">
            <template #title>
              <el-icon><DataLine /></el-icon>
              <span>Excel 工具</span>
            </template>
            <el-menu-item index="/excel/merge">文件合并</el-menu-item>
            <el-menu-item index="/excel/extract">列提取</el-menu-item>
            <el-menu-item index="/excel/split">文件拆分</el-menu-item>
          </el-sub-menu>

          <!-- PDF 工具模块 -->
          <el-sub-menu index="pdf">
            <template #title>
              <el-icon><Document /></el-icon>
              <span>PDF 工具</span>
            </template>
            <el-menu-item index="/pdf/to-image">PDF 转图片</el-menu-item>
            <el-menu-item index="/pdf/merge">PDF 合成</el-menu-item>
            <el-menu-item index="/pdf/split">PDF 拆分</el-menu-item>
            <el-menu-item index="/pdf/watermark">PDF 水印</el-menu-item>
            <el-menu-item index="/pdf/compress">PDF 压缩</el-menu-item>
            <el-menu-item index="/pdf/security">PDF 加密/解密</el-menu-item>
          </el-sub-menu>

          <!-- 图片工具模块 -->
          <el-sub-menu index="image">
            <template #title>
              <el-icon><Picture /></el-icon>
              <span>图片工具</span>
            </template>
            <el-menu-item index="/image/split">图片拆分</el-menu-item>
            <el-menu-item index="/image/convert">格式转换</el-menu-item>
            <el-menu-item index="/image/compress">图片压缩</el-menu-item>
            <el-menu-item index="/image/resize">尺寸调整</el-menu-item>
            <el-menu-item index="/image/watermark">图片水印</el-menu-item>
            <el-menu-item index="/image/crop">图片裁剪</el-menu-item>
            <el-menu-item index="/image/collage">拼图排版</el-menu-item>
            <el-menu-item index="/image/id-photo">证件照</el-menu-item>
            <el-menu-item index="/image/remove-background">去背景</el-menu-item>
            <el-menu-item index="/image/metadata">元数据处理</el-menu-item>
          </el-sub-menu>

          <!-- 文件处理模块 -->
          <el-sub-menu index="file">
            <template #title>
              <el-icon><FolderOpened /></el-icon>
              <span>文件处理</span>
            </template>
            <el-menu-item index="/file/create-folders">批量创建文件夹</el-menu-item>
            <el-menu-item index="/file/rename">批量重命名</el-menu-item>
            <el-menu-item index="/file/create-files">批量创建文件</el-menu-item>
            <el-menu-item index="/file/organize">文件整理归类</el-menu-item>
            <el-menu-item index="/file/manifest">文件清单导出</el-menu-item>
            <el-menu-item index="/file/collect-by-name">按文件名提取</el-menu-item>
          </el-sub-menu>

       

          <!-- 关于作者 -->
          <el-menu-item index="/settings">
            <el-icon><ChatDotRound /></el-icon>
            <template #title>关于</template>
          </el-menu-item>
        </el-menu>
      </el-scrollbar>
    </el-aside>

    <el-container class="main-container">
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="toggleCollapse" :size="20">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/" class="breadcrumb">
            <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentRouteName }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
      </el-header>
      
      <el-main class="content-wrapper">
        <div class="content-box">
          <router-view v-slot="{ Component }">
            <transition name="fade-transform" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </div>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  Platform,
  DataLine,
  Picture,
  Document,
  FolderOpened,
  ChatDotRound,
  Fold,
  Expand
} from '@element-plus/icons-vue'

const route = useRoute()
const isCollapse = ref(false)

const toggleCollapse = () => {
  isCollapse.value = !isCollapse.value
}

// 高亮当前菜单
const activeMenu = computed(() => {
  return route.path
})

// 简易面包屑名称获取
const currentRouteName = computed(() => {
  const pathMap = {
    '/excel/merge': 'Excel 文件合并',
    '/excel/extract': 'Excel 列提取',
    '/excel/split': 'Excel 文件拆分',
    '/image/split': '图片拆分',
    '/image/convert': '图片格式转换',
    '/image/compress': '图片压缩',
    '/image/resize': '图片尺寸调整',
    '/image/watermark': '图片水印',
    '/image/crop': '图片裁剪',
    '/image/collage': '拼图排版',
    '/image/id-photo': '证件照',
    '/image/remove-background': '图片去背景',
    '/image/metadata': '图片元数据处理',
    '/pdf/to-image': 'PDF 转图片',
    '/pdf/merge': 'PDF 合成',
    '/pdf/split': 'PDF 拆分',
    '/pdf/watermark': 'PDF 水印',
    '/pdf/compress': 'PDF 压缩',
    '/pdf/security': 'PDF 加密/解密',
    '/file/create-folders': '批量创建文件夹',
    '/file/rename': '批量重命名',
    '/file/create-files': '批量创建文件',
    '/file/organize': '文件整理归类',
    '/file/manifest': '文件清单导出',
    '/file/collect-by-name': '按文件名提取',
    '/ai': 'AI 助手',
    '/settings': '关于'
  }
  return pathMap[route.path] || '工具'
})
</script>

<style>
/* 全局基础样式 */
html, body, #app {
  margin: 0;
  padding: 0;
  height: 100%;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB',
  'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
  background-color: #f0f2f5;
}

.layout-container {
  height: 100vh;
  overflow: hidden;
}

/* 侧边栏样式 */
.sidebar {
  background-color: #ffffff;
  border-right: 1px solid #e6e6e6;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  box-shadow: 2px 0 8px 0 rgba(29,35,41,.05);
  z-index: 10;
}

.logo-container {
  height: 60px;
  display: flex;
  align-items: center;
  padding: 0 20px;
  overflow: hidden;
  white-space: nowrap;
  border-bottom: 1px solid #f0f2f5;
}

.logo-container.is-collapse {
  padding: 0;
  justify-content: center;
}

.logo-icon {
  margin-right: 12px;
}

.logo-container.is-collapse .logo-icon {
  margin-right: 0;
}

.logo-text {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.el-menu-vertical {
  border-right: none;
}

.el-menu-vertical:not(.el-menu--collapse) {
  width: 220px;
}

/* 主内容区样式 */
.main-container {
  display: flex;
  flex-direction: column;
}

.header {
  height: 60px;
  background-color: #ffffff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  box-shadow: 0 1px 4px rgba(0,21,41,.08);
  z-index: 9;
}

.header-left {
  display: flex;
  align-items: center;
}

.collapse-btn {
  cursor: pointer;
  margin-right: 20px;
  color: #606266;
}

.collapse-btn:hover {
  color: #409EFF;
}

.breadcrumb {
  font-size: 14px;
}

.content-wrapper {
  padding: 20px;
  background-color: #f0f2f5;
  box-sizing: border-box;
}

.content-box {
  background-color: transparent;
  min-height: calc(100vh - 100px);
  border-radius: 4px;
}

/* 路由切换动画 */
.fade-transform-leave-active,
.fade-transform-enter-active {
  transition: all 0.3s;
}

.fade-transform-enter-from {
  opacity: 0;
  transform: translateX(-30px);
}

.fade-transform-leave-to {
  opacity: 0;
  transform: translateX(30px);
}
</style>
