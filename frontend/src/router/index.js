import { createRouter, createWebHashHistory } from 'vue-router'

// 动态导入以支持代码分割
const ExcelMerge = () => import('../views/ExcelMerge.vue')
const ExcelExtract = () => import('../views/ExcelExtract.vue')
const ExcelSplit = () => import('../views/ExcelSplit.vue')
const ImageTool = () => import('../views/ImageTool.vue')
const PdfTool = () => import('../views/PdfTool.vue')
const FileTool = () => import('../views/FileTool.vue')
const AiTool = () => import('../views/AiTool.vue')
const Settings = () => import('../views/Settings.vue')

const routes = [
  { path: '/', redirect: '/excel/merge' },
  { path: '/excel/merge', component: ExcelMerge },
  { path: '/excel/extract', component: ExcelExtract },
  { path: '/excel/split', component: ExcelSplit },
  { path: '/image/split', component: ImageTool },
  { path: '/image/convert', component: ImageTool },
  { path: '/image/compress', component: ImageTool },
  { path: '/image/resize', component: ImageTool },
  { path: '/image/watermark', component: ImageTool },
  { path: '/image/crop', component: ImageTool },
  { path: '/image/collage', component: ImageTool },
  { path: '/image/id-photo', component: ImageTool },
  { path: '/image/remove-background', component: ImageTool },
  { path: '/image/metadata', component: ImageTool },
  { path: '/pdf/merge', component: PdfTool },
  { path: '/pdf/split', component: PdfTool },
  { path: '/pdf/watermark', component: PdfTool },
  { path: '/pdf/compress', component: PdfTool },
  { path: '/pdf/security', component: PdfTool },
  { path: '/pdf/to-image', component: PdfTool },
  { path: '/file/create-folders', component: FileTool },
  { path: '/file/rename', component: FileTool },
  { path: '/file/create-files', component: FileTool },
  { path: '/file/organize', component: FileTool },
  { path: '/file/manifest', component: FileTool },
  { path: '/file/collect-by-name', component: FileTool },
  { path: '/ai', component: AiTool },
  { path: '/settings', component: Settings }
]

const router = createRouter({
  // Use Hash history for file:// protocol compatibility in pywebview
  history: createWebHashHistory(),
  routes
})

export default router
