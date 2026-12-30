"""The website: every review page carries what a verdict needs, and the home page lists every review."""
import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_index", ROOT / "tools" / "build_index.py")
build_index = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_index)

REVIEWS = sorted((ROOT / "docs" / "reviews").glob("*.md"))
# The built site holds only the reviews live today (UTC); a queued one appears on its publish day.
LIVE = [p for p in REVIEWS if build_index.is_live(build_index.read(p)[0], build_index.datetime.now(build_index.timezone.utc).date())]


def test_there_are_reviews():
    assert REVIEWS


@pytest.mark.parametrize("page", REVIEWS, ids=lambda p: p.stem)
def test_review_has_what_a_verdict_needs(page):
    meta, body = build_index.read(page)
    assert set(build_index.REQUIRED) <= set(meta), f"missing front matter: {set(build_index.REQUIRED) - set(meta)}"
    assert meta["verdict"] in build_index.VERDICTS
    assert meta["id"] == page.stem
    assert "## Verdict lines" in body and "**When they were set:**" in body
    assert build_index.badge(meta["verdict"]) in body  # the reader's word, in its colour
    assert (ROOT / meta["code"]).is_dir(), f"code folder {meta['code']} not in the repo"
    assert f"tree/main/{meta['code']})" in body


def test_home_lists_every_review():
    home = build_index.home([build_index.read(p)[0] for p in REVIEWS])
    for page in REVIEWS:
        assert f"(reviews/{page.stem}.md)" in home


def test_home_puts_the_newest_review_first():
    meta = lambda i, d: {"id": i, "title": "t", "verdict": "Marginal", "source": "s", "reviewed": d, "code": "tests"}
    home = build_index.home([meta("I-001", "2026-01-01"), meta("I-002", "2026-02-01")])
    assert home.index("I-002") < home.index("I-001")


def test_every_built_review_ends_with_its_source(tmp_path):
    import subprocess, sys
    from markupsafe import escape  # what the page template escapes with
    subprocess.run([sys.executable, "-m", "mkdocs", "build", "-q", "-d", str(tmp_path)], cwd=ROOT, check=True)
    for page in LIVE:
        source = escape(build_index.read(page)[0]["source"])
        built = (tmp_path / "reviews" / page.stem / "index.html").read_text(encoding="utf-8")
        assert f"<strong>Source:</strong> {source}" in built, page.stem


RELAY = "https://relay.example.workers.dev/"


def _build_with(out, **extra):
    """Build the site with some extra: settings replaced; return the output folder."""
    import subprocess, sys
    text = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    import re
    for key, value in extra.items():
        text, n = re.subn(rf'(?m)^(\s*{key}): ".*"', lambda m: f'{m.group(1)}: "{value}"', text)
        assert n == 1, key
    cfg = ROOT / "_test_build.yml"
    cfg.write_text(text, encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-m", "mkdocs", "build", "-q", "-f", str(cfg), "-d", str(out)],
                       cwd=ROOT, check=True)
    finally:
        cfg.unlink()
    return out


def _page(out, rel):
    return (out / rel).read_text(encoding="utf-8")


def test_every_chart_opens_full_size_on_a_tap(tmp_path):
    import re
    out = _build_with(tmp_path)
    pages = sorted(out.glob("reviews/*/index.html")) + sorted(out.glob("trades/*/index.html"))
    seen = 0
    for page in pages:
        rel = page.relative_to(out).as_posix()
        html = page.read_text(encoding="utf-8")
        html = html[html.index("<article"):html.index("</article>")]  # the page's own images, not the logo
        imgs = re.findall(r"<img [^>]*>", html)
        seen += len(imgs)
        for img in imgs:
            src = re.search(r'src="([^"]+)"', img).group(1)
            assert f'<a class="zoom" href="{src}">{img}</a>' in html, (rel, src)
    assert seen > 0  # the check looked at real charts


def test_comment_form_on_every_review_and_nowhere_else(tmp_path):
    out = _build_with(tmp_path, comment_endpoint=RELAY)
    for page in LIVE:
        built = _page(out, f"reviews/{page.stem}/index.html")
        assert f'action="{RELAY}"' in built, page.stem
        assert f'name="review" value="{page.stem}"' in built, page.stem
        assert 'name="botcheck"' in built, page.stem
    for other in ["index.html", "about/index.html", "cat/index.html", "method/index.html", "science/index.html"]:
        assert RELAY not in _page(out, other), other


def test_no_comment_form_without_a_relay(tmp_path):
    out = _build_with(tmp_path, comment_endpoint="")
    for page in LIVE:
        assert 'name="botcheck"' not in _page(out, f"reviews/{page.stem}/index.html"), page.stem


