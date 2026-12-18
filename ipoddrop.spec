import os
import sys

from PyInstaller.utils.hooks import collect_all

block_cipher = None

datas = []
binaries = []
hiddenimports = []

for pkg in ("yt_dlp", "customtkinter"):
    try:
        pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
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

deno_name = "deno.exe" if sys.platform == "win32" else "deno"
deno_path = os.environ.get(
    "IPODDROP_DENO", os.path.join(os.getcwd(), "deno-bin", deno_name)
)
if os.path.exists(deno_path):
    binaries.append((deno_path, "."))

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
    excludes=[],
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
    upx=False,
    console=False,
    icon="assets/icon.ico",
)
