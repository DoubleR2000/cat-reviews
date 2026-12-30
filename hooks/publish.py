"""MkDocs hook: a review whose `publish` date is still to come is left out of the site.

A finished review waits in docs/reviews/ with `publish: YYYY-MM-DD` in its front matter. Until that
date (UTC) it is not built, not in the menu, not on the home page. A review pushed before its date appears
on the next build from its date on (the publisher starts one that morning). A review without `publish` is live.

The Reviews menu is built here from the live pages, so a new review never edits mkdocs.yml.

The front page's dashboard (build_index.dashboard: tiles, verdict counts, chart, review table) is filled here
from the live reviews and their trade pages (the marker in
docs/index.md), with the next review's teaser from docs/coming.yml above them until its day
(build_index.coming), and every review ends with "Read next": two other live reviews (build_index.read_next).

A review's companion page, docs/trades/<id>.md (made by tools/trade_report.py), is built only while its
review is live, is linked from the end of the review, and stays out of the menu (not_in_nav in mkdocs.yml).
A long review's second page, docs/details/<id>.md, is treated the same way; the review's own text links to it.
"""
import html
import re
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_index  # noqa: E402

MARKER = "<!-- REVIEWS -->"
COMING = "coming.yml"  # docs/coming.yml: the next reviews' teasers; excluded from the built site in mkdocs.yml
REVIEWS = "Reviews"  # the menu section this hook fills with the live reviews
TRADES = "trades"  # docs/trades/<id>.md: a review's every-trade page
DETAILS = "details"  # docs/details/<id>.md: a long review's second page, linked from its text
TRADES_LINK = "Every trade, exhibit by exhibit"
_hidden: set[str] = set()


def today():
    return datetime.now(timezone.utc).date()


def on_config(config):
    docs = Path(config["docs_dir"])
    pages = sorted((docs / "reviews").glob("*.md"))
    metas = {p.name: build_index.read(p)[0] for p in pages}
    _hidden.clear()
    _hidden.update(f"reviews/{n}" for n, m in metas.items() if not build_index.is_live(m, today()))
    _hidden.update(f"{part}/{n}" for part in (TRADES, DETAILS) for n in metas if f"reviews/{n}" in _hidden)
    live = [{f'{m["id"]} {m["title"]}': f"reviews/{n}"} for n, m in metas.items() if f"reviews/{n}" not in _hidden]
    config["nav"] = [{REVIEWS: live} if isinstance(i, dict) and REVIEWS in i else i for i in config["nav"]]
    return config


def on_files(files, config):
    for f in [f for f in files if f.src_uri in _hidden]:
        files.remove(f)
    return files


AFFILIATE = "<!-- AFFILIATE -->"
NO_LINKS = "No affiliate links."
WITH_TAG = ("Book links go to Amazon UK with my associate tag: if you buy, I earn a small commission at no cost "
            "to you. It never affects a verdict.")


def _live(config):
    docs = Path(config["docs_dir"])
    metas = [{**meta, "summary": build_index.summary(body)}
             for meta, body in map(build_index.read, sorted((docs / "reviews").glob("*.md")))]
    return [m for m in metas if build_index.is_live(m, today())]


_IMG = re.compile(r'<img [^>]*src="([^"]+)"[^>]*>')


def on_page_content(content, page, config, files):
    """Every chart in a page opens full size on a tap: a phone shows it full screen, where pinch-zoom works."""
    return _IMG.sub(lambda m: f'<a class="zoom" href="{m.group(1)}">{m.group(0)}</a>', content)


def on_post_build(config):
    out = Path(config["site_dir"]) / build_index.FEED
    out.write_text(build_index.feed(_live(config), config["site_url"]), encoding="utf-8")


def _description(meta, markdown, src: str) -> str | None:
    """What a shared link or a search result says under the title; None on a page with nothing of its own to say."""
    if meta.get("verdict") == "pending":
        return f"{meta['source']}: rebuilt from the published rules. Verdict pending."
    if "source" in meta:
        return f"{meta['source']}: tested after costs, on data its author never used."
    if src.startswith(f"{TRADES}/"):
        return "Every trade of the review, exhibit by exhibit: where the money comes from, and when it works best."
    text = build_index.summary(markdown).replace("`", "")
    return None if MARKER in markdown or not text else textwrap.shorten(text, 200, placeholder="…")


def on_page_markdown(markdown, page, config, files):
    if description := page.meta.get("description") or _description(page.meta, markdown, page.file.src_uri):
        page.meta["description"] = html.escape(description)  # the theme prints it as it is, inside quotes
    markdown = markdown.replace(AFFILIATE, WITH_TAG if config["extra"].get("amazon_tag") else NO_LINKS)
    if MARKER in markdown:
        live = _live(config)
        path = Path(config["docs_dir"]) / COMING
        entries = (yaml.safe_load(path.read_text(encoding="utf-8")) or []) if path.exists() else []
        teaser = build_index.coming(entries, today())
        trades = {m["id"]: build_index.trades_on_page(p.read_text(encoding="utf-8"))
                  for m in live if (p := Path(config["docs_dir"]) / TRADES / f'{m["id"]}.md').exists()}
        return markdown.replace(MARKER, build_index.dashboard(live, trades, teaser, build_index.tests_run(live)))
    if page.meta.get("id") and page.file.src_uri.startswith("reviews/"):
        md = Path(page.file.src_uri).name  # file.name has no ".md"
        if (Path(config["docs_dir"]) / TRADES / md).exists():
            markdown += f"\n\n**[{TRADES_LINK}](../{TRADES}/{md})**: the review's trades, one by one.\n"
        return markdown + build_index.read_next_section(page.meta, _live(config))
    return markdown
