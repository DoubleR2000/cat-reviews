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
# readers see LABEL's words. VERDICTS gives each code its CSS class.
VERDICTS = {"Tradeable": "tradeable", "Marginal": "marginal", "Avoid": "avoid", "too few trades": "few", "pending": "pending"}
LABEL = {"Tradeable": "Tradeable", "Marginal": "Marginal", "Avoid": "Avoid", "too few trades": "Too few trades",
         "pending": "Verdict pending"}
CODE = {word: code for code, word in LABEL.items()}
MARKER = "<!-- REVIEWS -->"
# Judged on other markets than the author's own: the two averages are not one market before and after, so the home
# page says so under the chart and leaves them out of its count.
OTHER_MARKETS = {"I-063": "the S&P 500 on the author's data, 13 other countries on the new data"}

# docs/index.md: the front page is all dashboard (dashboard()), dropped in at the marker by hooks/publish.py.
INTRO = """---
title: CAT reviews
hide:
  - toc
---

"""

HERO = """<div class="hero">
<div class="hero-text">
<div class="kicker">Published trading ideas, tested in the open</div>
<h1>Most published trading edges don't survive.<br><em>We check which ones do.</em></h1>
<p class="lede">Every idea from a book or paper is judged on data its author never used, after costs, against pass
marks written down before the run. Two engines, Python and RealTest, must agree trade by trade. The code is
<a href="https://github.com/DoubleR2000/cat-reviews">on GitHub</a>. <a href="method/">How we test</a>, and
<a href="science/">the scientific method</a> behind it.</p>
</div>
<div class="hero-logo" role="img" aria-label="CAT logo: the faded line is the years an idea's author tested; the amber line is the years they never saw, where CAT judges it."></div>
</div>
<div class="hero-end"></div>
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


def pct(x) -> str:
    return f"{x:+.2%}".replace("-", "−")


def trades_on_page(markdown: str) -> int:
    """The trade count a trade page states in its Exhibit 1 line ("1,088 trades, 53% winners, ...")."""
    m = re.search(r"([\d,]+) trades,", markdown)
    if not m:
        raise ValueError("no trade count on this trade page")
    return int(m.group(1).replace(",", ""))


def _tile(name, value, note):
    return (f'<div class="tile"><div class="lab">{name}</div><div class="num mono">{value}</div>'
            f'<div class="note">{note}</div></div>')


COLOUR = {"Tradeable": "#3ccf9a", "Marginal": "#f0b44c", "Avoid": "#f2848a", "too few trades": "#a3afc2",
          "pending": "#7fb0ef"}


MOST_ON_CHART = 12  # more names than this and the lines can't be followed; the table under the chart has them all


def _heights(pairs, gap=29, tilt=6, top=60, tall=350):
    """Chart heights for (left, right) results, as [left, right] a pair. Close results are spaced out: two names on a
    side are at least `gap` apart, the higher result is always higher, and a line always slopes the way its result
    went. Two passes keep those rules, one pushing down and one pushing up; so does their average, which sits closest
    to the true heights."""
    ends = sorted(((v, i, side) for i, pair in enumerate(pairs) for side, v in enumerate(pair)), key=lambda e: -e[0])
    best = ends[0][0]
    scale = tall / ((best - ends[-1][0]) or 1)

    def push(ends, sign):
        last, at = {}, {}
        for v, i, side in ends:
            floor = [sign * (best - v) * scale]
            if side in last:
                floor.append(last[side] + gap)
            if (i, 1 - side) in at and pairs[i][0] != pairs[i][1]:
                floor.append(at[i, 1 - side] + tilt)
            at[i, side] = last[side] = max(floor)
        return at

    down, up = push(ends, 1), push(ends[::-1], -1)
    mean = {k: (down[k] - up[k]) / 2 for k in down}
    shift = top - min(mean.values())
    return [[mean[i, 0] + shift, mean[i, 1] + shift] for i in range(len(pairs))]


def _chart_name(title: str, most=27) -> str:
    """The name if it fits beside the chart, else cut at a word."""
    return title if len(title) <= most else title[:most - 1].rsplit(" ", 1)[0] + "…"


def _with_figures(metas):
    """The reviews that carry both average trades: the chart draws these and no others."""
    return [m for m in metas if "in_book" in m and "after" in m]


def _same_market(metas):
    return [m for m in metas if m["id"] not in OTHER_MARKETS]


def _other_markets_note(metas) -> str:
    return "".join(f' {m["title"]} compares different markets: {OTHER_MARKETS[m["id"]]}.' for m in metas
                   if m["id"] in OTHER_MARKETS)


def tests_run(metas, root: Path = ROOT) -> int:
    """How many tests the bar has counted so far. One idea can be judged on several lines, and each is a test, so
    the count runs ahead of the reviews: it is the highest test number (`bar.py N`) in the live reviews' plans."""
    folders = {f for m in metas for f in [m["code"], *m.get("also_code", [])]}
    plans = [p.read_text(encoding="utf-8") for f in folders if (p := root / f / "PLAN.md").exists()]
    return max([len(metas), *(int(n) for plan in plans for n in re.findall(r"bar\.py (\d+)", plan))])