def links_to_a_book(meta):
    return bool(meta.get("book") or meta.get("books"))


def test_every_book_links_to_amazon_uk_without_a_tag(tmp_path):
    out = _build_with(tmp_path, amazon_tag="")
    books = [p for p in LIVE if links_to_a_book(build_index.read(p)[0])]
    assert books
    for page in books:
        built = _page(out, f"reviews/{page.stem}/index.html")
        assert 'href="https://www.amazon.co.uk/s?k=' in built, page.stem
        assert "tag=" not in built and "Amazon Associate" not in built, page.stem
    about = _page(out, "about/index.html")
    assert "No affiliate links." in about and "commission" not in about and "AFFILIATE" not in about


def test_amazon_tag_goes_on_every_book_link_with_its_disclosure(tmp_path):
    out = _build_with(tmp_path, amazon_tag="test-21")
    about = _page(out, "about/index.html")
    assert "small commission" in about and "never affects a verdict" in about and "No affiliate links" not in about
    for page in LIVE:
        built = _page(out, f"reviews/{page.stem}/index.html")
        if links_to_a_book(build_index.read(page)[0]):
            assert built.count("&amp;tag=test-21") == built.count("amazon.co.uk/s?k=") and "As an Amazon Associate I earn from qualifying purchases" in built
        else:
            assert "amazon.co.uk" not in built, page.stem


def test_home_shows_the_verdict_word_in_its_colour():
    meta = {"id": "I-001", "title": "t", "verdict": "Avoid", "source": "s", "reviewed": "2026-01-01", "code": "tests"}
    assert '<span class="verdict avoid">Avoid</span>' in build_index.home([meta])












def test_every_verdict_code_has_a_readers_word():
    words = [build_index.LABEL[v] for v in build_index.VERDICTS]
    assert words == ["Tradeable", "Marginal", "Avoid", "Too few trades", "Verdict pending"]


# Each review's average trade on the author's data and on the data it was judged on: the study's own numbers
# (the key path down to the number).
BOOK_AND_JUDGED = {
    "I-039": ("replications/outside_month/numbers.json", ["windows", "book 1993-2003", "trade_mean"],
              ["windows", "out of sample", "trade_mean"]),
    "I-029": ("replications/month_end_panic/numbers.json", ["windows", "from_close", "QQQ, book years", "trade_mean"],
              ["windows", "from_close", "QQQ, after June 2003", "trade_mean"]),
    "I-033": ("replications/four_down/numbers.json", ["windows", "fourth_only", "book years, both", "trade_mean"],
              ["windows", "fourth_only", "from 2004, both", "trade_mean"]),
    "I-037": ("replications/autumn_seasonal/numbers.json", ["windows", "the author's 1990-2020", "trade_mean"],
              ["windows", "judged: outside 1990-2020", "trade_mean"]),
    "I-041": ("replications/rsi_powerzones/numbers.json", ["SPY", "periods", "to 2017", "30/25", "avg_net"],
              ["SPY", "verdict", "trade_mean"]),
    "I-063": ("replications/santa_rally/home.json", ["in_book"], ["after"]),
    "I-065": ("replications/adaptive_allocation/home.json", ["in_book"], ["after"]),  # a portfolio: its average month
    "I-073": ("replications/double_sevens/page.json", ["to 2007", "trades", "mean"], ["2008 on", "trades", "mean"]),
    "I-002": ("replications/fed_days/page.json", ["1994-March 2011", "net_average"], ["April 2011 on", "net_average"]),
}


NO_VERDICT = ("pending", "not judged")  # only these may be missing from the home page's chart


@pytest.mark.parametrize("page", REVIEWS, ids=lambda p: p.stem)
def test_in_book_and_after_are_the_studys_own_numbers(page):
    import json
    from functools import reduce
    meta = build_index.read(page)[0]
    if page.stem not in BOOK_AND_JUDGED:
        assert "in_book" not in meta and "after" not in meta, page.stem
        assert meta["verdict"] in NO_VERDICT, (
            f"{page.stem} is judged, so the home page needs its average trade: put in_book and after in its front "
            "matter and where they come from in BOOK_AND_JUDGED")
        return
    path, book, judged = BOOK_AND_JUDGED[page.stem]
    numbers = json.loads((ROOT / path).read_text(encoding="utf-8"))
    window = lambda keys: reduce(lambda d, k: d[k], keys, numbers)
    assert meta["in_book"] == pytest.approx(window(book), abs=5e-6)
    assert meta["after"] == pytest.approx(window(judged), abs=5e-6)


