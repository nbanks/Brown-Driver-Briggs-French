#!/usr/bin/env python3
"""Find Latin (and optionally German) passages left in Entries_txt_fr/.

BDB quotes cognate glosses from Latin-language lexica (Freytag's Arabic
lexicon, Castell's Syriac lexicon, etc.), usually right after a
[placeholderN: ...] image, e.g. "efferbuit et commotus fuit (sanguis)".
These were left untranslated in the English original and were correctly
preserved by the French translation pass, but a modern French reader
cannot be assumed to read Latin.  This script locates them so that a
later LLM pass can replace them with French (see doc/improvements.md).

Two detection modes:

Default (high precision): unambiguous Latin function words plus Latin
verb/noun endings that no French word shares.  Word boundaries are
Unicode-aware, so French accented words (captivité, activité) never
match their accent-stripped stems.  Near-zero false positives, but NOT
exhaustive -- a Latin phrase with no listed marker slips through.

--recall (high recall, for LLM triage): exploits the fact that Latin
survives translation verbatim.  Every lowercase ASCII token that appears
both in Entries_txt/BDBnnn.txt and Entries_txt_fr/BDBnnn.txt, and that
aspell's French dictionary rejects, is flagged (union with the default
detector, which still catches Latin-French homographs like "fuit").
The only Latin that can escape both nets is a Latin word that is ALSO a
valid French word -- i.e. one a French reader can parse anyway.  Expect
false positives (transliterations, odd proper nouns, aspell-fr gaps);
they are cheap for an LLM to dismiss.

Scholarly abbreviations (id., l.c., q.v., sic) are never flagged -- they
are standard in French lexicography.

Usage:
    python3 scripts/find_latin.py              # precise scan
    python3 scripts/find_latin.py --recall     # exhaustive scan (aspell)
    python3 scripts/find_latin.py 3            # entries ending in 3
    python3 scripts/find_latin.py --count      # totals only
    python3 scripts/find_latin.py -n 10        # first 10 files
    python3 scripts/find_latin.py --german     # also flag German words
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(BASE, "Entries_txt_fr")
EN_DIR = os.path.join(BASE, "Entries_txt")

# Words that exist in Latin but not in French (nor as scholar names or
# abbreviation codes used by BDB).  Deliberately conservative.  Kept in
# --recall mode too: it catches Latin-French homographs ("fuit") that a
# French dictionary cannot flag.
LATIN_WORDS = {
    "cujus", "ejus", "hujus", "alicujus", "quod", "quae", "quibus",
    "quem", "atque", "sive", "seu", "aliquid", "vehementer", "valde",
    "fuit", "fuerunt", "erat", "erant", "esse", "sunt", "sicut",
    "propinqua", "rotunda", "depressa", "ineffabile", "offensionis",
}

# Latin morphological endings with (almost) no French homographs.  The
# few French words that do match a suffix (forum, quorum, tribus) are
# excluded explicitly below.
LATIN_SUFFIX_RE = re.compile(
    r"\b[a-z]{2,}(?:avit|evit|ivit|erunt|atur|antur|etur|untur"
    r"|ibus|orum|arum|issimus)\b"
)
FRENCH_EXCEPTIONS = {"forum", "quorum", "tribus"}

# Common German words (for quotes from German scholarship).  Only used
# with --german; titles of German works should stay untranslated, so
# expect false positives -- this list is a review aid, not a verdict.
GERMAN_WORDS = {
    "und", "nicht", "oder", "zwischen", "durch", "gegen", "nach",
    "über", "unter", "wird", "werden", "sein", "eine", "einer",
}

# Word tokenizer that treats accented letters as word characters, so
# "captivité" is one token and never yields the pseudo-Latin "captivit".
# Hyphenated compounds stay whole: "post-biblique" never leaks a bare
# "post" that would collide with English "post" in --recall mode.
TOKEN_RE = re.compile(r"[a-zA-ZÀ-ſ]+(?:-[a-zA-ZÀ-ſ]+)*")

# --recall structural noise: placeholder references, split markers,
# Roman numerals, and fragments of stem names (Po`lel -> "lel").
PLACEHOLDER_RE = re.compile(r"\[placeholder\d+: [^\]]*\]")
SPLIT_MARKER_RE = re.compile(r"^## SPLIT ")
ROMAN_RE = re.compile(r"^[ivxlcdm]+$")
STRUCT_TOKENS = {"lel"}


def shared_tokens(text):
    """Lowercase ASCII tokens (len >= 3) after structural cleanup."""
    text = PLACEHOLDER_RE.sub(" ", text)
    lines = [l for l in text.splitlines() if not SPLIT_MARKER_RE.match(l)]
    return {t for t in TOKEN_RE.findall("\n".join(lines))
            if t.isascii() and t.islower() and len(t) >= 3
            and not ROMAN_RE.match(t) and t not in STRUCT_TOKENS}


def aspell_reject(words, lang):
    """Return the subset of words that aspell's LANG dictionary rejects."""
    proc = subprocess.run(
        ["aspell", "list", "-l", lang, "--encoding=utf-8"],
        input="\n".join(sorted(words)), capture_output=True, text=True)
    return set(proc.stdout.split())


