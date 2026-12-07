#!/usr/bin/env python3
"""Build the Hebrew Bible data used by the verse pane in the entry pages.

The pane (bible/bible.js) shows the Hebrew text of a verse when a reader clicks a
Bible reference in an entry. Its text comes from the Open Scriptures Hebrew Bible
(OSHB, https://github.com/openscriptures/morphhb), which is the Westminster
Leningrad Codex with morphology. This script turns the OSHB XML files into one small
JavaScript file per book in bible/.

Usage:
    python3 scripts/build_bible_data.py PATH/TO/morphhb/wlc          # writes bible/*.js
    python3 scripts/build_bible_data.py PATH/TO/morphhb/wlc --out DIR

PATH is the folder holding Gen.xml, Exod.xml ... (the "wlc" folder of the morphhb
repository). The data in this repository was built from morphhb commit
db6c5c9b46b8f39346f10915ddb1a70dcd429901.

What is kept and what is not:
- Vowel points, dagesh, shin and sin dots are kept. Cantillation accents, meteg,
  rafe and paseq are removed. Holam haser and qamats qatan are written as the
  ordinary holam and qamats.
- Words joined by maqaf are written with the maqaf. A verse ends with sof pasuq.
- The written form (ketiv) is followed by the read form (qere) in square brackets.
- Verse numbers are those of the Hebrew Bible, as in OSHB. BDB cites the Hebrew
  numbering (checked: references to Psalms, Joel, Malachi and others find their
  cited words in the verse the lexicon names, as often as other books do).

The output files have the form
    BDBBible.add("Gen", {"1": ["verse 1", "verse 2", ...], "2": [...]});
so that they load with a plain <script> tag, which also works from a local folder.
"""
import argparse
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "{http://www.bibletechnologies.net/2003/OSIS/namespace}"
BOOKS = ["Gen", "Exod", "Lev", "Num", "Deut", "Josh", "Judg", "Ruth", "1Sam", "2Sam",
         "1Kgs", "2Kgs", "1Chr", "2Chr", "Ezra", "Neh", "Esth", "Job", "Ps", "Prov",
         "Eccl", "Song", "Isa", "Jer", "Lam", "Ezek", "Dan", "Hos", "Joel", "Amos",
         "Obad", "Jonah", "Mic", "Nah", "Hab", "Zeph", "Hag", "Zech", "Mal"]

MAQAF = "־"
SOF_PASUQ = "׃"

# Accents (U+0591-U+05AF), meteg, rafe, paseq, the two upper/lower dots, the combining
# grapheme joiner, joiners, and the morpheme separator "/".
_DROP = dict.fromkeys(list(range(0x0591, 0x05B0)) +
                      [0x05BD, 0x05BF, 0x05C0, 0x05C4, 0x05C5, 0x034F, 0x200C, 0x200D, ord("/")])
_SAME = {0x05BA: 0x05B9, 0x05C7: 0x05B8}


def clean(word):
    """A pointed word without cantillation, in canonical mark order."""
    w = unicodedata.normalize("NFD", word or "").translate(_DROP).translate(_SAME)
    return unicodedata.normalize("NFC", w)


def verse_text(verse):
    """The text of one <verse> element as a single string."""
    out = []
    after_maqaf = True        # no space before the first word, nor after a maqaf

    def word(text):
        nonlocal after_maqaf
        text = clean(text)
        if not text:
            return
        if not after_maqaf:
            out.append(" ")
        out.append(text)
        after_maqaf = False

    for el in verse:
        tag = el.tag.replace(NS, "")
        if tag == "w":
            word("".join(el.itertext()))
        elif tag == "seg":
            kind = el.get("type")
            if kind == "x-maqqef":
                out.append(MAQAF)
                after_maqaf = True
            elif kind == "x-sof-pasuq":
                out.append(SOF_PASUQ)
        elif tag == "note" and el.get("type") == "variant":
            for rdg in el.iter(NS + "rdg"):
                if rdg.get("type") == "x-qere":
                    q = " ".join(clean("".join(w.itertext())) for w in rdg.iter(NS + "w"))
                    q = q.strip()
                    if q:
                        out.append(" [" + q + "]")
                        after_maqaf = False
    return "".join(out).replace(" " + SOF_PASUQ, SOF_PASUQ)


def book_verses(xml_path):
    """{chapter: [verse strings]} for one OSHB file. Fails if numbering has gaps."""
    root = ET.parse(xml_path).getroot()
    chapters = {}
    for v in root.iter(NS + "verse"):
        osis = v.get("osisID")
        if not osis:
            continue
        _, c, n = osis.split(".")
        chapters.setdefault(int(c), {})[int(n)] = verse_text(v)
    out = {}
    for c in sorted(chapters):
        verses = chapters[c]
        if sorted(verses) != list(range(1, len(verses) + 1)):
            raise ValueError(f"{xml_path.name}: chapter {c} has gaps in its verse numbers")
        out[c] = [verses[i] for i in range(1, len(verses) + 1)]
    return out


def js_file(book, chapters):
    body = json.dumps({str(c): vs for c, vs in chapters.items()}, ensure_ascii=False,
                      separators=(",", ":"))
    return f'BDBBible.add("{book}",{body});\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src", type=Path, help="folder holding Gen.xml, Exod.xml ... (morphhb/wlc)")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "bible",
                    help="output folder (default: bible/ in the repository)")
    args = ap.parse_args(argv)
    missing = [b for b in BOOKS if not (args.src / f"{b}.xml").is_file()]
    if missing:
        sys.exit(f"Missing OSHB files in {args.src}: {', '.join(m + '.xml' for m in missing)}")
    args.out.mkdir(parents=True, exist_ok=True)
    total = 0
    for b in BOOKS:
        chapters = book_verses(args.src / f"{b}.xml")
        (args.out / f"{b}.js").write_text(js_file(b, chapters), encoding="utf-8")
        total += sum(len(v) for v in chapters.values())
    print(f"Wrote {len(BOOKS)} files, {total} verses, to {args.out}")


if __name__ == "__main__":
    main()