def test_trades_on_page_reads_exhibit_ones_count():
    assert build_index.trades_on_page("# X\n\n![Exhibit 1](a.png)\n\n1,088 trades, 53% winners, adding up to") == 1088
    with pytest.raises(ValueError):
        build_index.trades_on_page("# A page with no trade count\n")


def _dash(**kw):
    from datetime import date
    live = [_m("I-1", "Tradeable") | {"in_book": 0.0245, "after": -0.0000394}, _m("I-2", "Marginal"), _m("I-3"),
            _m("I-4", "pending")]
    return build_index.dashboard(live, kw.get("trades", {"I-1": 88, "I-3": 12}))


def test_dashboard_tiles_count_ideas_tradeable_trades_and_the_next_bar():
    import re
    html = _dash()
    tile = lambda name: re.search(rf'<div class="lab">{name}</div><div class="num mono">([^<]+)</div>', html).group(1)
    assert tile("Ideas tested") == "4"
    assert tile("Tradeable") == "1"
    assert tile("Trades analysed") == "100"
    assert tile("Bar for the next idea") == "t ≥ 2.33"  # tools/bar.py tradeable_t(5): the 5th idea
    for word, n in [("Tradeable", 1), ("Marginal", 1), ("Avoid", 1), ("Verdict pending", 1)]:
        assert f'<span class="verdict {build_index.VERDICTS[build_index.CODE[word]]}">{word}</span> <span class="mono">{n}</span>' in html


def test_dashboard_chart_and_table_show_book_and_after_only_where_known():
    html = _dash()
    chart = html.split('<svg class="slope"', 1)[1].split("</svg>", 1)[0]
    assert "TI-1<" in chart and "TI-2<" not in chart
    assert "+2.45%" in chart and "−0.00%" in chart
    row = lambda rid: next(l for l in html.splitlines() if f"[{rid} T{rid}]" in l)
    assert "+2.45%" in row("I-1") and "−0.00%" in row("I-1")
    assert row("I-2").count("—") == 2
    assert "[Trades](trades/I-1.md)" in row("I-1") and "Trades" not in row("I-2")


def test_chart_note_counts_the_reviews_that_did_worse_when_judged():
    with_figures = lambda i, book, judged: _m(i) | {"in_book": book, "after": judged}
    page = build_index.dashboard([with_figures("I-1", 0.02, 0.01), with_figures("I-2", 0.01, 0.02), _m("I-3")], {})
    assert "1 of 2 ideas made less on data the author never used.</div>" in page


@pytest.mark.parametrize("reviews", [1, 8, 12])
def test_chart_labels_never_touch_each_other_or_leave_the_chart(reviews):
    import re
    metas = [_m(f"I-{i}") | {"in_book": 0.0001 * i, "after": -0.03} for i in range(reviews - 1)]  # all at the bottom
    chart = build_index.slope(metas + [_m("I-99") | {"in_book": 0.03, "after": 0.03}])
    height = int(re.search(r'viewBox="0 0 430 (\d+)"', chart).group(1))
    for side in ("150", "280"):
        names = sorted(int(y) for y in re.findall(rf'<text x="{side}" y="(\d+)" class="name"', chart))
        assert len(names) == reviews and names[0] >= 31 + 12 and names[-1] + 15 < height
        assert all(b - a >= 28 for a, b in zip(names, names[1:])), names


def test_every_chart_line_runs_from_its_own_name_to_its_own_name():
    """The Santa Claus rally and RSI(4) start 0.03% apart: a line drawn at the exact figure sat beside another
    review's label. The colour is a style because the stylesheet overrides `fill=`."""
    import re
    metas = [m for m in (build_index.read(p)[0] for p in REVIEWS) if "in_book" in m]
    chart = build_index.slope(metas)
    lines = re.findall(r'<line x1="160" y1="(\d+)" x2="270" y2="(\d+)" stroke="(#\w+)" stroke-width="2.2"/>', chart)
    assert len(lines) == len(metas) == len(set(lines)) > 5
    for m in metas:
        colour, ends = build_index.COLOUR[m["verdict"]], []
        for x, key in (("150", "in_book"), ("280", "after")):
            found = re.search(rf'<text x="{x}" y="(\d+)" class="name"[^>]*>{re.escape(m["title"])}</text>'
                              rf'<text x="{x}" [^>]*style="fill:{colour}">{re.escape(build_index.pct(m[key]))}<', chart)
            assert found, (m["id"], key)
            ends.append(int(found.group(1)) + 3)
        assert any(abs(int(a) - ends[0]) <= 1 and abs(int(b) - ends[1]) <= 1 and c == colour for a, b, c in lines), m["id"]
        assert (ends[1] > ends[0]) == (m["after"] < m["in_book"]), f"{m['id']}: the line falls when the result fell"


