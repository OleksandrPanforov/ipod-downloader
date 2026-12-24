import os
import sys

SUPPORTED_CODECS = ("m4a", "mp3")
DEFAULT_QUALITY = {"m4a": "256", "mp3": "320"}


def normalize_codec(codec):
    codec = (codec or "m4a").strip().lower()
    if codec not in SUPPORTED_CODECS:
        raise ValueError(
            f"Unsupported codec {codec!r}; expected one of {', '.join(SUPPORTED_CODECS)}"
        )
    return codec


def default_quality(codec):
    return DEFAULT_QUALITY[normalize_codec(codec)]


def ffmpeg_exe():
    if getattr(sys, "frozen", False):
        candidate = os.path.join(getattr(sys, "_MEIPASS", ""), "ffmpeg.exe")
        if os.path.exists(candidate):
            return candidate
    return "ffmpeg"


def build_ydl_opts(dest_dir, codec="m4a", quality=None, progress_hooks=None, logger=None):
    codec = normalize_codec(codec)
    quality = quality or default_quality(codec)
    dest_dir = os.path.abspath(os.path.expanduser(dest_dir))
    opts = {
        "format": "bestaudio/best",
        "paths": {"home": dest_dir},
        "outtmpl": {"default": "%(title)s [%(id)s].%(ext)s"},
        "writethumbnail": True,
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": codec, "preferredquality": quality},
            {"key": "FFmpegMetadata", "add_metadata": True},
            {"key": "EmbedThumbnail"},
        ],
        "noplaylist": False,
        "ignoreerrors": "only_download",
        "no_warnings": True,
        "quiet": True,
    }
    if progress_hooks:
        opts["progress_hooks"] = list(progress_hooks)
    if logger is not None:
        opts["logger"] = logger
    return opts
