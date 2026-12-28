"""Turn public Substack metadata into two static, chronological previews."""
from argparse import ArgumentParser
from datetime import timezone
from email.utils import parsedate_to_datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import hashlib
import re

ROOT = Path(__file__).resolve().parents[1]
HOST = "thebiggerquestions.substack.com"
FEED = f"https://{HOST}/feed"
FEED_LIMIT = 12_000_000
START, END = "<!-- latest:start -->", "<!-- latest:end -->"


def fetch(url, limit):
    request = Request(url, headers={"User-Agent": "NineteenPointTwo/1.0 (+https://www.nineteenpointtwo.com/)"})
    with urlopen(request, timeout=20) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download too large")
    return data


def feed_error_details(headers):
    # Keep arbitrary response values and cookies out of public Actions logs.
    details = []
    if headers.get("cf-mitigated", "").lower() == "challenge":
        details.append("Cloudflare challenge")
    elif headers.get("cf-ray"):
        details.append("Cloudflare present, no challenge header")
    if headers.get("Retry-After"):
        details.append("Retry-After present")
    if headers.get("Content-Type", "").split(";")[0].strip().lower() == "text/html":
        details.append("HTML response")
    return ", ".join(details) or "no diagnostic headers recognised"


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.words = []

    def handle_data(self, data):
        self.words.append(data)


def excerpt(value):
    parser = Text()
    parser.feed(value)
    parser.close()
    text = " ".join(" ".join(parser.words).split())
    return text if len(text) <= 240 else text[:240].rsplit(" ", 1)[0] + "…"


def posts(data):
    if b"<!DOCTYPE" in data.upper():
        raise ValueError("Unexpected document type")
    result = {}
    for item in ElementTree.fromstring(data).findall("./channel/item"):
        link = urlsplit(item.findtext("link", "").strip())
        if (link.scheme != "https" or link.netloc != HOST
                or not re.fullmatch(r"/p/[a-zA-Z0-9_-]+/?", link.path)):
            continue
        title = " ".join(item.findtext("title", "").split())
        if not title:
            continue
        url = f"https://{HOST}{link.path.rstrip('/')}"
        date = parsedate_to_datetime(item.findtext("pubDate")).astimezone(timezone.utc)
        image = next((el.get("url") for el in item.findall("enclosure")
                      if el.get("type", "").startswith("image/")), None)
        result.setdefault(url, (date, title, url, excerpt(item.findtext("description", "")), image))
    if not result:
        raise ValueError("No public publication posts found. Keeping existing pages.")
    return sorted(result.values(), reverse=True)[:6]


def picture(url, assets):
    if not url:
        return ""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in (
        "substackcdn.com", "substack-post-media.s3.amazonaws.com", HOST
    ):
        return ""
    name = hashlib.sha256(url.encode()).hexdigest()[:24]
    for ext in ("jpg", "png", "webp"):
        if (assets / f"{name}.{ext}").is_file():
            return f"{name}.{ext}"
    data = fetch(url, 8_000_000)
    if data.startswith(b"\xff\xd8\xff"):
        ext = "jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        ext = "png"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        ext = "webp"
    else:
        return ""
    file = assets / f"{name}.{ext}"
    file.write_bytes(data)
    return file.name


def card(post, filename, home=False):
    date, title, link, summary, _ = post
    label = f"{date.day} {date:%B %Y}"
    image = (f'<img loading="lazy" src="/assets/writing/{filename}" alt="{escape(title)}">'
             if filename else "")
    style = "essay recent" if home else "post-row"
    stamp = "Latest writing · " if home else ""
    desc = f"<p>{escape(summary)}</p>" if summary else ""
    return (f'<article class="{style}"><div><div class="eyebrow">{stamp}'
            f'<time datetime="{date.date()}">{label}</time></div>'
            f'<h3>{escape(title)}</h3>{desc}'
            f'<a class="link" href="{escape(link)}" aria-label="Read on Substack: {escape(title)}">'
            'Read on Substack <span class="arrow" aria-hidden="true"></span></a></div>'
            f'{image}</article>')


def update(data, root=ROOT):
    articles = posts(data)
    assets = root / "assets/writing"
    assets.mkdir(exist_ok=True, parents=True)
    images = []
    for post in articles:
        try:
            images.append(picture(post[-1], assets))
        except (OSError, ValueError):
            print("Cover unavailable. Keeping the text preview.")
            images.append("")
    rows = [card(p, img) for p, img in zip(articles, images)]
    pages = {}
    for path, content in [
        ("index.html", card(articles[0], images[0], True)),
        ("writing/index.html", '<h2>Latest writing</h2>\n' + "\n".join(rows)),
    ]:
        dest = root / path
        text = dest.read_text()
        if text.count(START) != 1 or text.count(END) != 1:
            raise ValueError("Missing feed boundaries")
        before, tail = text.split(START)
        _, after = tail.split(END)
        pages[dest] = before + START + "\n" + content + "\n" + END + after
    for dest, output in pages.items():
        dest.write_text(output)
    for file in assets.iterdir():
        if re.fullmatch(r"[0-9a-f]{24}\.(jpg|webp|png)", file.name) and file.name not in images:
            file.unlink()
    print(f"Prepared {len(rows)} article previews, {sum(bool(x) for x in images)} covers.")


def read_feed(path=None):
    if path is None:
        return fetch(FEED, FEED_LIMIT)
    with path.open("rb") as source:
        data = source.read(FEED_LIMIT + 1)
    if len(data) > FEED_LIMIT:
        raise ValueError("Feed file too large")
    return data


def main(argv=None, root=ROOT):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--feed-file", type=Path, help="Use a saved copy of the public RSS feed")
    args = parser.parse_args(argv)
    try:
        feed = read_feed(args.feed_file)
    except HTTPError as error:
        print(f"::warning::Substack returned HTTP {error.code} ({feed_error_details(error.headers)}). "
              "Existing previews are unchanged. Run locally with --feed-file and a saved public RSS feed.")
        raise
    update(feed, root)
    for _, _, url, _, _ in posts(feed):
        print(f"Public article: {url}")


if __name__ == "__main__":
    main()