@pytest.mark.parametrize("reviews", [2, 8, 12, 40])
def test_the_chart_stays_right_whatever_the_next_reviews_bring(reviews):
    """Random results, many of them close: every line slopes the way its result went, no two names touch, the higher
    result is always the higher name, and nothing leaves the chart. The first spacing rule failed 1 chart in 3 at 8
    reviews and every one at 20."""
    import random
    import re
    rng = random.Random(1)
    for _ in range(200):
        metas = [_m(f"I-{i}", reviewed=f"2026-{1 + i // 28:02}-{1 + i % 28:02}") | {
            "in_book": rng.gauss(0.011, 0.008), "after": rng.gauss(0.003, 0.008)} for i in range(reviews)]
        chart = build_index.slope(metas)
        shown = metas[-build_index.MOST_ON_CHART:]  # the newest
        ends = {m["id"]: [int(re.search(rf'<text x="{x}" y="(\d+)" class="name"[^>]*>T{m["id"]}<', chart).group(1))
                          for x in ("150", "280")] for m in shown}
        assert chart.count('class="name"') == 2 * len(shown)
        for m in shown:
            left, right = ends[m["id"]]
            assert (right > left) == (m["after"] < m["in_book"]), m
        for side, key in enumerate(("in_book", "after")):
            down = [ends[m["id"]][side] for m in sorted(shown, key=lambda m: -m[key])]
            assert all(b - a >= 28 for a, b in zip(down, down[1:])) and down[0] >= 43, down
            assert down[-1] + 15 < int(re.search(r'viewBox="0 0 430 (\d+)"', chart).group(1))


def test_a_long_name_is_cut_at_a_word_and_a_crowded_chart_says_what_it_leaves_out():
    figures = {"in_book": 0.01, "after": 0.02}
    chart = build_index.slope([_m("I-1") | figures | {"title": "A very long name for a trading idea nobody can fit"}])
    assert chart.count(">A very long name for a…<") == 2
    many = [_m(f"I-{i}") | figures for i in range(build_index.MOST_ON_CHART + 1)]
    note = f"The chart shows the {build_index.MOST_ON_CHART} newest; the table below has them all."
    assert note in build_index.dashboard(many, {}) and note not in build_index.dashboard(many[1:], {})


def test_santas_judged_average_is_the_published_trades_own():
    import csv
    with open(ROOT / "docs" / "files" / "I-063" / "trades.csv", encoding="utf-8") as f:
        net = [float(r["return_before_costs"]) - 0.001 for r in csv.DictReader(f) if r["line"] == "equities"]
    meta = build_index.read(ROOT / "docs" / "reviews" / "I-063.md")[0]
    assert meta["after"] == pytest.approx(sum(net) / len(net), abs=5e-6)


def test_the_next_bar_counts_tests_not_reviews(tmp_path):
    for code, plan in [("one", "t ≥ 2.39 (`tools/bar.py 6`)"), ("three", "`bar.py 23`, `bar.py 24 --sd 1`, `tools/bar.py 25`")]:
        (tmp_path / code).mkdir()
        (tmp_path / code / "PLAN.md").write_text(plan, encoding="utf-8")
    live = [_m("I-1") | {"code": "one"}, _m("I-2") | {"code": "none", "also_code": ["three"]}]
    assert build_index.tests_run(live, tmp_path) == 25
    assert build_index.tests_run(live[:1], tmp_path) == 6
    assert build_index.tests_run([_m("I-3") | {"code": "none"}] * 3, tmp_path) == 3  # no plan: one a review
    assert "t ≥ 2.89" in build_index.dashboard(live, {}, tests=25)


def test_a_review_judged_on_other_markets_is_explained_and_has_no_place_in_the_count():
    figures = {"in_book": 0.01, "after": 0.02}
    santa, other = _m("I-063") | figures, _m("I-1") | figures
    lines = lambda *metas: build_index.slope(list(metas)).count('stroke-width="2.2"')
    assert lines(santa, other) == 2
    html = build_index.dashboard([santa, other], {})
    assert "0 of 1 ideas made less" in html and html.count("TI-063 compares different markets") == 2  # chart and table
    assert "different markets" not in build_index.dashboard([other], {})


