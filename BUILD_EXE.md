# Windows EXE 打包说明

## 前提

- 已安装 Python 3.12+
- 已安装 Node.js / npm

## 一键打包

在项目根目录执行：

```powershell
.\build_exe.ps1
```

## 输出位置

打包完成后，程序位于：

```text
dist\OfficeToolkit\OfficeToolkit.exe
```

## 说明

- 当前使用 `PyInstaller` 的 `one-dir` 模式，兼容性比单文件模式更稳。
- 脚本会自动安装依赖到项目内目录 `.\.packaging_vendor`，避免系统 Python 权限问题。
- 前端静态资源会随 `frontend/dist` 一起打入安装目录。
- 若后续需要自定义图标、版本信息、安装包或单文件版，可在 `office-tool-app.spec` 基础上继续扩展。
