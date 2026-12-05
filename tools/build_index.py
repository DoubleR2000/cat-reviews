"""The website's home page and the rules for when a review is live.

docs/index.md holds the intro and a marker; at build time hooks/publish.py replaces the marker with the
table of live reviews (table()), so a queued review appears on its publish day with no edit here.

    C:\\Python311\\python.exe tools\\build_index.py          # prints today's home page, writes nothing
    C:\\Python311\\python.exe tools\\build_index.py --live   # rewrites docs/index.md (intro + marker)
"""
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "docs" / "reviews"
HOME = ROOT / "docs" / "index.md"
REQUIRED = ("id", "title", "verdict", "source", "reviewed", "code")
VERDICTS = {"Tradeable": "tradeable", "Marginal": "marginal", "Avoid": "avoid", "too few trades": "few", "pending": "pending"}
LABEL = {"pending": "verdict pending"}
MARKER = "<!-- REVIEWS -->"

INTRO = """# CAT reviews

Trading ideas from books and papers, tested in the open by Riccardo Ronco. One review a week.

Every idea gets its verdict lines written down **before** the backtest runs, is judged on years its author
didn't test, after costs, and runs in two engines (Python and RealTest) that must agree trade by trade.
The code is [on GitHub](https://github.com/DoubleR2000/cat-reviews); the data isn't, because our vendors don't
allow it. [How we test](method.md).

**Follow it:** new reviews come out on Tuesdays. Add the
[RSS feed](https://doubler2000.github.io/cat-reviews/feed.xml) to any feed reader to see each one on its day.

"""


def read(page):
    """(front matter dict, body) of a markdown page with a '---' YAML header."""
    text = Path(page).read_text(encoding="utf-8")
    _, header, body = text.split("---", 2) if text.startswith("---") else ("", "", text)
    return (yaml.safe_load(header) or {}), body


def summary(body: str) -> str:
    """A review's opening in plain text: its "The idea." and "Verdict" paragraphs, else its first paragraph."""
    paras = [" ".join(p.split()) for p in body.split("\n\n")]
    paras = [p for p in paras if p and not p.startswith(("#", "!["))]
    picked = [p for p in paras if p.startswith(("**The idea.**", "**Verdict"))] or paras[:1]
    plain = lambda p: re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", p).replace("**", "").replace("*", "")
    return "\n\n".join(plain(p) for p in picked)


def publish_date(meta) -> date | None:
    p = meta.get("publish")
    return date.fromisoformat(str(p)) if p else None


def is_live(meta, today: date) -> bool:
    """A review is live from its publish date (UTC); one without a publish date is live now."""
    p = publish_date(meta)
    return p is None or p <= today


def published(meta) -> str:
    return str(publish_date(meta) or meta["reviewed"])


def newest_first(metas):
    return sorted(metas, key=lambda m: (published(m), m["id"]), reverse=True)


def badge(verdict) -> str:
    return f'<span class="verdict {VERDICTS[verdict]}">{LABEL.get(verdict, verdict)}</span>'


def table(metas):
    """The review table, newest first (publish date, else reviewed date)."""
    lines = ["| Verdict | Idea | Source | Published |", "|---|---|---|---|"]
    lines += [f'| {badge(m["verdict"])} | [{m["id"]} {m["title"]}](reviews/{m["id"]}.md) | {m["source"]} '
              f'| {published(m)} |' for m in newest_first(metas)]
    return "\n".join(lines) + "\n"


def coming(entries, today: date) -> str:
    """The home page's teaser: the earliest entry of docs/coming.yml not yet out (publish after today), as a box.

    Each entry: id, title, publish (date), teaser (one paragraph). On its publish day it drops out by itself,
    and the review it announces goes live the same morning.
    """
    ahead = sorted((e for e in entries if date.fromisoformat(str(e["publish"])) > today),
                   key=lambda e: str(e["publish"]))
    if not ahead:
        return ""
    e = ahead[0]
    when = date.fromisoformat(str(e["publish"]))
    head = f"Coming {when:%A} {when.day} {when:%B}: {e['id']} {e['title']}"
    body = " ".join(str(e["teaser"]).split())
    return f'!!! info "{head}"\n    {body}\n'


def scoreboard(metas) -> str:
    """One line: how many ideas were tested and how many got each verdict."""
    counts = " · ".join(f'{sum(m["verdict"] == v for m in metas)} {badge(v)}' for v in VERDICTS
                        if v != "too few trades" or any(m["verdict"] == v for m in metas))
    return f"**{len(metas)} ideas tested:** {counts}"


def read_next(meta, metas, n=2):
    """Two other live reviews: the ones it names in `related`, then same book, same code, then the newest."""
    others = [m for m in metas if m["id"] != meta["id"]]
    by_id = {m["id"]: m for m in others}
    order = ([by_id[r] for r in meta.get("related", []) if r in by_id]
             + [m for m in others if meta.get("book") and m.get("book") == meta["book"]]
             + [m for m in others if m.get("code") == meta.get("code")]
             + newest_first(others))
    picked = []
    for m in order:
        if m not in picked:
            picked.append(m)
    return picked[:n]


def read_next_section(meta, metas) -> str:
    items = "\n".join(f'- [{m["id"]} {m["title"]}]({m["id"]}.md) {badge(m["verdict"])}' for m in read_next(meta, metas))
    return f"\n\n## Read next\n\n{items}\n"


FEED = "feed.xml"


def feed(metas, site_url: str) -> str:
    """RSS 2.0 of the live reviews, newest first: a reader's app shows each new review on its day."""
    from email.utils import format_datetime
    from xml.sax.saxutils import escape
    base = site_url.rstrip("/") + "/"
    when = lambda m: publish_date(m) or date.fromisoformat(str(m["reviewed"]))
    items = []
    for m in sorted(metas, key=lambda m: (when(m), m["id"]), reverse=True):
        link = f'{base}reviews/{m["id"]}/'
        stamp = format_datetime(datetime.combine(when(m), datetime.min.time(), timezone.utc))
        label = LABEL.get(m["verdict"], m["verdict"])
        items.append(f"<item><title>{escape(m['id'] + ' ' + m['title'] + ' (' + label + ')')}</title>"
                     f"<link>{link}</link><guid isPermaLink=\"true\">{link}</guid><pubDate>{stamp}</pubDate>"
                     f"<description>{escape(m.get('summary', label + '.') + chr(10) * 2 + 'Source: ' + str(m['source']))}</description></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f"<title>CAT reviews</title><link>{base}</link>"
            "<description>Trading ideas from books and papers, tested in the open. One review a week.</description>"
            "<language>en-gb</language>" + "".join(items) + "</channel></rss>\n")


def home(metas):
    return INTRO + table(metas)


def main(argv):
    today = datetime.now(timezone.utc).date()
    metas = [read(p)[0] for p in sorted(REVIEWS.glob("*.md"))]
    if "--live" not in argv:
        print(home([m for m in metas if is_live(m, today)]))
        print("Would write docs/index.md (intro + marker). Add --live.")
        return
    HOME.write_text(INTRO + MARKER + "\n", encoding="utf-8")
    print("wrote docs/index.md")


if __name__ == "__main__":
    main(sys.argv[1:])
