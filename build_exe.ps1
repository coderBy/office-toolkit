$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $ProjectRoot "frontend"
$SpecFile = Join-Path $ProjectRoot "office-tool-app.spec"
$VendorDir = Join-Path $ProjectRoot ".packaging_vendor"

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "[1/5] 准备本地打包依赖目录..."
if (-not (Test-Path $VendorDir)) {
  New-Item -ItemType Directory -Path $VendorDir | Out-Null
}

Write-Host "[2/5] 安装 Python 打包依赖..."
py -3 -m pip install --target $VendorDir -r (Join-Path $ProjectRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
py -3 -m pip install --target $VendorDir pyinstaller
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[3/5] 构建前端资源..."
Set-Location $FrontendDir
npm run build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[4/5] 执行 PyInstaller 打包..."
Set-Location $ProjectRoot
$env:PYTHONPATH = $VendorDir
py -3 -m PyInstaller $SpecFile --noconfirm --clean
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "[5/5] 打包完成"
Write-Host "输出目录: $(Join-Path $ProjectRoot 'dist\\OfficeToolkit')"
