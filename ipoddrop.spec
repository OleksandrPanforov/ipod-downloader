import os
import sys

from PyInstaller.utils.hooks import collect_all

block_cipher = None

datas = []
binaries = []
hiddenimports = []

try:
    pkg_datas, pkg_binaries, pkg_hidden = collect_all("yt_dlp")
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden
except Exception:
    pass

ffmpeg_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
ffmpeg_path = os.environ.get(
    "IPODDROP_FFMPEG", os.path.join(os.getcwd(), "ffmpeg-bin", ffmpeg_name)
)
if os.path.exists(ffmpeg_path):
    binaries.append((ffmpeg_path, "."))

if os.path.exists("assets/icon.ico"):
    datas.append(("assets/icon.ico", "assets"))

a = Analysis(
    ["main.py"],
    pathex=[".", "src"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["unittest", "pydoc", "doctest", "lib2to3", "distutils", "test"],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="IpodDownloader",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon="assets/icon.ico",
)
