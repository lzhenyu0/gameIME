# -*- mode: python ; coding: utf-8 -*-

"""PyInstaller 精简配置。

当前程序只使用 QtCore、QtGui、QtWidgets 和 Windows 平台插件。默认 PyInstaller
会把 Qt 图片插件、虚拟键盘、QML/Quick、PDF、网络/TLS、翻译等资源一并收集，
这些资源会显著放大单文件 exe 体积。
"""

from pathlib import Path

# PyInstaller 把 SPECPATH 设为 spec 所在目录，也就是 scripts。
PROJECT_ROOT = Path(SPECPATH).parent
ENTRY_SCRIPT = str(PROJECT_ROOT / "src" / "gameime" / "app.py")
SOURCE_PATH = str(PROJECT_ROOT / "src")

PYINSTALLER_EXCLUDED_MODULES = [
    "PySide6.QtNetwork",
    "PySide6.QtOpenGL",
    "PySide6.QtPdf",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtSvg",
    "PySide6.QtVirtualKeyboard",
]

EXCLUDED_QT_EXACT = {
    "libcrypto-3.dll",
    "libssl-3.dll",
    "PySide6\\opengl32sw.dll",
    "PySide6\\Qt6Network.dll",
    "PySide6\\Qt6OpenGL.dll",
    "PySide6\\Qt6Pdf.dll",
    "PySide6\\Qt6Qml.dll",
    "PySide6\\Qt6QmlMeta.dll",
    "PySide6\\Qt6QmlModels.dll",
    "PySide6\\Qt6QmlWorkerScript.dll",
    "PySide6\\Qt6Quick.dll",
    "PySide6\\Qt6Svg.dll",
    "PySide6\\Qt6VirtualKeyboard.dll",
    "PySide6\\QtNetwork.pyd",
}

EXCLUDED_QT_PREFIXES = (
    "PySide6\\plugins\\generic\\",
    "PySide6\\plugins\\iconengines\\",
    "PySide6\\plugins\\imageformats\\",
    "PySide6\\plugins\\networkinformation\\",
    "PySide6\\plugins\\platforminputcontexts\\",
    "PySide6\\plugins\\tls\\",
    "PySide6\\translations\\",
)

EXCLUDED_QT_PLATFORM_PLUGINS = {
    "PySide6\\plugins\\platforms\\qdirect2d.dll",
    "PySide6\\plugins\\platforms\\qminimal.dll",
    "PySide6\\plugins\\platforms\\qoffscreen.dll",
}


def _normalize_toc_name(entry):
    return entry[0].replace("/", "\\")


def _is_excluded_qt_payload(entry):
    name = _normalize_toc_name(entry)
    return (
        name in EXCLUDED_QT_EXACT
        or name in EXCLUDED_QT_PLATFORM_PLUGINS
        or any(name.startswith(prefix) for prefix in EXCLUDED_QT_PREFIXES)
    )


a = Analysis(
    [ENTRY_SCRIPT],
    pathex=[SOURCE_PATH],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=PYINSTALLER_EXCLUDED_MODULES,
    noarchive=False,
    optimize=1,
)
a.binaries = [entry for entry in a.binaries if not _is_excluded_qt_payload(entry)]
a.datas = [entry for entry in a.datas if not _is_excluded_qt_payload(entry)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="gameime",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
