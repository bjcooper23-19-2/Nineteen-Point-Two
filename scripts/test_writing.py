from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.error import HTTPError
from writing import FEED, FEED_LIMIT, HOST, START, END, feed_error_details, main, update


def feed(numbers):
    return ("<rss><channel>" + "".join(
        f"""<item><title>Test &amp; {i}</title><link>https://{HOST}/p/post-{i}?x=y</link>
        <pubDate>{i:02} Dec 2026 10:00:00 +0000</pubDate>
        <description><![CDATA[<p>Summary</p><script>example</script>]]></description>
        <enclosure type="image/jpeg" url="https://substackcdn.com/{i}"/></item>"""
        for i in numbers) + "</channel></rss>").encode()


class Writing(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.home = self.root / "index.html"
        self.listing = self.root / "writing/index.html"
        self.listing.parent.mkdir()
        for page in (self.home, self.listing):
            page.write_text(START + "previous" + END)

    def test_feed_errors_distinguish_challenges_from_proxied_responses(self):
        headers = {"cf-ray": "example", "Content-Type": "text/html; charset=UTF-8",
                   "Set-Cookie": "private"}
        self.assertEqual(feed_error_details(headers),
                         "Cloudflare present, no challenge header, HTML response")
        headers.update({"cf-mitigated": "challenge", "Retry-After": "120"})
        self.assertEqual(feed_error_details(headers),
                         "Cloudflare challenge, Retry-After present, HTML response")
        self.assertEqual(feed_error_details({}), "no diagnostic headers recognised")

    @patch("writing.fetch", side_effect=AssertionError("unexpected request"))
    def test_saved_feed_updates_both_pages_without_requesting_rss(self, _):
        path = self.root / "public.xml"
        path.write_bytes(feed([1, 2]).replace(b"image/jpeg", b"audio/mpeg"))
        main(["--feed-file", str(path)], self.root)
        self.assertIn("post-2", self.home.read_text())
        self.assertEqual(self.listing.read_text().count("<article"), 2)

    @patch("writing.fetch", side_effect=AssertionError("unexpected request"))
    @patch("writing.FEED_LIMIT", 32)
    def test_oversized_saved_feed_preserves_both_pages(self, _):
        path = self.root / "public.xml"
        path.write_bytes(feed([1]))
        with self.assertRaisesRegex(ValueError, "Feed file too large"):
            main(["--feed-file", str(path)], self.root)
        for page in (self.home, self.listing):
            self.assertEqual(page.read_text(), START + "previous" + END)

    @patch("writing.fetch", side_effect=HTTPError(FEED, 403, "Forbidden", {}, None))
    def test_blocked_live_refresh_fails_without_changing_pages(self, fetch):
        with patch("builtins.print"), self.assertRaises(HTTPError):
            main([], self.root)
        fetch.assert_called_once_with(FEED, FEED_LIMIT)
        for page in (self.home, self.listing):
            self.assertEqual(page.read_text(), START + "previous" + END)

    @patch("writing.fetch", return_value=b"\xff\xd8\xffexample")
    def test_order_limit_escape_and_cache(self, fetch):
        data = feed([3, 6, 7, 1, 7, 2, 4, 5])
        update(data, self.root)
        page = self.listing.read_text()
        self.assertEqual(page.count("<article"), 6)
        self.assertEqual(self.home.read_text().count("<article"), 1)
        self.assertIn("Test &amp; 7", self.home.read_text())
        self.assertLess(page.index("post-7"), page.index("post-6"))
        self.assertNotIn("post-1", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn("?x=y", page)
        update(data, self.root)
        self.assertEqual(fetch.call_count, 6)
        self.assertEqual(page, self.listing.read_text())

    def test_no_results_keep_previous(self):
        with self.assertRaises(ValueError):
            update(feed([1]).replace(HOST.encode(), b"example.org"), self.root)
        self.assertIn("previous", self.home.read_text())
        self.assertIn("previous", self.listing.read_text())

    @patch("writing.fetch", side_effect=OSError)
    def test_text_only(self, _):
        update(feed([1]), self.root)
        self.assertIn("post-1", self.home.read_text())
        self.assertNotIn("<img", self.listing.read_text())

    def test_invalid_xml_preserves_both_pages(self):
        from xml.etree.ElementTree import ParseError
        with self.assertRaises(ParseError):
            update(b"<rss>", self.root)
        for page in (self.home, self.listing):
            self.assertEqual(page.read_text(), START + "previous" + END)

    @patch("writing.fetch", side_effect=AssertionError("unexpected remote image"))
    def test_untrusted_image_host(self, _):
        update(feed([1]).replace(b"substackcdn.com", b"example.org"), self.root)
        self.assertNotIn("<img", self.home.read_text())

    @patch("writing.fetch", side_effect=OSError)
    def test_duplicate_or_missing_markers_do_not_replace_a_page(self, _):
        self.listing.write_text("missing")
        with self.assertRaises(ValueError):
            update(feed([1]), self.root)
        self.assertEqual(self.home.read_text(), START + "previous" + END)
        self.assertEqual(self.listing.read_text(), "missing")
