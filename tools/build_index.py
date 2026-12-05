"""The website's home page and the rules for when a review is live.

docs/index.md holds the intro and a marker; at build time hooks/publish.py replaces the marker with the
table of live reviews (table()), so a queued review appears on its publish day with no edit here.

    C:\\Python311\\python.exe tools\\build_index.py          # prints today's home page, writes nothing
    C:\\Python311\\python.exe tools\\build_index.py --live   # rewrites docs/index.md (intro + marker)
"""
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

"""


def read(page):
    """(front matter dict, body) of a markdown page with a '---' YAML header."""
    text = Path(page).read_text(encoding="utf-8")
    _, header, body = text.split("---", 2) if text.startswith("---") else ("", "", text)
    return (yaml.safe_load(header) or {}), body


def publish_date(meta) -> date | None:
    p = meta.get("publish")
    return date.fromisoformat(str(p)) if p else None


def is_live(meta, today: date) -> bool:
    """A review is live from its publish date (UTC); one without a publish date is live now."""
    p = publish_date(meta)
    return p is None or p <= today


def table(metas):
    """The review table, newest first (publish date, else reviewed date)."""
    when = lambda m: str(publish_date(m) or m["reviewed"])
    rows = sorted(metas, key=lambda m: (when(m), m["id"]), reverse=True)
    lines = ["| Verdict | Idea | Source | Published |", "|---|---|---|---|"]
    lines += [f'| <span class="verdict {VERDICTS[m["verdict"]]}">{LABEL.get(m["verdict"], m["verdict"])}</span> '
              f'| [{m["id"]} {m["title"]}](reviews/{m["id"]}.md) | {m["source"]} | {when(m)} |' for m in rows]
    return "\n".join(lines) + "\n"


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
