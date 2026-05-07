#!/usr/bin/env python3
"""Tests for scripts/embed_placeholder_images.py."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.embed_placeholder_images import (
    transform,
    update_stylesheet,
    PH_CSS_BLOCK,
    CSS_MARKER_BEGIN,
    CSS_MARKER_END,
    EMBED_CLASS,
)


# ---------------------------------------------------------------------------
# transform()
# ---------------------------------------------------------------------------

def test_basic_embed():
    """A bare placeholder gets the link+img appended once."""
    src = "Syriac\n    <placeholder3 />) <ref>Esth 9:5</ref>"
    out, n = transform(src)
    assert n == 1
    assert "<placeholder3 />" in out
    assert f'<a class="{EMBED_CLASS}" href="../Placeholders/3.gif"' in out
    assert '<img class="ph-img" src="../Placeholders/3.gif"' in out


def test_idempotent():
    """Re-running on already-embedded HTML produces the same output."""
    src = "<placeholder7 />"
    once, n1 = transform(src)
    twice, n2 = transform(once)
    assert n1 == 1
    assert n2 == 1  # the regex still matched and rewrote in place
    assert once == twice  # but the result is byte-identical


def test_strip_round_trip():
    """--strip removes the embed and restores the original."""
    src = "before <placeholder42 /> after"
    embedded, _ = transform(src)
    stripped, n = transform(embedded, strip=True)
    assert n == 1
    assert stripped == src


def test_multiple_in_one_string():
    src = "a <placeholder1 /> b <placeholder2 /> c"
    out, n = transform(src)
    assert n == 2
    assert out.count(EMBED_CLASS) == 2
    assert "alt=\"placeholder 1\"" in out
    assert "alt=\"placeholder 2\"" in out


def test_no_placeholder_unchanged():
    src = "<p>nothing to do here</p>"
    out, n = transform(src)
    assert n == 0
    assert out == src


def test_extra_whitespace_in_tag():
    """<placeholder7  /> with internal whitespace still matches."""
    src = "<placeholder7  />"
    out, n = transform(src)
    assert n == 1
    assert "../Placeholders/7.gif" in out


def test_relative_path_works_for_both_dirs():
    """The href '../Placeholders/N.gif' is correct from Entries/ AND
    Entries_fr/ since both directories sit one level under the project
    root next to Placeholders/."""
    out, _ = transform("<placeholder99 />")
    # No leading slash (would break file:// browsing) and exactly one
    # parent-dir step.
    assert 'href="../Placeholders/99.gif"' in out
    assert 'src="../Placeholders/99.gif"' in out


# ---------------------------------------------------------------------------
# update_stylesheet()
# ---------------------------------------------------------------------------

def test_stylesheet_append_and_idempotent(tmp_path):
    css = tmp_path / "style.css"
    css.write_text("body { color: red; }\n")

    # First run: should append
    assert update_stylesheet(str(css)) is True
    after_first = css.read_text()
    assert CSS_MARKER_BEGIN in after_first
    assert CSS_MARKER_END in after_first
    assert ".ph-embed" in after_first

    # Second run: idempotent (no change reported, content unchanged)
    assert update_stylesheet(str(css)) is False
    assert css.read_text() == after_first


def test_stylesheet_strip_round_trip(tmp_path):
    css = tmp_path / "style.css"
    original = "body { color: red; }\n"
    css.write_text(original)
    update_stylesheet(str(css))
    update_stylesheet(str(css), strip=True)
    # Content equivalent up to the trailing newline normalisation
    assert css.read_text().strip() == original.strip()


def test_stylesheet_out_dir(tmp_path):
    src = tmp_path / "src" / "style.css"
    src.parent.mkdir()
    src.write_text("/* original */\n")

    dest = tmp_path / "out" / "style.css"
    assert update_stylesheet(str(src), str(dest)) is True
    # Source is unchanged, destination has the new block
    assert "ph-embed" not in src.read_text()
    assert "ph-embed" in dest.read_text()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
