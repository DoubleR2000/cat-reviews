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


def _build_with_key(key, out):
    """Build the site with extra.web3forms_key set to `key`; return the output folder."""
    import subprocess, sys
    text = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    cfg = ROOT / "_test_comment_form.yml"
    cfg.write_text(text.replace('web3forms_key: ""', f'web3forms_key: "{key}"'), encoding="utf-8")
    try:
        subprocess.run([sys.executable, "-m", "mkdocs", "build", "-q", "-f", str(cfg), "-d", str(out)],
                       cwd=ROOT, check=True)
    finally:
        cfg.unlink()
    return out


def test_comment_form_on_every_review_and_nowhere_else(tmp_path):
    out = _build_with_key("TESTKEY123", tmp_path)
    for page in REVIEWS:
        meta = build_index.read(page)[0]
        built = (out / "reviews" / page.stem / "index.html").read_text(encoding="utf-8")
        assert 'action="https://api.web3forms.com/submit"' in built, page.stem
        assert 'name="access_key" value="TESTKEY123"' in built, page.stem
        assert f"CAT reviews comment: {meta['id']} " in built, page.stem
        assert 'name="botcheck"' in built, page.stem
    for other in ["index.html", "about/index.html", "cat/index.html", "method/index.html"]:
        assert "api.web3forms.com" not in (out / other).read_text(encoding="utf-8"), other


def test_no_comment_form_without_a_key(tmp_path):
    out = _build_with_key("", tmp_path)
    for page in REVIEWS:
        built = (out / "reviews" / page.stem / "index.html").read_text(encoding="utf-8")
        assert "api.web3forms.com" not in built, page.stem


def test_home_shows_the_verdict_word_in_its_colour():
    meta = {"id": "I-001", "title": "t", "verdict": "Avoid", "source": "s", "reviewed": "2026-01-01", "code": "tests"}
    assert '<span class="verdict avoid">Avoid</span>' in build_index.home([meta])
