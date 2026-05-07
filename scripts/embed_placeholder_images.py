#!/usr/bin/env python3
"""Embed placeholder images inline in BDB HTML entries.

The original BDB HTML uses self-closing custom tags such as ``<placeholder3 />``
to mark the position of small GIF images of cognate scripts (Arabic, Syriac,
Ethiopic, etc.). Browsers don't know that tag, so by default nothing is
rendered. This script walks both ``Entries/`` and ``Entries_fr/`` and inserts,
right after every ``<placeholderN />`` tag, an ``<a>`` link wrapping an
``<img>`` so the cognate image becomes visible inline (and clickable to view
full size). The original ``<placeholderN />`` tag is preserved unchanged so
that ``extract_txt.py`` and ``validate_html.py`` continue to work.

The script is idempotent: if a ``<placeholderN />`` tag is already followed by
the embedding markup it gets rewritten in place, so re-running the script (or
running it after the placeholder number changes) never duplicates anchors.

The image lives at ``Placeholders/N.gif`` at the project root, so from any
file under ``Entries/`` or ``Entries_fr/`` the relative path is the same:
``../Placeholders/N.gif``.

Usage:
    python3 scripts/embed_placeholder_images.py             # both dirs
    python3 scripts/embed_placeholder_images.py BDB10       # one entry
    python3 scripts/embed_placeholder_images.py --dry-run   # show counts only
    python3 scripts/embed_placeholder_images.py --strip     # remove embeds
    python3 scripts/embed_placeholder_images.py --out-dir staging  # write the
        # modified files into staging/Entries/ and staging/Entries_fr/ instead
        # of overwriting the originals (useful when the originals aren't
        # writable; afterwards: cp -r staging/Entries/. Entries/ etc.)

Pipeline integration:
    Re-run this script after any invocation of llm_html_assemble.py — the
    LLM-driven HTML reassembly only preserves the original
    <placeholderN /> markers, so any newly assembled French entry will be
    missing the inline images until this script runs over it. The script
    is idempotent so re-running it on already-embedded files is safe.
"""

import argparse
import os
import re
import sys


BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_DIRS = [
    os.path.join(BASE, "Entries"),
    os.path.join(BASE, "Entries_fr"),
]
PLACEHOLDERS_DIR = os.path.join(BASE, "Placeholders")

# CSS appended to each directory's style.css to style the inline placeholder
# images. Wrapped in a marker comment so the append is idempotent — re-running
# the script (or running --strip) replaces the same block instead of stacking
# duplicates.
CSS_MARKER_BEGIN = "/* === ph-embed-css begin === */"
CSS_MARKER_END = "/* === ph-embed-css end === */"
PH_CSS_BLOCK = """
/* Inline placeholder cognate-script images, embedded by
   scripts/embed_placeholder_images.py. The original <placeholderN /> tag
   is left in place for tooling, and the image is rendered immediately
   after it via an <a class="ph-embed"><img class="ph-img"></a> wrapper. */
.ph-embed { display: inline-block; line-height: 0; margin: 0 2px;
            vertical-align: middle; text-decoration: none; }
.ph-embed:hover { outline: 1px solid #888; }
.ph-img { display: inline-block; vertical-align: middle;
          max-height: 1.6em; width: auto;
          background: #fff; border: 1px solid #ddd; padding: 1px; }
"""

# Matches a placeholder tag, optionally followed by an existing embed block
# (so re-running the script replaces the embed instead of stacking duplicates).
# The optional embed group uses a non-greedy match bounded by the closing
# </a> we emit ourselves.
EMBED_CLASS = "ph-embed"
PLACEHOLDER_PATTERN = re.compile(
    r'<placeholder(\d+)\s*/>'
    r'(?:\s*<a class="' + EMBED_CLASS + r'"[^>]*>.*?</a>)?',
    re.DOTALL,
)

# Pattern used by --strip to remove the embeds without touching the tag.
STRIP_PATTERN = re.compile(
    r'(<placeholder\d+\s*/>)\s*<a class="' + EMBED_CLASS + r'"[^>]*>.*?</a>',
    re.DOTALL,
)


def build_embed(num: str) -> str:
    """Return the markup that should follow ``<placeholderN />``.

    The relative path ``../Placeholders/N.gif`` is correct for both
    ``Entries/`` and ``Entries_fr/`` (both directories sit one level deep
    inside the project root, alongside ``Placeholders/``).
    """
    href = f"../Placeholders/{num}.gif"
    return (
        f'<placeholder{num} />'
        f'<a class="{EMBED_CLASS}" href="{href}" target="_blank" '
        f'rel="noopener" title="placeholder {num}">'
        f'<img class="ph-img" src="{href}" alt="placeholder {num}">'
        f'</a>'
    )


def transform(text: str, strip: bool = False):
    """Apply the embed (or strip) to a string.

    Returns ``(new_text, embeds_added_or_stripped)``.
    """
    if strip:
        new_text, count = STRIP_PATTERN.subn(r'\1', text)
        return new_text, count

    count = 0

    def repl(m):
        nonlocal count
        count += 1
        return build_embed(m.group(1))

    new_text = PLACEHOLDER_PATTERN.sub(repl, text)
    return new_text, count


