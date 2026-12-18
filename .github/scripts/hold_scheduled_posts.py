"""Hold back blog posts whose publish date has not arrived yet.

Runs inside the Pages deploy (see .github/workflows/static.yml), on the
checked-out copy only, just before the site is uploaded. Nothing is committed.

Each post declares its date in its own page:
    <meta name="publish-date" content="YYYY-MM-DD">
A post is live from 00:00 Pakistan time on that date. Until then this script
removes from the upload:
  - the post's folder (so its URL returns 404),
  - its image in blog/_art/<slug>.jpg,
  - its card on the blog page,
  - its entry in sitemap.xml.

To schedule a new post, add its folder with a publish-date meta tag, a card on
the blog page with the same data-publish date, and a sitemap entry.
"""
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLOG = ROOT / "apps" / "ielts-maestro" / "blog"
PAKISTAN_TIME = timezone(timedelta(hours=5))  # UTC+5 all year, no daylight saving
TODAY = datetime.now(PAKISTAN_TIME).date().isoformat()


def main() -> int:
    held, live = [], []
    for page in sorted(BLOG.glob("*/index.html")):
        m = re.search(r'<meta name="publish-date" content="(\d{4}-\d{2}-\d{2})">', page.read_text(encoding="utf-8"))
        if not m:
            continue
        slug = page.parent.name
        (held if m.group(1) > TODAY else live).append((m.group(1), slug))

    for _, slug in held:
        shutil.rmtree(BLOG / slug)
        img = BLOG / "_art" / f"{slug}.jpg"
        if img.exists():
            img.unlink()

    index = BLOG / "index.html"
    s = index.read_text(encoding="utf-8")
    s = re.sub(
        r'\n\s*<a class="blog-card[^"]*" data-publish="(\d{4}-\d{2}-\d{2})".*?</a>',
        lambda m: "" if m.group(1) > TODAY else m.group(0),
        s,
        flags=re.S,
    )
    index.write_text(s, encoding="utf-8")

    sitemap = ROOT / "sitemap.xml"
    sm = sitemap.read_text(encoding="utf-8")
    for _, slug in held:
        sm = re.sub(
            r"\s*<url>\s*<loc>[^<]*/apps/ielts-maestro/blog/" + re.escape(slug) + r"/</loc>.*?</url>",
            "",
            sm,
            flags=re.S,
        )
    sitemap.write_text(sm, encoding="utf-8")

    print(f"Today (Pakistan time): {TODAY}")
    print(f"Live posts ({len(live)}): " + ", ".join(f"{s} ({d})" for d, s in live))
    print(f"Held back ({len(held)}): " + ", ".join(f"{s} ({d})" for d, s in held))
    return 0


if __name__ == "__main__":
    sys.exit(main())