def test_every_page_carries_a_share_preview_of_its_own(tmp_path):
    out = _build_with(tmp_path)
    tag = lambda html, name: re.search(rf'<meta property="og:{name}" content="([^"]*)"', html).group(1)
    pages = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("index.html")}
    for rel, html in pages.items():
        assert tag(html, "title") and tag(html, "url").endswith(rel.removesuffix("index.html")), rel
        assert (out / tag(html, "image").split("/cat-reviews/")[1]).exists(), rel
        assert f'<meta name="description" content="{tag(html, "description")}">' in html, rel
    reviews = [tag(html, "description") for rel, html in pages.items() if rel.startswith("reviews/")]
    assert len(set(reviews)) == len(reviews) == len(LIVE)
    for page in LIVE:
        pending = build_index.read(page)[0]["verdict"] == "pending"
        assert ("never used" in tag(pages[f"reviews/{page.stem}/index.html"], "description")) != pending, page.stem


def test_the_built_home_page_shows_the_bar_after_the_tests_run_so_far(tmp_path):
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from bar import tradeable_t
    tests = build_index.tests_run([build_index.read(p)[0] for p in LIVE])
    assert tests > len(LIVE)  # else this could not tell tests from reviews
    assert f"t ≥ {tradeable_t(tests + 1):.2f}" in _page(_build_with(tmp_path), "index.html")


def test_dashboard_points_to_the_newest_trade_page():
    html = _dash()
    strip = html.split('<div class="trade-strip">', 1)[1].split("</div>\n</div>", 1)[0]
    assert 'href="trades/I-3/"' in strip and "img/I-3/trades_money.png" in strip  # I-3 is newest of the two
    assert '<div class="trade-strip">' not in _dash(trades={})  # no trade page yet: no strip


def _queued_site(tmp_path, coming=None):
    """A copy of the site with one review due in the future and one due in the past; built.
    `coming`: the text of docs/coming.yml in the copy (else the real one)."""
    import shutil, subprocess, sys
    from datetime import date, timedelta
    docs = tmp_path / "docs"
    shutil.copytree(ROOT / "docs", docs, dirs_exist_ok=True)
    if coming is not None:
        (docs / "coming.yml").write_text(coming, encoding="utf-8")
    template = (ROOT / "docs" / "reviews" / "I-039.md").read_text(encoding="utf-8")
    for rid, when in [("I-998", date.today() + timedelta(days=30)), ("I-997", date.today() - timedelta(days=1))]:
        text = template.replace("id: I-039", f"id: {rid}").replace("title: Outside month", f"title: Queued {rid}")
        text = text.replace("reviewed: ", f"publish: {when.isoformat()}\nreviewed: ", 1)
        (docs / "reviews" / f"{rid}.md").write_text(text, encoding="utf-8")
        (docs / "trades").mkdir(exist_ok=True)
        (docs / "trades" / f"{rid}.md").write_text(f"# {rid}: every trade\n\n12 trades, 50% winners.\n",
                                                   encoding="utf-8")
        (docs / "details").mkdir(exist_ok=True)
        (docs / "details" / f"{rid}.md").write_text(f"# {rid}: the details\n", encoding="utf-8")
    cfg = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    cfg = cfg.replace("docs_dir: docs", f"docs_dir: {docs.as_posix()}")
    cfg = cfg.replace("  - hooks/publish.py", f"  - {(ROOT / 'hooks' / 'publish.py').as_posix()}")
    cfg = cfg.replace("custom_dir: overrides", f"custom_dir: {(ROOT / 'overrides').as_posix()}")
    (tmp_path / "mkdocs.yml").write_text(cfg, encoding="utf-8")
    out = tmp_path / "site"
    subprocess.run([sys.executable, "-m", "mkdocs", "build", "-q", "-f", str(tmp_path / "mkdocs.yml"), "-d", str(out)],
                   check=True)
    return out


def test_a_queued_review_stays_hidden_until_its_date(tmp_path):
    out = _queued_site(tmp_path)
    home = (out / "index.html").read_text(encoding="utf-8")
    assert not (out / "reviews" / "I-998").exists()
    assert "I-998" not in home
    menu = (out / "reviews" / "I-039" / "index.html").read_text(encoding="utf-8")
    assert "I-998" not in menu
    assert "I-997 Queued I-997" in menu  # in the menu with no line in mkdocs.yml: the hook builds it
    assert (out / "reviews" / "I-997" / "index.html").exists() and "I-997" in home
    assert "I-039" in home and "<!-- LIVE -->" not in home



def test_a_details_page_waits_for_its_review_and_stays_out_of_the_menu(tmp_path):
    out = _queued_site(tmp_path)
    assert not (out / "details" / "I-998").exists() and (out / "details" / "I-997" / "index.html").exists()
    assert "details/I-997" not in (out / "reviews" / "I-039" / "index.html").read_text(encoding="utf-8")


