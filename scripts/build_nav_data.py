#!/usr/bin/env python3
"""Write site/nav-data.js: the list of entries that the entry pages use for navigation.

Each entry page loads site/entry-nav.js, which shows a bar with the previous and next
entry (by Hebrew headword), a link to the home page, to the list of the entry's Hebrew
letter, to the search page, and to the same entry in the other language. The bar is
built in the browser from the list written here, so the entry files themselves stay
untouched (the validation scripts compare them with the originals).

Run it from the root of the repository whenever entries are added or removed, or the
headwords or letters change (generate_index.py does not need to be run for this):

    python3 scripts/build_nav_data.py
"""
import glob
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_index as gi  # noqa: E402

OUT = 'site/nav-data.js'


def main():
    entries = {e['id']: e for e in gi.load_entries()}
    letters = [[l, n, s] for l, n, s in gi.HEBREW_ALPHABET] + [['', 'Other', 'misc']]
    index = {l[0]: i for i, l in enumerate(letters)}
    data = {'letters': letters}
    for lang, folder in (('fr', 'Entries_fr'), ('en', 'Entries')):
        have = [Path(p).stem for p in glob.glob(f'{folder}/BDB*.html')]
        rows = []
        for i in have:
            e = entries.get(i)
            if e is None:
                continue
            rows.append((e['num'], (e['head_word'] or '').strip(), index.get(e['first_letter'], len(letters) - 1)))
        rows.sort()
        # [number, headword, letter]; an entry without a headword has "" (the pages show its BDB number)
        data[lang] = [list(r) for r in rows]
    body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(f'BDBNav.set({body});\n')
    print(f'Wrote {OUT}: {len(data["fr"])} French and {len(data["en"])} English entries, '
          f'{os.path.getsize(OUT) // 1024} KB')


if __name__ == '__main__':
    main()
