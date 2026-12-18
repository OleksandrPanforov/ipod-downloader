import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ipoddrop.options import build_ydl_opts, default_quality, normalize_codec


class NormalizeCodecTests(unittest.TestCase):
    def test_default_is_m4a(self):
        self.assertEqual(normalize_codec(None), "m4a")

    def test_case_insensitive(self):
        self.assertEqual(normalize_codec("M4A"), "m4a")
        self.assertEqual(normalize_codec(" MP3 "), "mp3")

    def test_invalid_codec_raises(self):
        with self.assertRaises(ValueError):
            normalize_codec("flac")

    def test_default_quality(self):
        self.assertEqual(default_quality("m4a"), "256")
        self.assertEqual(default_quality("mp3"), "320")


class BuildOptsTests(unittest.TestCase):
    def test_m4a_defaults(self):
        opts = build_ydl_opts("/tmp/music")
        pp = opts["postprocessors"]
        self.assertEqual(pp[0]["key"], "FFmpegExtractAudio")
        self.assertEqual(pp[0]["preferredcodec"], "m4a")
        self.assertEqual(pp[0]["preferredquality"], "256")

    def test_mp3(self):
        opts = build_ydl_opts("/tmp/music", codec="mp3")
        pp = opts["postprocessors"]
        self.assertEqual(pp[0]["preferredcodec"], "mp3")
        self.assertEqual(pp[0]["preferredquality"], "320")

    def test_postprocessor_order(self):
        opts = build_ydl_opts("/tmp/music")
        keys = [p["key"] for p in opts["postprocessors"]]
        self.assertEqual(keys, ["FFmpegExtractAudio", "FFmpegMetadata", "EmbedThumbnail"])

    def test_dest_dir_is_absolute_home_path(self):
        dest = os.path.join("~", "somewhere")
        opts = build_ydl_opts(dest)
        self.assertEqual(opts["paths"]["home"], os.path.abspath(os.path.expanduser(dest)))
        self.assertTrue(os.path.isabs(opts["paths"]["home"]))

    def test_outtmpl_keeps_title_and_id(self):
        opts = build_ydl_opts("/tmp/music")
        self.assertIn("%(title)s", opts["outtmpl"]["default"])
        self.assertIn("%(id)s", opts["outtmpl"]["default"])

    def test_playlists_and_channels_allowed(self):
        opts = build_ydl_opts("/tmp/music")
        self.assertFalse(opts["noplaylist"])
        self.assertEqual(opts["format"], "bestaudio/best")

    def test_quality_override(self):
        opts = build_ydl_opts("/tmp/music", codec="m4a", quality="192")
        self.assertEqual(opts["postprocessors"][0]["preferredquality"], "192")

    def test_hooks_and_logger_attached(self):
        def hook(_d):
            pass

        class Logger:
            pass

        opts = build_ydl_opts("/tmp/music", progress_hooks=[hook], logger=Logger())
        self.assertEqual(opts["progress_hooks"], [hook])
        self.assertIsInstance(opts["logger"], Logger)

    def test_invalid_codec_raises(self):
        with self.assertRaises(ValueError):
            build_ydl_opts("/tmp/music", codec="ogg")

    def test_no_js_runtimes_when_not_frozen(self):
        opts = build_ydl_opts("/tmp/music")
        self.assertNotIn("js_runtimes", opts)

    def test_js_runtimes_points_at_bundled_deno_when_frozen(self):
        with tempfile.TemporaryDirectory() as tmp:
            deno = os.path.join(tmp, "deno.exe")
            open(deno, "w").close()
            with mock.patch.object(sys, "frozen", True, create=True), \
                 mock.patch.object(sys, "_MEIPASS", tmp, create=True):
                opts = build_ydl_opts("/tmp/music")
            self.assertEqual(opts["js_runtimes"], {"deno": {"path": deno}})


if __name__ == "__main__":
    unittest.main()
