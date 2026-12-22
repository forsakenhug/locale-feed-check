"""Check a built page's RSS discovery and its feed's exact item URLs."""
import argparse
import collections
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET


class Discovery(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_head = False
        self.base = None
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "head":
            self.in_head = True
        elif self.in_head and tag == "base" and self.base is None:
            self.base = attrs.get("href")
        elif self.in_head and tag == "link":
            rel = (attrs.get("rel") or "").lower().split()
            mime = (attrs.get("type") or "").lower().strip()
            if "alternate" in rel and mime == "application/rss+xml" and attrs.get("href"):
                self.links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False


def url(value):
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.fragment:
        raise ValueError("Expected an absolute HTTP(S) URL without a fragment.")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("feed", type=Path)
    parser.add_argument("--page-url", required=True)
    parser.add_argument("--feed-url", required=True)
    parser.add_argument("--item", action="append", default=[], help="Repeat for each expected absolute item URL.")
    args = parser.parse_args()
    try:
        page_url, feed_url = url(args.page_url), url(args.feed_url)
        expected = collections.Counter(map(url, args.item))
        if any(count > 1 for count in expected.values()):
            raise ValueError("Expected item URLs must be unique.")
        page = Discovery()
        page.feed(args.page.read_text(encoding="utf-8-sig"))
        page.close()
        base = urljoin(page_url, page.base) if page.base else page_url
        links = [urljoin(base, link) for link in page.links]
        root = ET.parse(args.feed).getroot()
        channels = root.findall("./channel")
        if root.tag != "rss" or root.get("version") != "2.0" or len(channels) != 1:
            raise ValueError("Expected one unnamespaced RSS 2.0 channel.")
        observed = collections.Counter(
            url((item.findtext("link") or "").strip())
            for item in channels[0].findall("./item")
        )
    except (ET.ParseError, OSError, ValueError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    bad = False
    if feed_url not in links:
        print(f"Expected RSS discovery link: {feed_url}; found: {links}")
        bad = True
    for label, diff in (("Missing", expected - observed), ("Unexpected", observed - expected)):
        for link, count in sorted(diff.items()):
            print(f"{label} {count}x: {link}")
            bad = True
    if not bad:
        print(f"OK: RSS discovery and {sum(observed.values())} item(s)")
    return int(bad)


if __name__ == "__main__":
    raise SystemExit(main())
