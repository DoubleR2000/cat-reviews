"""The website: every review page carries what a verdict needs, and the home page lists every review."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_index", ROOT / "tools" / "build_index.py")
build_index = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_index)

REVIEWS = sorted((ROOT / "docs" / "reviews").glob("*.md"))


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
    for page in REVIEWS:
        source = escape(build_index.read(page)[0]["source"])
        built = (tmp_path / "reviews" / page.stem / "index.html").read_text(encoding="utf-8")
        assert f"<strong>Source:</strong> {source}" in built, page.stem


RELAY = "https://relay.example.workers.dev/"


def _build_with(out, **extra):
    """Build the site with some extra: settings replaced; return the output folder."""
    import subprocess, sys
    text = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    for key, value in extra.items():
        assert f'{key}: ""' in text, key
        text = text.replace(f'{key}: ""', f'{key}: "{value}"')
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


def test_comment_form_on_every_review_and_nowhere_else(tmp_path):
    out = _build_with(tmp_path, comment_endpoint=RELAY)
    for page in REVIEWS:
        built = _page(out, f"reviews/{page.stem}/index.html")
        assert f'action="{RELAY}"' in built, page.stem
        assert f'name="review" value="{page.stem}"' in built, page.stem
        assert 'name="botcheck"' in built, page.stem
    for other in ["index.html", "about/index.html", "cat/index.html", "method/index.html"]:
        assert RELAY not in _page(out, other), other


def test_no_comment_form_without_a_relay(tmp_path):
    out = _build_with(tmp_path)
    for page in REVIEWS:
        assert 'name="botcheck"' not in _page(out, f"reviews/{page.stem}/index.html"), page.stem


def test_every_book_links_to_amazon_uk_without_a_tag(tmp_path):
    out = _build_with(tmp_path)
    books = [p for p in REVIEWS if build_index.read(p)[0].get("book")]
    assert books
    for page in books:
        built = _page(out, f"reviews/{page.stem}/index.html")
        assert 'href="https://www.amazon.co.uk/s?k=' in built, page.stem
        assert "tag=" not in built and "Amazon Associate" not in built, page.stem


def test_amazon_tag_goes_on_every_book_link_with_its_disclosure(tmp_path):
    out = _build_with(tmp_path, amazon_tag="test-21")
    for page in REVIEWS:
        built = _page(out, f"reviews/{page.stem}/index.html")
        if build_index.read(page)[0].get("book"):
            assert "&amp;tag=test-21" in built and "As an Amazon Associate I earn from qualifying purchases" in built
        else:
            assert "amazon.co.uk" not in built, page.stem


def test_home_shows_the_verdict_word_in_its_colour():
    meta = {"id": "I-001", "title": "t", "verdict": "Avoid", "source": "s", "reviewed": "2026-01-01", "code": "tests"}
    assert '<span class="verdict avoid">Avoid</span>' in build_index.home([meta])
