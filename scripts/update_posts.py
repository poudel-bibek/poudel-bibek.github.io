"""Write the latest Substack posts into the homepage (three) and the Blog page (all, by year).

Tries the Substack API, then the RSS feed. If both are blocked, the pages are left as they are,
so the site keeps showing the posts it already knows about.
"""
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime
from itertools import groupby
from pathlib import Path

SUBSTACK = "https://poudell.substack.com"
SITE = Path(__file__).resolve().parent.parent / "site"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def get(path):
    request = urllib.request.Request(SUBSTACK + path, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def from_api():
    data = json.loads(get("/api/v1/posts?limit=50"))
    posts = data["posts"] if isinstance(data, dict) else data
    return [
        {
            "title": post["title"],
            "subtitle": post.get("subtitle") or "",
            "url": post["canonical_url"],
            "date": post["post_date"][:10],
        }
        for post in posts
    ]


def from_rss():
    return [
        {
            "title": item.findtext("title"),
            "subtitle": html.unescape(re.sub("<[^>]+>", "", item.findtext("description") or "")).strip(),
            "url": item.findtext("link"),
            "date": parsedate_to_datetime(item.findtext("pubDate")).date().isoformat(),
        }
        for item in ET.fromstring(get("/feed")).iter("item")
    ]


def box(post, indent):
    day = date.fromisoformat(post["date"])
    lines = [
        '<article class="post">',
        f'  <h3><a href="{html.escape(post["url"])}">{html.escape(post["title"], quote=False)}</a></h3>',
        f'  <p>{html.escape(post["subtitle"], quote=False)}</p>' if post["subtitle"] else None,
        f'  <p class="when">{day:%B} {day.day}, {day.year}</p>',
        "</article>",
    ]
    return "\n".join(" " * indent + line for line in lines if line)


def fill(page, content):
    """replace what is between the two posts markers"""
    file = SITE / page
    text, found = re.subn(
        r"(<!-- posts -->\n).*?( *<!-- /posts -->)", lambda m: m[1] + content + "\n" + m[2], file.read_text(), flags=re.S
    )
    if found != 1:
        raise SystemExit(f"{page} has lost its posts markers")
    file.write_text(text)


def write(posts):
    posts = sorted(posts, key=lambda post: post["date"], reverse=True)
    fill("index.html", "\n".join(box(post, 8) for post in posts[:3]))
    years = [
        f'    <section class="group">\n      <h2>{year}</h2>\n      <div>\n'
        + "\n".join(box(post, 8) for post in group)
        + "\n      </div>\n    </section>"
        for year, group in groupby(posts, key=lambda post: post["date"][:4])
    ]
    fill("blog/index.html", "\n".join(years))


def main():
    for source in (from_api, from_rss):
        try:
            posts = source()
        except Exception as error:
            print(f"{source.__name__} failed: {error}")
            continue
        if posts:
            write(posts)
            print(f"{source.__name__}: saved {len(posts)} posts")
            return
        print(f"{source.__name__}: no posts")
    print("Keeping the posts already on the pages")


if __name__ == "__main__":
    main()