def test_a_trade_page_is_built_and_linked_only_with_its_live_review(tmp_path):
    out = _queued_site(tmp_path)
    assert not (out / "trades" / "I-998").exists()
    assert (out / "trades" / "I-997" / "index.html").exists()
    review = (out / "reviews" / "I-997" / "index.html").read_text(encoding="utf-8")
    assert 'href="../../trades/I-997/"' in review and "Every trade, exhibit by exhibit" in review
    other = (out / "reviews" / "I-039" / "index.html").read_text(encoding="utf-8")
    assert "trades/I-997" not in other and "trades/I-998" not in other  # not in the menu
    no_page = (out / "reviews" / "I-018" / "index.html").read_text(encoding="utf-8")
    assert "Every trade, exhibit by exhibit" not in no_page  # I-018 has no trade page


def _m(rid, verdict="Avoid", book=None, code="c", reviewed="2026-12-05", related=None):
    m = {"id": rid, "title": f"T{rid}", "verdict": verdict, "source": "s", "reviewed": reviewed, "code": code}
    return {**m, **({"book": book} if book else {}), **({"related": related} if related else {})}


def test_read_next_prefers_related_then_book_then_code_then_newest():
    metas = [_m("I-1", book="B", code="x"), _m("I-2", book="B"), _m("I-3", code="x"), _m("I-4", reviewed="2027-01-01"),
             _m("I-5", code="y", related=["I-9", "I-3"])]
    ids = lambda m: [o["id"] for o in build_index.read_next(m, metas)]
    assert ids(metas[0]) == ["I-2", "I-3"]                 # same book, then same code
    assert ids(metas[4]) == ["I-3", "I-4"]                 # related (I-9 isn't live: skipped), then newest
    assert all(m["id"] not in ids(m) and len(ids(m)) == 2 for m in metas)


def test_home_shows_the_scoreboard_of_live_reviews_only(tmp_path):
    out = _queued_site(tmp_path)
    home = (out / "index.html").read_text(encoding="utf-8")
    tested = f'<div class="lab">Ideas tested</div><div class="num mono">{len(LIVE) + 1}</div>'
    assert tested in home                                 # I-997 is live, I-998 is queued: not counted
    assert 'href="trades/I-997/"' in home and "trades/I-998" not in home  # newest live trade page, never a queued one


def test_home_is_dark_with_the_logo_beside_the_headline(tmp_path):
    out = _build_with(tmp_path)
    home = _page(out, "index.html")
    assert 'data-md-color-scheme="slate"' in home and 'data-md-component="palette"' not in home  # dark, no toggle
    hero = home.split('<div class="hero">', 1)[1].split('<div class="hero-end">', 1)[0]
    assert '<div class="hero-logo" role="img" aria-label="CAT logo' in hero and "<h1" in hero
    assert '<a class="zoom"' not in hero  # the logo is not a chart


def test_every_live_review_has_two_read_next_links_to_live_reviews(tmp_path):
    import re
    out = _queued_site(tmp_path)
    for page in [*LIVE, Path("I-997.md")]:
        built = (out / "reviews" / page.stem / "index.html").read_text(encoding="utf-8")
        assert 'id="read-next"' in built, page.stem
        section = built.split('id="read-next"', 1)[1].split("</ul>", 1)[0]
        links = re.findall(r'href="\.\./(I-\d+)/"', section)
        assert len(links) == 2 and page.stem not in links and "I-998" not in links, (page.stem, links)


def test_is_live_on_its_day_not_before():
    from datetime import date
    m = {"publish": "2027-01-12"}
    assert not build_index.is_live(m, date(2027, 1, 11))
    assert build_index.is_live(m, date(2027, 1, 12))
    assert build_index.is_live({}, date(2000, 1, 1))


def test_feed_lists_live_reviews_only_newest_first(tmp_path):
    import xml.etree.ElementTree as ET
    out = _queued_site(tmp_path)
    root = ET.fromstring((out / "feed.xml").read_text(encoding="utf-8"))
    links = [i.findtext("link") for i in root.iter("item")]
    assert not any("I-998" in l for l in links)                       # queued: not in the feed yet
    from email.utils import parsedate_to_datetime
    dates = [parsedate_to_datetime(i.findtext("pubDate")) for i in root.iter("item")]
    assert dates == sorted(dates, reverse=True)                        # newest first
    assert "https://doubler2000.github.io/cat-reviews/reviews/I-997/" in links  # due yesterday: in
    assert len(links) == len(LIVE) + 1
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "feed.xml" in home and 'type="application/rss+xml"' in home


def test_summary_is_the_idea_and_the_verdict_as_plain_text():
    body = ("\n# I-1 X <span>Avoid</span>\n\n**The idea.** Buy QQQ after a *1%* fall\n([book](https://x)).\n\n"
            "**Verdict: Avoid.** It loses: −0.02% a trade.\n\n![chart](a.png)\n\n## Result\n\nTable.\n")
    assert build_index.summary(body) == ("The idea. Buy QQQ after a 1% fall (book).\n\n"
                                         "Verdict: Avoid. It loses: −0.02% a trade.")


