"""Write docs/index.md, the website's home page, from the front matter of every docs/reviews/*.md.

    C:\\Python311\\python.exe tools\\build_index.py          # prints the table, writes nothing
    C:\\Python311\\python.exe tools\\build_index.py --live   # writes docs/index.md
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "docs" / "reviews"
HOME = ROOT / "docs" / "index.md"
REQUIRED = ("id", "title", "verdict", "source", "reviewed", "code")
VERDICTS = {"Tradeable": "tradeable", "Marginal": "marginal", "Avoid": "avoid", "too few trades": "few", "pending": "pending"}
LABEL = {"pending": "verdict pending"}

INTRO = """# CAT reviews

Trading ideas from books and papers, tested in the open by Riccardo Ronco. One review a week.

Every idea gets its verdict lines written down **before** the backtest runs, is judged on years its author
didn't test, after costs, and runs in two engines (Python and RealTest) that must agree trade by trade.
The code is [on GitHub](https://github.com/DoubleR2000/cat-reviews); the data isn't, because our vendors don't
allow it. [How we test](method.md).

| Verdict | Idea | Source | Reviewed |
|---|---|---|---|
"""


def read(page):
    """(front matter dict, body) of a markdown page with a '---' YAML header."""
    text = Path(page).read_text(encoding="utf-8")
    _, header, body = text.split("---", 2) if text.startswith("---") else ("", "", text)
    return (yaml.safe_load(header) or {}), body


def home(metas):
    rows = sorted(metas, key=lambda m: (str(m["reviewed"]), m["id"]), reverse=True)
    lines = [f'| <span class="verdict {VERDICTS[m["verdict"]]}">{LABEL.get(m["verdict"], m["verdict"])}</span> '
             f'| [{m["id"]} {m["title"]}](reviews/{m["id"]}.md) | {m["source"]} | {m["reviewed"]} |' for m in rows]
    return INTRO + "\n".join(lines) + "\n"


def main(argv):
    text = home([read(p)[0] for p in sorted(REVIEWS.glob("*.md"))])
    if "--live" not in argv:
        print(text + "\nWould write docs/index.md. Add --live.")
        return
    HOME.write_text(text, encoding="utf-8")
    print("wrote docs/index.md")


if __name__ == "__main__":
    main(sys.argv[1:])
