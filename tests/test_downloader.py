import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ipoddrop import downloader as dl
from ipoddrop.options import ffmpeg_exe


class FakeYDL:
    def __init__(self, opts):
        self.opts = opts

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def download(self, urls):
        url = urls[0]
        hook = self.opts["progress_hooks"][0]
        logger = self.opts["logger"]
        if "fail" in url:
            logger.error("boom")
            return
        if "partial" in url:
            logger.error("one entry failed")
        hook({
            "status": "downloading",
            "downloaded_bytes": 50,
            "total_bytes": 100,
            "info_dict": {"title": "Some Song", "playlist_index": 1, "playlist_count": 2},
        })
        hook({"status": "finished", "filename": "x.m4a", "info_dict": {"title": "Some Song"}})


class DownloaderTests(unittest.TestCase):
    def setUp(self):
        self._orig = dl.yt_dlp.YoutubeDL
        dl.yt_dlp.YoutubeDL = FakeYDL
        self._orig_verify = dl.Downloader._verify_outputs
        dl.Downloader._verify_outputs = lambda self, dest, start: []

    def tearDown(self):
        dl.yt_dlp.YoutubeDL = self._orig
        dl.Downloader._verify_outputs = self._orig_verify

    def _collect_states(self, d, expected, timeout=10):
        states = {}
        progress_urls = set()
        end = time.time() + timeout
        while time.time() < end and len(states) < expected:
            try:
                ev = d.events().get(timeout=0.2)
            except Exception:
                continue
            if ev[0] == "status" and ev[2] != "downloading":
                states[ev[1]] = ev[2]
            elif ev[0] == "progress":
                progress_urls.add(ev[1].get("url"))
        return states, progress_urls

    def test_done_partial_fail_states(self):
        d = dl.Downloader(workers=3)
        urls = ["http://x/done", "http://x/partial", "http://x/fail"]
        for u in urls:
            d.submit(u, "/tmp")
        states, progress_urls = self._collect_states(d, len(urls))
        self.assertEqual(states.get("http://x/done"), "done")
        self.assertEqual(states.get("http://x/partial"), "partial")
        self.assertEqual(states.get("http://x/fail"), "fail")
        self.assertTrue(progress_urls)

    def test_parallel_queue_all_complete(self):
        d = dl.Downloader(workers=3)
        urls = [f"http://x/done{i}" for i in range(6)]
        for u in urls:
            d.submit(u, "/tmp")
        states, _ = self._collect_states(d, len(urls))
        self.assertEqual(len(states), 6)
        self.assertTrue(all(s == "done" for s in states.values()))


class FinalStateTests(unittest.TestCase):
    def test_done(self):
        self.assertEqual(dl.final_state(3, 0, 0), "done")

    def test_partial_on_errors(self):
        self.assertEqual(dl.final_state(3, 1, 0), "partial")

    def test_partial_on_corrupt(self):
        self.assertEqual(dl.final_state(3, 0, 1), "partial")

    def test_fail_when_nothing_good(self):
        self.assertEqual(dl.final_state(0, 2, 0), "fail")
        self.assertEqual(dl.final_state(1, 0, 1), "fail")


class FFmpegExeTests(unittest.TestCase):
    def test_falls_back_to_path_when_not_frozen(self):
        self.assertEqual(ffmpeg_exe(), "ffmpeg")


if __name__ == "__main__":
    unittest.main()
