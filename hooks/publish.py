"""MkDocs hook: a review whose `publish` date is still to come is left out of the site.

A finished review waits in docs/reviews/ with `publish: YYYY-MM-DD` in its front matter. Until that
date (UTC) it is not built, not in the menu, not on the home page. The workflow rebuilds the site every
morning, so it appears on its day with no push. A review without `publish` is live.

The home page's review table is filled here from the live reviews (the marker in docs/index.md).
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_index  # noqa: E402

MARKER = "<!-- REVIEWS -->"
_hidden: set[str] = set()


def today():
    return datetime.now(timezone.utc).date()


def on_config(config):
    docs = Path(config["docs_dir"])
    _hidden.clear()
    _hidden.update(f"reviews/{p.name}" for p in sorted((docs / "reviews").glob("*.md"))
                   if not build_index.is_live(build_index.read(p)[0], today()))
    config["nav"] = _drop(config["nav"])
    return config


def _drop(nav):
    out = []
    for item in nav:
        if isinstance(item, dict):
            (title, value), = item.items()
            if isinstance(value, list):
                out.append({title: _drop(value)})
            elif value not in _hidden:
                out.append(item)
        elif item not in _hidden:
            out.append(item)
    return out


def on_files(files, config):
    for f in [f for f in files if f.src_uri in _hidden]:
        files.remove(f)
    return files


def on_page_markdown(markdown, page, config, files):
    if MARKER not in markdown:
        return markdown
    docs = Path(config["docs_dir"])
    metas = [build_index.read(p)[0] for p in sorted((docs / "reviews").glob("*.md"))]
    return markdown.replace(MARKER, build_index.table([m for m in metas if build_index.is_live(m, today())]))