def hunspell_latin_accept(words):
    """Return the subset of words the hunspell Latin dictionary accepts.

    Arch has no aspell Latin dictionary; hunspell-la (AUR) installs
    /usr/share/hunspell/la*.dic.  Returns an empty set if absent.
    """
    import glob
    dics = glob.glob("/usr/share/hunspell/la*.dic")
    if not dics or not shutil.which("hunspell"):
        return set()
    name = os.path.splitext(dics[0])[0]
    proc = subprocess.run(
        ["hunspell", "-d", name, "-l", "-i", "UTF-8"],
        input="\n".join(sorted(words)), capture_output=True, text=True)
    return words - set(proc.stdout.split())


def collect_recall_words(names):
    """Map file name -> shared EN/FR tokens rejected by the French dict.

    One corpus-wide aspell call keeps this fast (~10k files, seconds).
    """
    shared_by_file = {}
    candidates = set()
    for name in names:
        try:
            with open(os.path.join(EN_DIR, name), encoding="utf-8") as fh:
                en = shared_tokens(fh.read())
            with open(os.path.join(SRC_DIR, name), encoding="utf-8") as fh:
                fr = shared_tokens(fh.read())
        except OSError:
            continue
        shared = en & fr
        if shared:
            shared_by_file[name] = shared
            candidates |= shared
    non_french = aspell_reject(candidates, "fr")
    # A Latin dictionary (hunspell-la, AUR) upgrades hints to
    # confirmations: accepted tokens get a trailing "*" in the output.
    latin_ok = hunspell_latin_accept(candidates)
    return ({n: s & non_french for n, s in shared_by_file.items()
             if s & non_french}, latin_ok)


def find_hits(text, german=False, recall_words=(), latin_ok=()):
    """Return a list of (line_number, matched_words, line) tuples."""
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if SPLIT_MARKER_RE.match(line):
            continue
        clean = PLACEHOLDER_RE.sub(" ", line)
        tokens = [t.lower() for t in TOKEN_RE.findall(clean)]
        matched = [t for t in tokens if t in LATIN_WORDS]
        matched += [m.group(0) for m in LATIN_SUFFIX_RE.finditer(clean.lower())
                    if m.group(0) not in FRENCH_EXCEPTIONS
                    and m.group(0) not in matched]
        matched += [t + "*" if t in latin_ok else t
                    for t in tokens if t in recall_words
                    and t not in matched]
        if german:
            matched += [t for t in tokens if t in GERMAN_WORDS]
        if matched:
            hits.append((lineno, sorted(set(matched)), line.strip()))
    return hits


def main():
    parser = argparse.ArgumentParser(
        description="Find Latin passages in Entries_txt_fr/")
    parser.add_argument("digits", nargs="*", type=int, choices=range(10),
                        help="filter by last digit of BDB number")
    parser.add_argument("-n", type=int, default=0, metavar="N",
                        help="stop after N matching files")
    parser.add_argument("--count", action="store_true",
                        help="print totals only")
    parser.add_argument("--recall", action="store_true",
                        help="exhaustive mode: also flag shared EN/FR "
                             "tokens rejected by the French dictionary")
    parser.add_argument("--german", action="store_true",
                        help="also flag common German words")
    args = parser.parse_args()

    if args.recall and not shutil.which("aspell"):
        sys.exit("--recall requires aspell with the fr dictionary "
                 "(pacman: aspell-fr)")

    names = sorted(
        (f for f in os.listdir(SRC_DIR) if f.endswith(".txt")),
        key=lambda f: int(re.sub(r"\D", "", f)))
    if args.digits:
        wanted = set(args.digits)
        names = [f for f in names
                 if int(re.sub(r"\D", "", f)) % 10 in wanted]

    recall_by_file, latin_ok = ({}, set())
    if args.recall:
        recall_by_file, latin_ok = collect_recall_words(names)

    n_files = 0
    n_lines = 0
    for name in names:
        path = os.path.join(SRC_DIR, name)
        with open(path, encoding="utf-8") as fh:
            hits = find_hits(fh.read(), german=args.german,
                             recall_words=recall_by_file.get(name, ()),
                             latin_ok=latin_ok)
        if not hits:
            continue
        n_files += 1
        n_lines += len(hits)
        if not args.count:
            for lineno, words, line in hits:
                excerpt = line if len(line) <= 100 else line[:97] + "..."
                print("%s:%d  [%s]  %s"
                      % (name, lineno, ", ".join(words), excerpt))
        if args.n and n_files >= args.n:
            break

    print("\n%d suspect lines in %d files" % (n_lines, n_files),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
