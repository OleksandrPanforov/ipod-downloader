import os
import queue
import threading

import yt_dlp

from .options import build_ydl_opts

WORKER_COUNT = 3


class CancelledError(Exception):
    pass


class Downloader:
    def __init__(self, workers=WORKER_COUNT):
        self._jobs = queue.Queue()
        self._events = queue.Queue()
        self._cancel = threading.Event()
        self._local = threading.local()
        self._workers = [
            threading.Thread(target=self._run, daemon=True) for _ in range(workers)
        ]
        for worker in self._workers:
            worker.start()

    def submit(self, url, dest_dir, codec="m4a", quality=None):
        self._cancel.clear()
        self._jobs.put(
            {"url": url, "dest_dir": dest_dir, "codec": codec, "quality": quality}
        )
        self._events.put(("queued", url))

    def stop(self):
        self._cancel.set()

    def events(self):
        return self._events

    def _log(self, msg):
        self._events.put(("log", str(msg)))

    def _progress(self, d):
        if self._cancel.is_set():
            raise CancelledError("stopped by user")
        status = d.get("status")
        info = d.get("info_dict") or {}
        if status == "finished":
            self._local.finished += 1
        if status in ("downloading", "finished"):
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            pct = (done / total * 100) if total else (100.0 if status == "finished" else 0.0)
            self._events.put((
                "progress",
                {
                    "pct": pct,
                    "speed": d.get("_speed_str", ""),
                    "eta": d.get("_eta_str", ""),
                    "done": done,
                    "total": total,
                    "index": info.get("playlist_index"),
                    "count": info.get("playlist_count"),
                    "title": info.get("title") or os.path.basename(d.get("filename", "")),
                    "url": getattr(self._local, "url", ""),
                    "processing": status == "finished",
                },
            ))

    def _run(self):
        self._local.url = ""
        self._local.finished = 0
        self._local.errors = 0
        while True:
            job = self._jobs.get()
            if job is None:
                return
            url = job["url"]
            self._local.url = url
            self._local.finished = 0
            self._local.errors = 0
            self._events.put(("status", url, "downloading"))
            try:
                opts = build_ydl_opts(
                    job["dest_dir"],
                    job["codec"],
                    job["quality"],
                    progress_hooks=[self._progress],
                    logger=self,
                )
                with yt_dlp.YoutubeDL(opts) as ydl:
                    ydl.download([url])
                if self._local.errors and self._local.finished:
                    state = "partial"
                elif self._local.errors:
                    state = "fail"
                else:
                    state = "done"
                self._events.put(("status", url, state))
            except CancelledError:
                self._events.put(("status", url, "cancelled"))
            except Exception as exc:
                self._log(f"error: {exc}")
                self._events.put(("status", url, "fail"))

    def debug(self, msg):
        self._log(str(msg))

    def warning(self, msg):
        self._log(f"warning: {msg}")

    def error(self, msg):
        self._local.errors = getattr(self._local, "errors", 0) + 1
        self._log(f"error: {msg}")