def process_file(path: str, strip: bool = False, dry_run: bool = False,
                 out_path: str = None):
    """Rewrite one HTML file in place (or to ``out_path``).

    Returns the embed/strip count. When ``out_path`` is supplied the
    rewritten file is written there instead of overwriting ``path``;
    parent directories are created as needed. Files that don't change
    are skipped (no copy is made).
    """
    with open(path, "r", encoding="utf-8") as f:
        original = f.read()
    new_text, count = transform(original, strip=strip)
    if not count or new_text == original:
        return 0
    if dry_run:
        return count
    target = out_path or path
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(new_text)
    return count


def update_stylesheet(src_path: str, dest_path: str = None,
                      strip: bool = False, dry_run: bool = False) -> bool:
    """Append our CSS block to ``src_path``'s style.css (idempotently).

    If ``dest_path`` is given the result is written there instead of
    overwriting ``src_path``. Returns True iff the file actually changed.
    """
    if not os.path.isfile(src_path):
        return False
    with open(src_path, "r", encoding="utf-8") as f:
        css = f.read()

    # Strip any previous block first
    block_re = re.compile(
        r'\n*' + re.escape(CSS_MARKER_BEGIN) + r'.*?'
        + re.escape(CSS_MARKER_END) + r'\n*',
        re.DOTALL,
    )
    stripped = block_re.sub('\n', css)

    if strip:
        new_css = stripped
    else:
        block = (CSS_MARKER_BEGIN + PH_CSS_BLOCK
                 + CSS_MARKER_END + '\n')
        new_css = stripped.rstrip() + '\n\n' + block

    if new_css == css:
        return False
    if dry_run:
        return True
    target = dest_path or src_path
    if dest_path:
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        f.write(new_css)
    return True


def iter_targets(directory: str, only_stems):
    if not os.path.isdir(directory):
        return
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".html"):
            continue
        if name == "style.css":  # belt and braces
            continue
        if only_stems is not None:
            stem = name[: -len(".html")]
            if stem not in only_stems:
                continue
        yield os.path.join(directory, name)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stems", nargs="*",
                   help="Optional list of BDB stems (e.g. BDB10) to limit "
                        "the rewrite. By default every file is processed.")
    p.add_argument("--dry-run", action="store_true",
                   help="Report how many tags would change but write nothing.")
    p.add_argument("--strip", action="store_true",
                   help="Remove embedded markup, leaving only the original "
                        "<placeholderN /> tag. Useful for cleanup.")
    p.add_argument("--out-dir",
                   help="Write rewritten files into DIR/Entries/ and "
                        "DIR/Entries_fr/ instead of overwriting the "
                        "originals. The script still reads from the real "
                        "Entries directories.")
    args = p.parse_args()

    only_stems = set(args.stems) if args.stems else None

    if not os.path.isdir(PLACEHOLDERS_DIR):
        print(f"warning: {PLACEHOLDERS_DIR} not found — embeds will 404",
              file=sys.stderr)

    grand_total_files = 0
    grand_total_embeds = 0
    for d in TARGET_DIRS:
        if not os.path.isdir(d):
            print(f"skip: {d} (not found)")
            continue
        dir_files = 0
        dir_embeds = 0
        for path in iter_targets(d, only_stems):
            out_path = None
            if args.out_dir:
                rel = os.path.relpath(path, BASE)  # e.g. Entries/BDB10.html
                out_path = os.path.join(args.out_dir, rel)
            n = process_file(path, strip=args.strip, dry_run=args.dry_run,
                             out_path=out_path)
            if n:
                dir_files += 1
                dir_embeds += n
        # When processing the whole directory (no per-stem filter), also
        # update style.css so the embedded images get our styling. With a
        # per-stem filter the user is rewriting a single entry, so leave
        # the existing stylesheet alone.
        if only_stems is None:
            css_src = os.path.join(d, "style.css")
            css_dest = None
            if args.out_dir:
                css_dest = os.path.join(args.out_dir,
                                        os.path.relpath(css_src, BASE))
            if update_stylesheet(css_src, css_dest, strip=args.strip,
                                 dry_run=args.dry_run):
                print(f"  updated {os.path.relpath(css_src, BASE)} "
                      f"({'stripped' if args.strip else 'added'} ph-embed CSS)")
        verb = "would update" if args.dry_run else (
            "stripped from" if args.strip else "updated")
        action = "embeds" if not args.strip else "strips"
        print(f"{os.path.relpath(d, BASE)}: {verb} {dir_files} files "
              f"({dir_embeds} {action})")
        grand_total_files += dir_files
        grand_total_embeds += dir_embeds

    if grand_total_files == 0:
        print("Nothing to do.")
    else:
        print(f"Total: {grand_total_files} files, "
              f"{grand_total_embeds} placeholder embeds.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