def slope(metas) -> str:
    """The average trade on the author's data against data the author never used: one line a review, from its name and
    figure on the left to its name and figure on the right. Close results are spaced out so that no label or line
    hides another; the figures are exact."""
    shown = newest_first(_with_figures(metas))[:MOST_ON_CHART]
    if not shown:
        return ""
    heights = _heights([(m["in_book"], m["after"]) for m in shown])
    out = [f'<svg class="slope" viewBox="0 0 430 {max(map(max, heights)) + 26:.0f}" role="img" aria-label="Average trade on the '
           f'author\'s data and on data the author never used">',
           '<text x="150" y="16" class="dim" text-anchor="end">On the author\'s data</text>',
           '<text x="280" y="16" class="dim">On data the author</text>',
           '<text x="280" y="31" class="dim">never used</text>']
    for m, (a, b) in zip(shown, heights):
        c = COLOUR[m["verdict"]]
        out.append(f'<line x1="160" y1="{a:.0f}" x2="270" y2="{b:.0f}" stroke="{c}" stroke-width="2.2"/>'
                   f'<circle cx="160" cy="{a:.0f}" r="4" fill="{c}"/><circle cx="270" cy="{b:.0f}" r="4" fill="{c}"/>')
        for x, height, side, value in ((150, a, ' text-anchor="end"', m["in_book"]), (280, b, "", m["after"])):
            # the colour is a style: the stylesheet overrides `fill=` on text
            out.append(f'<text x="{x}" y="{height - 3:.0f}" class="name"{side}>{_chart_name(m["title"])}</text>'
                       f'<text x="{x}" y="{height + 12:.0f}"{side} style="fill:{c}">{pct(value)}</text>')
    return "\n".join(out + ["</svg>"])


def dashboard(metas, trades: dict, teaser: str = "", tests: int | None = None) -> str:
    """The front page from the live reviews: headline, tiles, the next review's teaser, verdict counts, the
    book-against-judged chart, the review table and a link to the newest trade page.
    `trades`: review id -> trades on its live trade page. `tests`: tests run so far (tests_run); none given, one a review."""
    sys.path.insert(0, str(Path(__file__).parent))
    from bar import tradeable_t
    count = {v: sum(m["verdict"] == v for m in metas) for v in VERDICTS}
    tiles = "".join([
        _tile("Ideas tested", len(metas), "one new review every Tuesday"),
        _tile("Tradeable", count["Tradeable"], f"of {len(metas) - count['pending']} judged so far"),
        _tile("Bar for the next idea", f"t ≥ {tradeable_t((tests or len(metas)) + 1):.2f}",
              "rises with every test; one idea can take several"),
        _tile("Trades analysed", f"{sum(trades.values()):,}", "every one shown, exhibit by exhibit")])
    shown = [v for v in VERDICTS if count[v] or v != "too few trades"]
    bar = "".join(f'<div style="flex:{count[v]};background:{COLOUR[v]}"></div>' for v in shown if count[v])
    legend = "".join(f'<div>{badge(v)} <span class="mono">{count[v]}</span></div>' for v in shown)
    drawn = _same_market(_with_figures(metas))
    smaller = sum(m["after"] < m["in_book"] for m in drawn)
    left_out = (f" The chart shows the {MOST_ON_CHART} newest; the table below has them all."
                if len(_with_figures(metas)) > MOST_ON_CHART else "")
    panels = (f'<div class="panels">\n<div class="card">\n<div class="lab">Does the idea still work on new data?</div>\n'
              f'{slope(metas)}\n<div class="note">Average profit per trade after costs (for a portfolio, per month), '
              f'from our own runs of each rule. Colour is our verdict. {smaller} of {len(drawn)} ideas made less on '
              f'data the author never used.{_other_markets_note(metas)}{left_out}</div>\n</div>\n'
              f'<div class="card">\n<div class="lab">Verdicts so far</div>\n<div class="vbar">{bar}</div>\n'
              f'<div class="legend">{legend}</div>\n</div>\n</div>')
    out = [HERO, f'<div class="tiles">{tiles}</div>', "", teaser, panels, "", review_table(metas, trades), ""]
    with_page = [m for m in newest_first(metas) if m["id"] in trades]
    if with_page:
        m = with_page[0]
        out.append(f'<div class="trade-strip">\n<a href="trades/{m["id"]}/">\n'
                   f'<div class="thumb" style="background-image:url(img/{m["id"]}/trades_money.png)"></div>\n'
                   f'<div><div class="lab">Every trade, exhibit by exhibit</div>\n'
                   f'<div class="strip-title">{m["id"]} {m["title"]}: {trades[m["id"]]:,} trades</div>\n'
                   f'<div class="note">Where the money comes from, the average trade day by day, when it works best, '
                   f'and whether it is fading. Every review gets the same four exhibits.</div></div>\n</a>\n</div>')
    out.append("\n**Follow it:** a new review every Tuesday, by email (below) or with the "
               "[RSS feed](https://doubler2000.github.io/cat-reviews/feed.xml).\n")
    return "\n".join(out)


def review_table(metas, trades) -> str:
    """The review table, newest first, with each review's average trade on the author's data and as judged."""
    lines = ["| Verdict | Idea | Source | Book | Judged | Trades |", "|---|---|---|--:|--:|---|"]
    for m in newest_first(metas):
        book, judged = (pct(m[k]) if k in m else "—" for k in ("in_book", "after"))
        link = f"[Trades](trades/{m['id']}.md)" if m["id"] in trades else ""
        lines.append(f'| {badge(m["verdict"])} | [{m["id"]} {m["title"]}](reviews/{m["id"]}.md) | {m["source"]} '
                     f'| {book} | {judged} | {link} |')
    return "\n".join(lines) + "\n\n*Book* and *Judged*: the average trade after costs (for a portfolio, the average " \
                              f"month) on the author's data, and on the data the review was judged on.{_other_markets_note(metas)}\n"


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
