from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("locale_feed_check.py")
ORIGIN = "https://example.test"
PAGE = ORIGIN + "/pt/blog/"
FEED = ORIGIN + "/pt/rss.xml"
ITEM = ORIGIN + "/pt/blog/um/"
OTHER = ORIGIN + "/blog/one/"


class CLI(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=SCRIPT.parent)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def run_audit(self, href="../rss.xml", items=(ITEM,), feed=None, base=""):
        head = f'{base}<link rel="alternate" type="application/rss+xml" href="{href}">'
        page = self.root / "index.html"
        page.write_text(f"<html><head>{head}</head><body></body></html>", encoding="utf-8")
        rss = self.root / "rss.xml"
        if feed is None:
            elements = "".join(f"<item><link>{link}</link></item>" for link in items)
            feed = f'<rss version="2.0"><channel>{elements}</channel></rss>'
        rss.write_text(feed, encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(page), str(rss), "--page-url", PAGE,
             "--feed-url", FEED, "--item", ITEM],
            text=True, capture_output=True, check=False
        )

    def test_valid_relative_link(self):
        self.assertEqual(self.run_audit().returncode, 0)

    def test_wrong_default_discovery(self):
        got = self.run_audit(href="/rss.xml")
        self.assertEqual(got.returncode, 1)
        self.assertIn("Expected RSS discovery link", got.stdout)

    def test_wrong_default_item(self):
        got = self.run_audit(items=(OTHER,))
        self.assertEqual(got.returncode, 1)
        self.assertIn(f"Unexpected 1x: {OTHER}", got.stdout)
        self.assertIn(f"Missing 1x: {ITEM}", got.stdout)

    def test_duplicate(self):
        self.assertIn(f"Unexpected 1x: {ITEM}", self.run_audit(items=(ITEM, ITEM)).stdout)

    def test_malformed_feed(self):
        self.assertEqual(self.run_audit(feed="<rss").returncode, 2)

    def test_empty_channel_flags_missing_post(self):
        self.assertEqual(self.run_audit(items=()).returncode, 1)

    def test_base_href_follows_browser_resolution(self):
        self.assertEqual(self.run_audit(href="rss.xml", base='<base href="/pt/">').returncode, 0)

    def test_incomplete_items(self):
        self.assertEqual(self.run_audit(feed='<rss version="2.0"><channel><item/></channel></rss>').returncode, 2)


if __name__ == "__main__":
    unittest.main()
