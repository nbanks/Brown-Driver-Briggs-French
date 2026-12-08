#!/usr/bin/env python3
"""Group the entries into root families, for the "Same root" strip on each entry page.

BDB is arranged by root: a verb (or a bare root heading) is followed by the nouns and
adjectives derived from it, up to the next verb or bare root. That print order is the
starting point: each entry belongs to the family of the last verb or root heading before
it. It is wrong when BDB prints a noun before its verb (BDB68 אָבָק comes before BDB70
אָבַק).

Strong's Hebrew Dictionary says what each word is "from", and that is used to check
and correct the print order. For an entry whose Strong's source names exactly one other
word ("from 3365"), and that is not itself a verb or root heading, the entry joins the
family of that word, but only when that family is close in the print (within NEAR
entries): that is a noun printed just before its verb. Strong's also derives words
from far-away words in other parts of the alphabet (אֶבֶן from בנה); those are Strong's
etymologies, not BDB's roots, and are not applied. (Sources naming two words, "from 336
and 5828", are compounds, mostly names, and are left where the print puts them.) Every
entry Strong's would move is written to doc/root-families-moves.csv with its wording and
whether it was applied, so the choices can be checked. Corrections made by hand go in doc/root-families-overrides.csv and win over
everything.

No families are published for the Aramaic part (BDB9264 on): many of its words have no
root heading of their own, so print order groups unrelated words (BDB9266 אבה would
take in "stone" and "threshing floor"). It stays off until the groups are checked.

Within a family the root comes first and the other entries follow in alphabetical order
(by consonants, sin before shin), as in the strip on the entry pages.

Writes site/roots-fr.js and site/roots-en.js (read by site/entry-nav.js). Run from the
root of the repository:

    python3 scripts/build_root_families.py PATH/TO/HebrewLexicon

PATH is a clone of https://github.com/openscriptures/HebrewLexicon (this repository's
data was built from commit 21c9add13bc727d3a951361778e97e3ff7afd1ce). Strong's text is
public domain; the OSHB edition is CC BY 4.0.
"""
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_index as gi  # noqa: E402

MOVES = 'doc/root-families-moves.csv'
OVERRIDES = 'doc/root-families-overrides.csv'
NEAR = 8
BARE = re.compile(r'[א-ת]+')


def is_name(pos):
    return 'proper name' in pos or 'of a people' in pos


def is_head(headword, pos):
    """A verb, or a bare-consonant root heading (no part of speech, no vowels)."""
    if pos.startswith('verb') and 'adjective' not in pos:
        return True
    plain = headword.strip().replace('ׁ', '').replace('ׂ', '')
    return pos == '' and BARE.fullmatch(plain) is not None


def strongs_sources(lexicon_dir):
    """{'H3366': (['H3365'], 'from 3365;')} from HebrewStrong.xml."""
    root = ET.parse(Path(lexicon_dir) / 'HebrewStrong.xml').getroot()
    out = {}
    for e in root.findall('.//{*}entry'):
        s = e.find('{*}source')
        if s is None:
            continue
        refs = [w.get('src') for w in s.findall('.//{*}w') if w.get('src')]
        out[e.get('id')] = (refs, ''.join(s.itertext()).strip())
    return out


def strongs_of_entries(entries):
    """{bdb number: ['H3365', ...]} from the Strong's links in each entry's title line."""
    out = {}
    for e in entries:
        path = f'Entries/{e["id"]}.html'
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as f:
            head = f.read(4000)
        head = head[:head.find('</h1>')]
        out[e['num']] = ['H' + x.lstrip('0') for x in re.findall(r"sn\('H(\d+)", head)]
    return out


LETTER_HEADING = re.compile('<big>\\s*[\u05d0-\u05ea][\u05c1\u05c2]?\\s*</big>|<big>\u05ea,\u05ea\u05bc</big>')


def letter_openings(entries, folder='Entries'):
    """The numbers of the entries whose file opens a letter of the alphabet."""
    found = set()
    for e in entries:
        path = f'{folder}/BDB{e["num"]}.html'
        if os.path.exists(path):
            with open(path, encoding='utf-8') as f:
                if LETTER_HEADING.search(f.read()):
                    found.add(e['num'])
    return found


