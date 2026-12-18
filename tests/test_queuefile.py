import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from ipoddrop.queuefile import parse_queue

SAMPLE = """DISCOVERY DOWNLOADS — paste each link into iPod Downloader.

=== F:\\_Discovery\\Darksynth ===
Carpenter Brut — Trilogy
https://www.youtube.com/playlist?list=PLrnz4iRZQNldupxG8vDDxFFtAQz9frAaw
GOST — Behemoth  [1 FILE, official upload]
https://www.youtube.com/watch?v=uabpbNswmlE

=== F:\\_Discovery\\Darkwave ===
Twin Tribes — Pendulum (for Shadows use https://www.youtube.com/watch?v=07aPXEJ-DCs instead)
https://www.youtube.com/playlist?list=OLAK5uy_nnWsg9nxSyi-6eO4tPFCL2noKe42BWfjQ
Pur:Pur — official channel
https://www.youtube.com/@purpurpeople
"""

LEGACY_SAMPLE = """=== Darksynth  →  F:\\_Discovery\\Darksynth ===
https://www.youtube.com/watch?v=uabpbNswmlE
"""


class ParseQueueTests(unittest.TestCase):
    def test_links_get_section_destination(self):
        items = parse_queue(SAMPLE)
        self.assertEqual(len(items), 4)
        self.assertEqual(items[0]["dest"], r"F:\_Discovery\Darksynth")
        self.assertEqual(items[2]["dest"], r"F:\_Discovery\Darkwave")
        self.assertEqual(items[3]["dest"], r"F:\_Discovery\Darkwave")
        self.assertEqual(items[3]["url"], "https://www.youtube.com/@purpurpeople")
        self.assertEqual(
            items[0]["url"],
            "https://www.youtube.com/playlist?list=PLrnz4iRZQNldupxG8vDDxFFtAQz9frAaw",
        )
        self.assertEqual(items[1]["url"], "https://www.youtube.com/watch?v=uabpbNswmlE")

    def test_description_line_with_inline_url_is_not_matched(self):
        items = parse_queue(SAMPLE)
        urls = [i["url"] for i in items]
        self.assertNotIn("https://www.youtube.com/watch?v=07aPXEJ-DCs", urls)

    def test_link_before_any_section_has_no_dest(self):
        items = parse_queue("https://www.youtube.com/watch?v=abc\n")
        self.assertEqual(items, [{"url": "https://www.youtube.com/watch?v=abc", "dest": None}])

    def test_arrow_variants_and_blank_lines(self):
        text = "=== A -> C:\\x ===\n\nhttps://youtu.be/1\n=== B → D:\\y ===\nhttps://youtu.be/2\n"
        items = parse_queue(text)
        self.assertEqual([i["dest"] for i in items], ["C:\\x", "D:\\y"])

    def test_legacy_genre_arrow_format_still_works(self):
        items = parse_queue(LEGACY_SAMPLE)
        self.assertEqual(items[0]["dest"], r"F:\_Discovery\Darksynth")

    def test_empty_text(self):
        self.assertEqual(parse_queue(""), [])


if __name__ == "__main__":
    unittest.main()