def test_summary_falls_back_to_the_subtitle():
    body = "\n# I-018 A century <span>pending</span>\n\n*Reproducing the paper: what matched.*\n\nLong text.\n"
    assert build_index.summary(body) == "Reproducing the paper: what matched."


def test_feed_carries_each_reviews_summary_and_source(tmp_path):
    import xml.etree.ElementTree as ET
    out = _build_with(tmp_path)
    items = {i.findtext("link").rstrip("/").rsplit("/", 1)[1]: i.findtext("description")
             for i in ET.fromstring((out / "feed.xml").read_text(encoding="utf-8")).iter("item")}
    for page in LIVE:
        meta, body = build_index.read(page)
        assert items[page.stem].startswith(build_index.summary(body)), page.stem
        assert items[page.stem].endswith("Source: " + str(meta["source"])), page.stem
    assert "Verdict: Avoid." in items["I-029"] and "**" not in items["I-029"]


def test_no_subscribe_box_without_a_newsletter(tmp_path):
    out = _build_with(tmp_path, buttondown="")
    for rel in ["index.html", f"reviews/{LIVE[0].stem}/index.html"]:
        assert "embed-subscribe" not in _page(out, rel), rel


def test_subscribe_box_on_every_page_posts_to_the_newsletter(tmp_path):
    out = _build_with(tmp_path, buttondown="catreviews")
    pages = ["index.html", "about/index.html", "method/index.html"]
    pages += [f"reviews/{p.stem}/index.html" for p in LIVE]
    for rel in pages:
        assert 'action="https://buttondown.com/api/emails/embed-subscribe/catreviews"' in _page(out, rel), rel


def test_menu_links_to_the_free_subscription(tmp_path):
    out = _build_with(tmp_path)
    for rel in ["index.html", f"reviews/{LIVE[0].stem}/index.html"]:
        page = _page(out, rel)
        assert 'href="https://buttondown.com/catreviews"' in page and "Subscribe (free)" in page, rel


def test_every_page_shows_the_cat_logo_and_uses_it_as_the_tab_icon(tmp_path):
    out = _build_with(tmp_path)
    assert (out / "img" / "logo.svg").is_file()
    for rel in ["index.html", f"reviews/{LIVE[0].stem}/index.html"]:
        page = _page(out, rel)
        assert 'rel="icon" href="' in page and 'img/logo.svg"' in page.split('rel="icon"', 1)[1][:80], rel
        assert 'class="md-header__button md-logo"' in page and 'logo.svg" alt="logo"' in page, rel


def test_coming_shows_the_next_queued_review_and_drops_it_on_its_day():
    from datetime import date
    entries = [{"id": "I-050", "title": "Later", "publish": date(2026, 12, 15), "teaser": "Later one."},
               {"id": "I-049", "title": "Next", "publish": date(2026, 12, 8), "teaser": "Next one."}]
    box = build_index.coming(entries, date(2026, 12, 5))
    assert "Coming Tuesday 8 December: I-049 Next" in box and "Next one." in box and "I-050" not in box
    assert "I-050 Later" in build_index.coming(entries, date(2026, 12, 8))     # its day: I-049 is live, not coming
    assert build_index.coming(entries, date(2026, 12, 15)) == ""
    assert build_index.coming([], date(2026, 12, 5)) == ""


def test_home_shows_the_teaser_until_its_day(tmp_path):
    import yaml
    from datetime import date, timedelta
    (tmp_path / "docs").mkdir()
    soon, gone = date.today() + timedelta(days=3), date.today() - timedelta(days=1)
    coming = [{"id": "I-996", "title": "Soon", "publish": soon, "teaser": "A teaser for soon."},
              {"id": "I-995", "title": "Gone", "publish": gone, "teaser": "Already out."}]
    out = _queued_site(tmp_path, coming=yaml.safe_dump(coming))
    home = (out / "index.html").read_text(encoding="utf-8")
    assert "A teaser for soon." in home and "I-996 Soon" in home
    assert "Already out." not in home
    assert not (out / "coming.yml").exists()