def families(entries, sources, strongs, overrides, openings=()):
    """Returns ({number: root head number}, [moves]).

    A family never runs past the start of a letter (so never from the Hebrew part
    into the Aramaic), and an article about a letter itself stands alone."""
    entries = sorted(entries, key=lambda e: e['num'])
    info = {e['num']: e for e in entries}
    head_of, cur = {}, None
    section = {}
    start = 0
    for e in entries:
        opening = e['num'] in openings
        if opening:
            start = e['num']
        section[e['num']] = start
        if opening or is_head(e['head_word'], e['en_pos']) or cur is None:
            cur = e['num']
        head_of[e['num']] = cur
        if opening and not e['en_pos'] and len(gi.alphabetic_key(e['head_word'])) == 1:
            cur = None
    by_strong = defaultdict(list)
    for n, ss in strongs.items():
        for s in ss:
            by_strong[s].append(n)

    base = dict(head_of)
    moves = []
    for e in entries:
        n = e['num']
        if is_head(e['head_word'], e['en_pos']):
            continue
        for s in strongs.get(n, []):
            refs, text = sources.get(s, ([], ''))
            if len(set(refs)) != 1:
                continue
            targets = [m for m in by_strong.get(refs[0], []) if m != n]
            if not targets:
                continue
            # the candidate nearest in the print
            m = min(targets, key=lambda t: abs(t - n))
            if base[m] != base[n]:
                near = abs(base[m] - base[n]) <= NEAR and section[m] == section[n]
                if near:
                    head_of[n] = base[m]
                moves.append((n, info[n]['head_word'], base[n], base[m], s, text, 'yes' if near else 'no'))
            break
    for n, h in overrides.items():
        if n in head_of and h in info:
            head_of[n] = h
    return head_of, moves


def read_overrides():
    if not os.path.exists(OVERRIDES):
        return {}
    with open(OVERRIDES, encoding='utf-8', newline='') as f:
        return {int(r['bdb'].removeprefix('BDB')): int(r['head'].removeprefix('BDB'))
                for r in csv.DictReader(l for l in f if not l.startswith('#'))}


def short(text, n=34):
    text = (text or '').strip()
    return text if len(text) <= n else text[:n - 1].rstrip() + '…'


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    entries = gi.load_entries()
    sources = strongs_sources(sys.argv[1])
    strongs = strongs_of_entries(entries)
    head_of, moves = families(entries, sources, strongs, read_overrides(), letter_openings(entries))
    info = {e['num']: e for e in entries}

    groups = defaultdict(list)
    for n in sorted(head_of):
        groups[head_of[n]].append(n)
    groups = {h: ms for h, ms in groups.items() if len(ms) > 1 and h < gi.ARAMAIC_START}

    with open(MOVES, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['bdb', 'headword', 'print_order_family', 'strongs_family', 'strongs', 'strongs_source', 'applied'])
        for n, hw, old, new, s, text, applied in moves:
            w.writerow([f'BDB{n}', hw, f'BDB{old}', f'BDB{new}', s, text, applied])

    for lang, folder in (('fr', 'Entries_fr'), ('en', 'Entries')):
        have = {Path(p).stem for p in Path(folder).glob('BDB*.html')}
        out = []
        for h in sorted(groups):
            members = []
            # the root (family head) first, then the others alphabetically by consonants
            order = [h] + sorted((n for n in groups[h] if n != h),
                                 key=lambda n: (gi.alphabetic_key(info[n]['head_word']), n))
            for n in order:
                e = info[n]
                if e['id'] not in have:
                    continue
                gloss = short(gi.entry_gloss(e, lang) or gi.entry_gloss(e, 'en'))
                members.append([n, e['head_word'].strip(), gloss, 1 if is_name(e['en_pos']) else 0])
            if len(members) > 1:
                out.append(members)
        path = f'site/roots-{lang}.js'
        with open(path, 'w', encoding='utf-8') as f:
            f.write('BDBRoots.set(' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ');\n')
        print(f'Wrote {path}: {len(out)} families, {os.path.getsize(path) // 1024} KB')
    applied = sum(1 for m in moves if m[-1] == 'yes')
    print(f"Strong's would move {len(moves)} entries; {applied} applied (near in the print), see {MOVES}")


if __name__ == '__main__':
    main()
