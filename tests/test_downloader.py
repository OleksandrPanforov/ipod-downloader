import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ipoddrop import downloader as dl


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

    def tearDown(self):
        dl.yt_dlp.YoutubeDL = self._orig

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


if __name__ == "__main__":
    unittest.main()