def test_tools_page_quotes_the_simulations_own_numbers():
    """Every simulated number on the Learn tools page is the one learn/sims.py wrote (no typed numbers):
    chances as counts ("1 in 45"), returns in % only, never "pp"."""
    n = json.loads((ROOT / "learn" / "numbers.json").read_text(encoding="utf-8"))
    page = (ROOT / "docs" / "learn" / "quant" / "tools.md").read_text(encoding="utf-8")
    one_in = lambda share: f"1 in {round(1 / share)}"
    pct = lambda x: f"{x * 100:.2f}%"
    tv, oos, base, rb, pw, ov, wf, co = (n[k] for k in ("t_value", "out_of_sample", "baseline", "rising_bar", "power",
                                                         "overlap", "worst_fills", "concentration"))
    expected = [f"{round(tv['share_t2'] * tv['runs'])} of them", one_in(tv["share_t2"]), one_in(tv["known"]),
                f"t = {tv['largest_t']:.2f}",
                one_in(oos["share_t2_in"]), one_in(oos["share_t2_out"]), f"{oos['median_t_out']:.2f}".replace("-", "−"),
                f"{base['yearly_drift'] * 100:.1f}%", one_in(base["share_t2_vs_baseline"]),
                f"{round(base['share_t2_vs_baseline'] * base['runs'])} runs in {base['runs']:,}",
                f"{round(rb['share_any_own_bar'] * rb['runs'])} batches of {rb['runs']:,}**, about {one_in(rb['share_any_own_bar'])}",
                f"up to {ov['long_lags']} days", one_in(ov["share_nw_long"]), one_in(ov["share_nw"]),
                f"(+{pct(wf['trade_worst'] - wf['edge_worst'])})",
                f"{round(rb['share_best_t2'] * rb['runs']):,} of the {rb['runs']:,}", f"t ≥ {rb['bar']:.2f}",
                f"{round(rb['share_best_bar'] * rb['runs'])} batches of", one_in(rb["share_best_bar"]),
                f"t ≥ {pw['bar']:.2f}", one_in(pw["share_clears"]), one_in(pw["formula"]), pct(pw["detectable_edge"]), f"**{pw['cases_needed']}**",
                pct(pw["edge"]), one_in(ov["known"]),
                pct(wf["true_edge"]), pct(wf["edge_close"]), f"loses {pct(-wf['trade_worst'])}", f"{pct(-wf['edge_worst'])} worse", pct(wf["mean_range"]),
                f"**{co['share_best_1'] * 100:.0f}%**", pct(co["edge_all"]), pct(co["edge_without_best"]),
                f"{co['t_all']:.2f}", f"{co['t_without_best']:.2f}"]
    assert [x for x in expected if x not in page] == []
    assert " pp" not in page


def test_every_review_link_to_a_learn_section_lands_on_a_heading():
    from markdown.extensions.toc import slugify
    tools = (ROOT / "docs" / "learn" / "quant" / "tools.md").read_text(encoding="utf-8")
    anchors = {slugify(line.lstrip("# ").strip(), "-") for line in tools.splitlines() if line.startswith("## ")}
    used = {a for f in (ROOT / "docs" / "reviews").glob("I-*.md")
            for a in re.findall(r"learn/quant/tools\.md#([\w-]+)", f.read_text(encoding="utf-8"))}
    assert used and used - anchors == set()


def test_no_page_says_pp():
    """Returns and edges are in % on every page, never "pp" beside "%" (his ruling, 2026-12-09)."""
    pages = [f for f in (ROOT / "docs").rglob("*.md")]
    assert [f.name for f in pages if re.search(r"\bpp\b", f.read_text(encoding="utf-8"))] == []


# A journal paper, written *Journal* 58(4) or *Journal*, 58(4).
PAPER = re.compile(r"\*[^*]+\*,?\s+\d+\([\w, /–-]+\)")
# Written before a DOI was asked for.
BEFORE_DOIS = {"I-063", "I-065", "I-073", "science"}


def papers_without_doi(text):
    """The entries that cite more journal papers than they give DOIs. A paper that has none says so: (no DOI)."""
    entries = re.split(r"\n\s*\n|\n(?=\s*- )", text)
    return [e.strip() for e in entries if len(PAPER.findall(e)) > e.count("](https://doi.org/10.") + e.count("(no DOI)")]


def test_a_paper_without_a_doi_is_found():
    paper = '- A. Writer, "Title", *Some Journal* 58(4), 2002'
    assert papers_without_doi(paper) == [paper]
    assert papers_without_doi(paper + ", [doi:10.1/x](https://doi.org/10.1/x)") == papers_without_doi(paper + " (no DOI)") == []


@pytest.mark.parametrize("page", sorted((ROOT / "docs").rglob("*.md")), ids=lambda p: p.stem)
def test_every_paper_has_its_doi(page):
    if page.stem in BEFORE_DOIS:
        pytest.skip("written before DOIs were asked for")
    assert papers_without_doi(page.read_text(encoding="utf-8")) == []
