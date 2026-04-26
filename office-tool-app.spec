# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)


project_root = Path.cwd().resolve()
frontend_dist = project_root / 'frontend' / 'dist'
backend_root = project_root / 'backend'

sys.path.insert(0, str(project_root))
sys.path.insert(0, str(backend_root))

if not frontend_dist.exists():
    raise SystemExit('frontend/dist 不存在，请先执行前端构建')

datas = [
    (str(frontend_dist), 'frontend/dist'),
]
datas += collect_data_files('webview')
datas += collect_data_files('pypdfium2')
datas += collect_data_files('PIL')
datas += collect_data_files('reportlab')

binaries = []
binaries += collect_dynamic_libs('webview')
binaries += collect_dynamic_libs('pypdfium2')
binaries += collect_dynamic_libs('PIL')

hiddenimports = []
hiddenimports += collect_submodules('api')
hiddenimports += collect_submodules('webview')
hiddenimports += collect_submodules('pypdfium2')
hiddenimports += collect_submodules('PIL')

a = Analysis(
    [str(project_root / 'main.py')],
    pathex=[str(project_root), str(backend_root)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='OfficeToolkit',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='OfficeToolkit',
)
