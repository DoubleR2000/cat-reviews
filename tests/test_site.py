"""The website: every review page carries what a verdict needs, and the home page lists every review."""
import importlib.util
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
    assert f'class="verdict {build_index.VERDICTS[meta["verdict"]]}"' in body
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
    for other in ["index.html", "about/index.html", "cat/index.html", "method/index.html"]:
        assert RELAY not in _page(out, other), other


def test_no_comment_form_without_a_relay(tmp_path):
    out = _build_with(tmp_path, comment_endpoint="")
    for page in LIVE:
        assert 'name="botcheck"' not in _page(out, f"reviews/{page.stem}/index.html"), page.stem


def test_every_book_links_to_amazon_uk_without_a_tag(tmp_path):
    out = _build_with(tmp_path, amazon_tag="")
    books = [p for p in LIVE if build_index.read(p)[0].get("book")]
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
        if build_index.read(page)[0].get("book"):
            assert "&amp;tag=test-21" in built and "As an Amazon Associate I earn from qualifying purchases" in built
        else:
            assert "amazon.co.uk" not in built, page.stem


def test_home_shows_the_verdict_word_in_its_colour():
    meta = {"id": "I-001", "title": "t", "verdict": "Avoid", "source": "s", "reviewed": "2026-01-01", "code": "tests"}
    assert '<span class="verdict avoid">Avoid</span>' in build_index.home([meta])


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
        (docs / "trades" / f"{rid}.md").write_text(f"# {rid}: every trade\n\nExhibits.\n", encoding="utf-8")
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


def test_scoreboard_counts_each_verdict():
    line = build_index.scoreboard([_m("I-1"), _m("I-2"), _m("I-3", "Marginal"), _m("I-4", "pending")])
    assert line.startswith("**4 ideas tested:**")
    assert '0 <span class="verdict tradeable">Tradeable</span>' in line and '1 <span class="verdict marginal">Marginal</span>' in line
    assert '2 <span class="verdict avoid">Avoid</span>' in line and '1 <span class="verdict pending">verdict pending</span>' in line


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
    assert f"{len(LIVE) + 1} ideas tested:" in home      # I-997 is live, I-998 is queued: not counted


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
