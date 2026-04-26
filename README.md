# Office Tool App

一个基于 `Python + pywebview + Vue 3` 的桌面办公工具箱项目，提供 Excel、PDF、图片和文件处理等常用能力，适合在本地环境中进行批量文件操作。

## 项目简介

本项目采用前后端分离结构：

- 前端：`Vue 3 + Vite + Element Plus`
- 后端：`Python`
- 桌面壳：`pywebview`

程序运行时，`main.py` 会创建桌面窗口并挂载 Python API：

- 开发模式下默认连接前端开发服务器 `http://localhost:5173`
- 当存在 `frontend/dist` 时，会自动加载本地构建后的前端页面

## 主要功能

### Excel 工具

- Excel / CSV 文件合并
- Excel 列提取
- Excel 文件拆分

### PDF 工具

- PDF 转图片
- PDF 合成
- PDF 拆分
- PDF 水印
- PDF 压缩
- PDF 加密 / 解密

### 图片工具

- 图片拆分
- 格式转换
- 图片压缩
- 尺寸调整
- 图片水印
- 图片裁剪
- 拼图排版
- 证件照处理
- 图片去背景
- 元数据处理

### 文件处理

- 批量创建文件夹
- 批量重命名
- 批量创建文件
- 文件整理归类
- 文件清单导出
- 按文件名提取文件

## 项目结构

```text
office-tool-app/
|-- backend/              # Python 后端 API
|   `-- api/              # Excel / PDF / 图片 / 文件处理接口
|-- frontend/             # Vue 3 前端
|   |-- src/
|   `-- package.json
|-- main.py               # pywebview 桌面应用入口
|-- requirements.txt      # Python 依赖
|-- build_exe.ps1         # Windows 打包脚本
`-- BUILD_EXE.md          # EXE 打包说明
```

## 环境要求

- Python 3.12+
- Node.js 18+ 或更高版本
- npm
- Windows 环境优先，当前项目也提供了 Windows EXE 打包脚本

## 安装依赖

### 1. 安装 Python 依赖

在项目根目录执行：

```powershell
pip install -r requirements.txt
```

### 2. 安装前端依赖

```powershell
cd frontend
npm install
```

## 开发运行

开发模式需要先启动前端，再启动 Python 桌面程序。

### 1. 启动前端开发服务器

```powershell
cd frontend
npm run dev
```

默认启动地址：

```text
http://localhost:5173
```

### 2. 启动桌面程序

回到项目根目录后执行：

```powershell
python main.py
```

启动后会打开一个桌面窗口，前端页面通过 `pywebview` 与 Python 后端接口通信。

## 生产模式运行

如果你希望不依赖前端开发服务器运行，可以先构建前端静态文件：

```powershell
cd frontend
npm run build
```

然后回到项目根目录执行：

```powershell
python main.py
```

此时程序会自动加载 `frontend/dist/index.html`。

## 打包为 Windows EXE

项目已提供一键打包脚本：

```powershell
.\build_exe.ps1
```

打包完成后输出文件位于：

```text
dist\OfficeToolkit\OfficeToolkit.exe
```

更详细的打包说明见：`BUILD_EXE.md`

## 依赖说明

后端主要依赖：

- `pywebview`
- `pandas`
- `openpyxl`
- `Pillow`
- `pdfplumber`
- `pypdf`
- `pypdfium2`
- `reportlab`
- `requests`
- `openai`

前端主要依赖：

- `vue`
- `vite`
- `element-plus`
- `vue-router`

## 说明

- 当前 AI 与设置相关接口已预留基础结构，但从现有代码看仍属于待完善状态
- 项目更偏向本地桌面工具场景，适合个人办公和文件批量处理
- 若首次运行失败，请先确认 Python 依赖和前端依赖均已安装完成

## 合作与承接

除当前办公工具项目外，也可承接各类定制软件开发相关合作，包括但不限于：

- 企业内部管理系统、办公系统、业务平台定制开发
- 桌面工具、Web 系统、管理后台、小程序、APP 等项目开发
- AI 工具接入、流程自动化、数据处理工具定制
- 现有系统功能扩展、重构优化、性能提升与界面升级

支持多种合作方式：

- 兼职协作开发
- 全职项目参与
- 阶段性交付
- 长期技术支持与维护

微信沟通可直接扫码：

![微信二维码](./fullstack_wechat_400x546.jpg)

如果你有软件开发、系统建设、效率工具落地或项目外包相关需求，欢迎进一步沟通。
