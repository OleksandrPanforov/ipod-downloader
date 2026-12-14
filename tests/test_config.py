import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ipoddrop.config import config_path, default_dest, load_last_dest, save_last_dest


class ConfigTests(unittest.TestCase):
    def test_default_dest_is_music_folder(self):
        self.assertEqual(
            default_dest(), os.path.join(os.path.expanduser("~"), "Music")
        )

    def test_load_returns_none_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(load_last_dest(tmp))

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = os.path.join(tmp, "My Music")
            save_last_dest(dest, tmp)
            self.assertEqual(load_last_dest(tmp), dest)
            self.assertTrue(os.path.isfile(config_path(tmp)))

    def test_load_tolerates_corrupt_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.dirname(config_path(tmp)), exist_ok=True)
            with open(config_path(tmp), "w") as fh:
                fh.write("not json{")
            self.assertIsNone(load_last_dest(tmp))


if __name__ == "__main__":
    unittest.main()
