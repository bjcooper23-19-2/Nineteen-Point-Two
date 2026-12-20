"""Validate the static site, its migration routes and local assets."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://www.nineteenpointtwo.com"
PUBLIC = [
    "/", "/about/", "/products/", "/writing/", "/contact/",
    "/legal/", "/privacy/", "/cookies/", "/website-terms/",
    "/data-processing-agreement/", "/subprocessors/", "/security/",
]
REDIRECTS = {
    "/workplace-ai/": "https://waia.co.uk/",
    "/workplace-ai-academy/": "https://waia.co.uk/",
    "/waia/": "https://waia.co.uk/",
    "/waia/how-it-works/": "https://waia.co.uk/how-it-works/",
    "/outside-clarity/": "https://outsideclarity.co.uk/",
    "/outside-clarity/how-it-works/": "https://outsideclarity.co.uk/",
    "/outside-clarity/snapshot/": "https://outsideclarity.co.uk/",
    "/insights/": "https://waia.co.uk/insights/",
    "/revenue-review/": "/products/",
    "/waia-terms/": "https://waia.co.uk/terms/",
    "/waia-ai-use-statement/": "https://waia.co.uk/ai-use-statement/",
}
for slug in (
    "ai-adoption-vs-ai-effectiveness", "cost-of-ai-is-becoming-visible",
    "hidden-cost-of-fragmented-ai-adoption", "hidden-cost-of-workplace-ai",
    "operational-strain-beneath-workplace-ai-adoption",
    "shadow-ai-workplace-ai-adoption",
):
    REDIRECTS[f"/insights/{slug}/"] = f"https://waia.co.uk/insights/{slug}/"

errors = []


def check(condition, message):
    if not condition:
        errors.append(message)


def file_for(route):
    return ROOT / (route.strip("/") + "/index.html" if route != "/" else "index.html")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.links = []
        self.assets = []
        self.ids = set()
        self.headings = []
        self.images = []
        self.canonical = None
        self.stylesheets = []
        self.beacons = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if tag == "meta":
            key = a.get("name") or a.get("property") or a.get("http-equiv")
            if key:
                self.meta[key.lower()] = a.get("content", "")
        if tag == "link":
            if a.get("rel") == "canonical":
                self.canonical = a.get("href")
            if a.get("rel") == "stylesheet":
                self.stylesheets.append(a.get("href", ""))
            if a.get("href", "").startswith("/"):
                self.assets.append(a["href"])
        if tag == "a":
            self.links.append(a.get("href", ""))
        if tag in ("img", "script") and a.get("src"):
            self.assets.append(a["src"])
        if tag == "img":
            self.images.append(a)
        if tag == "script" and "cloudflareinsights.com/beacon.min.js" in a.get("src", ""):
            self.beacons += 1
            check("77253ebb743e400a925844f457dfb3e8" in a.get("data-cf-beacon", ""), "Cloudflare token changed")
        if tag in ("h1", "h2", "h3"):
            self.headings.append(tag)


pages = {}
for route in PUBLIC + list(REDIRECTS):
    path = file_for(route)
    check(path.is_file(), f"Missing route: {route}")
    if not path.is_file():
        continue
    raw = path.read_text()
    parser = Page()
    parser.feed(raw)
    pages[route] = parser
    check("<html lang=\"en-GB\"" in raw, f"Missing language: {route}")
    check("<title>" in raw, f"Missing title: {route}")
    for asset in parser.assets:
        if not asset.startswith("/") or asset.startswith("//"):
            continue
        local = ROOT / unquote(urlparse(asset).path).lstrip("/")
        check(local.is_file(), f"Missing asset {asset} in {route}")
    for href in parser.links:
        parsed = urlparse(href)
        if parsed.scheme in ("mailto", "tel"):
            continue
        if parsed.scheme and parsed.netloc != "www.nineteenpointtwo.com":
            continue
        if href.startswith("//"):
            continue
        target_route = parsed.path or route
        if not target_route.startswith("/"):
            target_route = "/" + "/".join(route.strip("/").split("/")[:-1] + [target_route])
        target = ROOT / target_route.lstrip("/")
        if target_route.endswith("/"):
            target /= "index.html"
        check(target.is_file(), f"Broken internal link {href} in {route}")
        if parsed.fragment and target_route == route:
            check(parsed.fragment in parser.ids, f"Missing fragment {href} in {route}")

for route in PUBLIC:
    p = pages.get(route)
    if not p:
        continue
    check(p.canonical == ORIGIN + route, f"Incorrect canonical: {route}")
    check("noindex" not in p.meta.get("robots", "").lower(), f"Noindex public route: {route}")
    check(bool(p.meta.get("description")), f"Missing description: {route}")
    check(p.meta.get("og:url") == ORIGIN + route, f"Incorrect OG URL: {route}")
    check(bool(p.meta.get("og:title") and p.meta.get("og:description")), f"Missing OG metadata: {route}")
    check(bool(p.meta.get("twitter:title") and p.meta.get("twitter:description")), f"Missing Twitter metadata: {route}")
    check(p.beacons == 1, f"Expected one Cloudflare beacon: {route}")
    check(p.headings.count("h1") == 1, f"Expected one H1: {route}")
    check("/assets/css/site.css" in p.stylesheets, f"Missing shared stylesheet: {route}")
    for img in p.images:
        check(bool(img.get("alt")), f"Image missing alt text: {route}")
    if route in PUBLIC[:5]:
        source = file_for(route).read_text()
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)
        check(len(blocks) == 1, f"Expected one schema graph on {route}")
        if blocks:
            graph = json.loads(blocks[0])["@graph"]
            nodes = {node["@id"]: node for node in graph}
            base = ORIGIN + "/#"
            person = nodes[base + "ben"]
            company = nodes[base + "company"]
            publication = nodes[base + "publication"]
            page = nodes[p.canonical + "#page"]
            check(page["url"] == p.canonical, f"Schema canonical mismatch on {route}")
            check(page["mainEntity"]["@id"] in nodes, f"Unknown subject on {route}")
            check(company["founder"] == publication["author"] == {"@id": person["@id"]},
                  f"Founder and author must refer to Ben on {route}")
            check({b["name"] for b in company["brand"]} == {"WAIA", "Outside Clarity", "Orbit"},
                  f"Incorrect product list on {route}")
        raw = source.lower()
        check("prototype" not in raw and "placeholder" not in raw, f"Prototype marker: {route}")
        check("fonts.googleapis.com" not in raw and "fonts.gstatic.com" not in raw, f"Remote font request: {route}")

for route, target in REDIRECTS.items():
    p = pages.get(route)
    if not p:
        continue
    canonical = target if target.startswith("https://") else ORIGIN + target
    check(p.meta.get("refresh", "").lower().endswith("url=" + target.lower()), f"Incorrect redirect: {route}")
    check(p.canonical == canonical, f"Incorrect redirect canonical: {route}")
    check("noindex" in p.meta.get("robots", "").lower(), f"Indexable redirect: {route}")
    expected = urlparse(target)
    check(
        any(
            (urlparse(href).scheme, urlparse(href).netloc, urlparse(href).path)
            == (expected.scheme, expected.netloc, expected.path)
            for href in p.links
        ),
        f"Missing redirect fallback: {route}",
    )

ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
tree = ET.parse(ROOT / "sitemap.xml")
urls = [node.text for node in tree.findall(".//s:loc", ns)]
check(len(urls) == len(set(urls)), "Duplicate sitemap URL")
check(set(urls) == {ORIGIN + route for route in PUBLIC}, "Sitemap does not exactly match indexable routes")
check("Sitemap: " + ORIGIN + "/sitemap.xml" in (ROOT / "robots.txt").read_text(), "Incorrect robots sitemap")
check((ROOT / "CNAME").read_text().strip() == "www.nineteenpointtwo.com", "Custom domain changed")
css = (ROOT / "assets/css/site.css").read_text()
for url in re.findall(r"url\(['\"]?([^)'\"]+)", css):
    if url.startswith("data:"):
        continue
    check(url.startswith("/"), f"Non-local CSS asset: {url}")
    check((ROOT / url.lstrip("/")).is_file(), f"Missing CSS asset: {url}")
check("fonts.googleapis.com" not in css and "fonts.gstatic.com" not in css, "Remote font in CSS")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print(f"Validated {len(PUBLIC)} indexable pages, {len(REDIRECTS)} redirects, internal links, assets and sitemap.")
