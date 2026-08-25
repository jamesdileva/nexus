# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Nexus desktop sidecar.

Build-time only (docs/integration.md section 3.6). Build from backend/ with:

    pyinstaller nexus-backend.spec --noconfirm --clean

Output: dist/nexus-backend.exe (never committed).
"""

from PyInstaller.utils.hooks import collect_submodules

a = Analysis(
    ["entry_desktop.py"],
    pathex=["."],
    binaries=[],
    datas=[("app/data", "app/data")],
    hiddenimports=[
        "app.main",
        # uvicorn resolves loops/protocols/lifespan via dynamic imports that
        # static analysis cannot see; collect every submodule up front.
        *collect_submodules("uvicorn"),
        "sqlmodel",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="nexus-backend",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
