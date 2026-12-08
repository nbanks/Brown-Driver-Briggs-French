#!/usr/bin/env python3
"""Generate static HTML index pages for the BDB lexicon.

Outputs:
    index.html               – Copy of site/index_fr.html (root landing page)
    site/index_fr.html       – French index with alphabet grid
    site/index_en.html       – English index with alphabet grid
    site/index_fr_all.html   – All entries, French
    site/index_en_all.html   – All entries, English
    site/index_fr_aleph.html – French entries for Aleph
    site/index_en_aleph.html – English entries for Aleph
    ...etc for each Hebrew letter

Usage:
    python3 scripts/generate_index.py
"""

import json
import re
import glob
import os
import sys
import html
import unicodedata
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cross_references  # noqa: E402

SITE_DIR = 'site'

# Hebrew alphabet: (letter, conventional name, latin slug for filenames)
HEBREW_ALPHABET = [
    ('א', 'Aleph',   'aleph'),
    ('ב', 'Bet',     'bet'),
    ('ג', 'Gimel',   'gimel'),
    ('ד', 'Dalet',   'dalet'),
    ('ה', 'He',      'he'),
    ('ו', 'Vav',     'vav'),
    ('ז', 'Zayin',   'zayin'),
    ('ח', 'Chet',    'chet'),
    ('ט', 'Tet',     'tet'),
    ('י', 'Yod',     'yod'),
    ('כ', 'Kaf',     'kaf'),
    ('ל', 'Lamed',   'lamed'),
    ('מ', 'Mem',     'mem'),
    ('נ', 'Nun',     'nun'),
    ('ס', 'Samekh',  'samekh'),
    ('ע', 'Ayin',    'ayin'),
    ('פ', 'Pe',      'pe'),
    ('צ', 'Tsade',   'tsade'),
    ('ק', 'Qof',     'qof'),
    ('ר', 'Resh',    'resh'),
    ('שׂ', 'Sin',     'sin'),
    ('שׁ', 'Shin',    'shin'),
    ('ת', 'Tav',     'tav'),
]

# Base Hebrew letters (single codepoints) used for character scanning
HEBREW_LETTER_SET = set()
for _ch, _, _ in HEBREW_ALPHABET:
    HEBREW_LETTER_SET.add(_ch[0])  # base letter (handles שׁ/שׂ -> ש)

# Final-form to normal-form mapping for letters that appear as finals
# at the start of some head_words (e.g. ךְַרְבּוֺנָה starts with final kaf)
FINAL_TO_NORMAL = {
    '\u05DA': 'כ',  # final kaf -> kaf
    '\u05DD': 'מ',  # final mem -> mem
    '\u05DF': 'נ',  # final nun -> nun
    '\u05E3': 'פ',  # final pe -> pe
    '\u05E5': 'צ',  # final tsade -> tsade
}

# BDB number range that marks the boundary between Biblical Hebrew and
# Biblical Aramaic. Entries with num < ARAMAIC_START are Hebrew; entries
# from ARAMAIC_START onward are Aramaic. Verified by scanning the
# <language>...</language> tag of every Entries/*.html file.
ARAMAIC_START = 9264

LANG_HEBREW = 0
LANG_ARAMAIC = 1

LANG_LABELS = {
    LANG_HEBREW: {'fr': 'Hébreu biblique', 'en': 'Biblical Hebrew'},
    LANG_ARAMAIC: {'fr': 'Araméen biblique', 'en': 'Biblical Aramaic'},
}


def language_of(bdb_num):
    """Hebrew (LANG_HEBREW) for BDB1..9263, Aramaic (LANG_ARAMAIC) after."""
    return LANG_HEBREW if bdb_num < ARAMAIC_START else LANG_ARAMAIC


def alphabetic_key(head_word):
    """Build a sortable key from a Hebrew/Aramaic head_word.

    Only the Hebrew letters are kept (vowel points, cantillation, geresh, maqaf and
    ASCII are dropped) and final forms become the ordinary letter. Letter code
    points already sort in alphabetical order, so a plain string comparison gives the
    alphabetical sort. Sin (ש with the left dot) sorts after resh and before shin;
    ש without a dot counts as shin.
    """
    out = []
    marks = [unicodedata.category(c) in ('Mn', 'Cf') for c in head_word]
    for i, ch in enumerate(head_word):
        if ch in FINAL_TO_NORMAL:
            ch = FINAL_TO_NORMAL[ch]
        if ch not in HEBREW_LETTER_SET:
            continue
        if ch == 'ש':
            j, sin = i + 1, False
            while j < len(head_word) and marks[j]:
                if head_word[j] == '\u05C2':
                    sin = True
                j += 1
            if sin:
                out.append('ר\uffff')      # after every word of resh, before shin
                continue
        out.append(ch)
    return ''.join(out)


def extract_first_letter(head_word):
    """Extract the first base Hebrew letter from a head_word.

    Skips parentheses, vowel points/cantillation marks, and maps
    final letter forms to their normal equivalents.
    Returns the letter, or '' if none found.
    """
    for ch in head_word:
        # Skip ASCII punctuation (parentheses, spaces)
        if ch.isascii():
            continue
        # Skip Hebrew vowel points (U+0591-U+05BD), maqaf (U+05BE),
        # rafe (U+05BF), paseq/dagesh/shin-dot (U+05C0-U+05C7)
        cat = unicodedata.category(ch)
        if cat == 'Mn' or cat == 'Cf':  # combining marks, format chars
            continue
        if '\u0591' <= ch <= '\u05C7' and ch not in HEBREW_LETTER_SET:
            continue
        # Map final forms to normal
        if ch in FINAL_TO_NORMAL:
            return FINAL_TO_NORMAL[ch]
        # Accept base Hebrew letters and punctuation like geresh
        if ch in HEBREW_LETTER_SET:
            # For shin (ש), check if a shin-dot or sin-dot follows
            if ch == 'ש':
                # Scan ahead for shin-dot (U+05C1) or sin-dot (U+05C2)
                idx = head_word.index(ch)
                for k in range(idx + 1, len(head_word)):
                    nxt = head_word[k]
                    if nxt == '\u05C1':  # shin dot
                        return 'שׁ'
                    elif nxt == '\u05C2':  # sin dot
                        return 'שׂ'
                    # Skip other combining marks (vowels etc.)
                    elif unicodedata.category(nxt) in ('Mn', 'Cf'):
                        continue
                    else:
                        break
                # No dot found — default to shin
                return 'שׁ'
            return ch
        # Hebrew punctuation (geresh U+05F3, gershayim U+05F4) — not a letter
        # Fall through and keep scanning
    return ''

# Localised UI strings
L10N = {
    'fr': {
        'title': 'Lexique hébreu Brown-Driver-Briggs (français)',
        'home': 'Accueil',
        'col_lang': 'Langue',
        'note': 'Note',
        'lang_short': {0: 'Hébreu', 1: 'Araméen'},
        'xref': 'renvoi',
        'see': 'voir',
        'xref_count': 'renvois',
        'subtitle_prefix': '',
        'subtitle_entries': 'entrées',
        'all_link': 'Toutes les entrées',
        'by_letter': 'Par lettre hébraïque',
        'aramaic_intro': 'Introduction à l’araméen biblique',
        'other_lang': 'English',
        'search_all': 'Rechercher mot, glose ou numéro BDB...',
        'search_short': 'Rechercher...',
        'search_hint': 'La recherche ignore les voyelles hébraïques, les accents et la casse.',
        'label': 'Français',
        'col_word': 'Mot',
        'col_pos': 'Catégorie',
        'col_gloss': 'Glose',
        'all_title': 'BDB Lexique — Français',
    },
    'en': {
        'title': 'Brown-Driver-Briggs Hebrew Lexicon (English)',
        'home': 'Home',
        'col_lang': 'Language',
        'note': 'Note',
        'lang_short': {0: 'Hebrew', 1: 'Aramaic'},
        'xref': 'cross-reference',
        'see': 'see',
        'xref_count': 'cross-references',
        'subtitle_prefix': '',
        'subtitle_entries': 'entries',
        'all_link': 'All entries',
        'by_letter': 'By Hebrew Letter',
        'aramaic_intro': 'Introduction to Biblical Aramaic',
        'other_lang': 'Français',
        'search_all': 'Search headword, gloss, or BDB number...',
        'search_short': 'Search...',
        'search_hint': 'Search ignores Hebrew vowel points, accents and case.',
        'label': 'English',
        'col_word': 'Word',
        'col_pos': 'Category',
        'col_gloss': 'Gloss',
        'all_title': 'BDB Lexicon — English',
    },
}

CSS = """\
/* Colours come from theme.css, shared with the entry pages. */
* { box-sizing: border-box; margin: 0; padding: 0; }
html { background: var(--paper); }
body { font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
       background: var(--paper); color: var(--ink); line-height: 1.55; }
.container { max-width: 62rem; margin: 0 auto; padding: 1.5rem 1.25rem 4rem; }
h1 { font-family: "Charter", "Iowan Old Style", Georgia, serif; font-size: 1.9rem;
     font-weight: 600; margin-bottom: 0.3rem; color: var(--ink); }
h2 { font-size: 0.8rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.08em;
     margin: 1.6rem 0 0.6rem; color: var(--muted); }
.subtitle { color: var(--muted); font-size: 0.95rem; margin-bottom: 1.2rem; }
a { color: var(--link); text-decoration: none; }
a:hover { text-decoration: underline; }
.nav { margin-bottom: 1.4rem; padding-bottom: 0.7rem; border-bottom: 1px solid var(--rule);
       font-size: 0.9rem; color: var(--faint); }
.nav a { margin-right: 0.5rem; }

/* Alphabet grid */
.alpha-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(5.2rem, 1fr));
              gap: 0.6rem; margin: 1rem 0; }
.alpha-card { display: flex; flex-direction: column; align-items: center;
              padding: 0.7rem 0.4rem; border: 1px solid var(--rule); border-radius: 0.6rem;
              background: var(--card); text-decoration: none !important; color: var(--ink);
              transition: border-color 0.15s, transform 0.15s; }
.alpha-card:hover { border-color: var(--accent); transform: translateY(-1px); }
.alpha-letter { font-family: "SBL Hebrew", "Ezra SIL", "Cardo", "Arial Hebrew Scholar",
                "Times New Roman", serif; font-size: 2rem; line-height: 1.3; color: var(--accent);
                direction: rtl; unicode-bidi: isolate; }
.alpha-name { font-size: 0.78rem; color: var(--ink); }
.alpha-count { font-size: 0.7rem; color: var(--faint); font-variant-numeric: tabular-nums; }

/* Search */
.search-box { width: 100%; padding: 0.6rem 0.9rem; font-size: 1rem; color: var(--ink);
              background: var(--card); border: 1px solid var(--rule); border-radius: 0.5rem;
              margin-bottom: 0.4rem; }
.search-box:focus { outline: none; border-color: var(--accent);
                    box-shadow: 0 0 0 3px var(--mark); }
.search-hint { color: var(--faint); font-size: 0.8rem; }
.toolbar { position: sticky; top: 0; z-index: 2; background: var(--paper);
           padding: 0.6rem 0 0.5rem; }

/* Entry table */
table { width: 100%; border-collapse: collapse; }
th { text-align: left; padding: 0.5rem 0.6rem; border-bottom: 2px solid var(--rule);
     font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em;
     position: sticky; top: calc(var(--toolbar-h, 2px) - 2px); background: var(--paper); z-index: 1; }
td { padding: 0.35rem 0.6rem; border-bottom: 1px solid var(--rule); vertical-align: baseline; }
tr:hover td { background: var(--tint); }
.hw { font-family: "SBL Hebrew", "Ezra SIL", "Cardo", "Arial Hebrew Scholar",
      "Times New Roman", serif; font-size: 1.3rem; direction: rtl; unicode-bidi: isolate; }
.pos { color: var(--muted); font-size: 0.82rem; font-style: italic; }
td.pos { max-width: 14rem; overflow-wrap: anywhere; }
.gloss { color: var(--ink); }
.bdb-id { color: var(--faint); font-size: 0.78rem; font-variant-numeric: tabular-nums; }
.count-info { color: var(--muted); font-size: 0.9rem; margin-bottom: 1rem; }
.col-lang { color: var(--muted); font-size: 0.82rem; }
.hw-note { color: var(--muted); font-style: italic; }
@media (max-width: 40rem) { .bdb-id, .col-lang { display: none; } }
"""

# Search ignores Hebrew vowel points and cantillation, accents, case, and final
# letter forms, so typing כפרת finds כַּפֹּרֶת and "pere" finds "père". Several
# words must all be present.
SEARCH_JS = """\
<script>
document.addEventListener('DOMContentLoaded', function() {
    var input = document.getElementById('search');
    if (!input) return;
    var bar = document.getElementById('toolbar');
    function place() {      // the column headings stick just below the search bar
        document.documentElement.style.setProperty('--toolbar-h', bar.offsetHeight + 'px');
    }
    if (bar) { place(); window.addEventListener('resize', place); input.addEventListener('input', place); }
    var FINALS = {'\\u05da': '\\u05db', '\\u05dd': '\\u05de', '\\u05df': '\\u05e0',
                  '\\u05e3': '\\u05e4', '\\u05e5': '\\u05e6'};
    function norm(s) {
        return s.normalize('NFD')
                .replace(/[\\u0591-\\u05c7]/g, '')      // Hebrew points, cantillation, maqaf
                .replace(/[\\u0300-\\u036f]/g, '')      // Latin accents
                .replace(/[\\u05da\\u05dd\\u05df\\u05e3\\u05e5]/g, function(c) { return FINALS[c]; })
                .toLowerCase();
    }
    var rows = Array.prototype.slice.call(document.querySelectorAll('tbody tr'));
    var found = document.getElementById('result-count');
    var total = rows.length;
    rows.forEach(function(r) { r._text = norm(r.textContent); });
    input.addEventListener('input', function() {
        var terms = norm(this.value).split(/\\s+/).filter(Boolean);
        var shown = 0;
        rows.forEach(function(r) {
            var ok = terms.every(function(t) { return r._text.indexOf(t) >= 0; });
            r.style.display = ok ? '' : 'none';
            if (ok) shown++;
        });
        if (found) found.textContent = terms.length ? shown + ' / ' + total : '';
    });
    input.addEventListener('keydown', function(e) {      // Escape empties the box
        if (e.key !== 'Escape' || !this.value) return;
        e.preventDefault();
        this.value = '';
        this.dispatchEvent(new Event('input'));
    });
});
</script>
"""

HAS_LETTER = re.compile('[\u05d0-\u05ea]')


def html_summary(path):
    """(headword, pos, primary) read from an entry's HTML, for the few entries whose
    JSON has no headword.

    These are the first entry of each Aramaic letter, which starts with the big letter
    itself, and two entries headed by a geresh. The word is looked for in the two
    paragraphs after the letter heading (or the first two paragraphs), preferring one
    that has a part of speech (BDB9264 also holds the introduction to the Aramaic
    section and a bare cross-reference). A headword with no Hebrew letter (the geresh)
    is completed with the word after it."""
    try:
        with open(path, encoding='utf-8') as f:
            text = f.read()
    except OSError:
        return '', '', ''
    body = text[text.find('</h1>'):]
    paras = re.findall(r'<p>(.*?)</p>', body, re.S)
    for i, p in enumerate(paras):
        if '<big>' in p:
            paras = paras[i + 1:]
            break
    found = []
    for p in paras[:2]:
        words = [re.sub(r'<[^>]+>', '', m.group(2)).strip()
                 for m in re.finditer(r'<(bdbheb|bdbarc)>(.*?)</\1>', p, re.S)
                 if '<big>' not in m.group(2)]
        words = [w for w in words if w]
        if words:
            found.append((p, words))
    if not found:
        return '', '', ''
    para, words = next((f for f in found if '<pos>' in f[0]), found[0])
    head = words[0]
    if not HAS_LETTER.search(head) and len(words) > 1:
        head = head + ' ' + words[1]

    def first(tag):
        m = re.search(rf'<{tag}>(.*?)</{tag}>', para, re.S)
        return ' '.join(re.sub(r'<[^>]+>', '', m.group(1)).split()) if m else ''
    return head, first('pos'), first('primary')


def load_entries():
    """Load all JSON entries, both English and French."""
    entries = []
    for fpath in sorted(glob.glob('json_output/BDB*.json')):
        bdb_id = Path(fpath).stem
        bdb_num = int(bdb_id[3:])
        try:
            with open(fpath) as f:
                en = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue

        fr_path = f'json_output_fr/{bdb_id}.json'
        fr = None
        if os.path.exists(fr_path) and os.path.getsize(fr_path) > 0:
            try:
                with open(fr_path) as f:
                    fr = json.load(f)
            except (json.JSONDecodeError, OSError):
                pass

        head_word = en.get('head_word') or ''
        en_extra = fr_extra = ('', '', '')
        if not HAS_LETTER.search(head_word):
            en_extra = html_summary(f'Entries/{bdb_id}.html')
            fr_extra = html_summary(f'Entries_fr/{bdb_id}.html')
            head_word = en_extra[0] or head_word
        first_letter = extract_first_letter(head_word) if head_word else ''

        entries.append({
            'id': bdb_id,
            'num': bdb_num,
            'head_word': head_word,
            'first_letter': first_letter,
            'language': language_of(bdb_num),
            'sort_key': alphabetic_key(head_word),
            'en_pos': en.get('pos') or en_extra[1],
            'en_primary': en.get('primary') or en_extra[2],
            'en_desc': en.get('description') or '',
            'fr_pos': ((fr.get('pos') or '') if fr else '') or fr_extra[1],
            'fr_primary': ((fr.get('primary') or '') if fr else '') or fr_extra[2],
            'fr_desc': (fr.get('description') or '') if fr else '',
        })
    # Second pass: assign letters to entries with empty head_word
    # (section dividers like BDB9264). Use the next entry's letter.
    for i, e in enumerate(entries):
        if e['first_letter']:
            continue
        # Look forward for the next entry with a letter
        for j in range(i + 1, len(entries)):
            if entries[j]['first_letter']:
                e['first_letter'] = entries[j]['first_letter']
                break
        # Fallback: look backward
        if not e['first_letter']:
            for j in range(i - 1, -1, -1):
                if entries[j]['first_letter']:
                    e['first_letter'] = entries[j]['first_letter']
                    break

    return entries


UNDER_ROOT = 40      # how far after a root its derivatives can stand


def load_cross_references(entries):
    """Rows for the unnumbered cross-references (see cross_references.py).

    Each is shaped like an entry, with 'see' holding the target as printed and 'num'
    the entry the row leads to."""
    texts = {}
    for e in entries:
        try:
            with open(f'Entries/{e["id"]}.html', encoding='utf-8') as f:
                texts[e['num']] = f.read()
        except OSError:
            pass
    resolver = cross_references.Resolver(
        (e['num'], e['language'], e['head_word'], cross_references.numeral(texts.get(e['num'], '')),
         e['en_pos'].startswith('verb'))
        for e in entries)
    # A word that has its own numbered entry just under the target needs no row.
    own = {}
    for e in entries:
        own.setdefault((e['language'], cross_references.pointed(e['head_word'])), []).append(e['num'])
    rows, seen = [], set()
    for e in entries:
        for ref in cross_references.references(texts.get(e['num'], '')):
            word, num, target, unum, under = ref
            shown = target or under
            if shown:
                n = num if target else unum
                shown = f'{n}. {shown}' if n else shown
            dest = resolver.resolve(e['language'], ref, e['num'])
            key = (e['language'], word, shown, dest)
            # An entry that is itself just this cross-reference is already listed.
            nearby = own.get((e['language'], cross_references.pointed(word)), [])
            if key in seen or any(0 <= n - dest <= UNDER_ROOT for n in nearby):
                continue
            seen.add(key)
            rows.append({
                'id': f'BDB{dest}', 'num': dest, 'head_word': word,
                'first_letter': extract_first_letter(word),
                'language': e['language'], 'sort_key': alphabetic_key(word),
                'see': shown,
            })
    return rows


def entry_gloss(entry, lang):
    """Short gloss for display: primary if available, else truncated description."""
    primary = entry[f'{lang}_primary']
    if primary:
        return primary if len(primary) <= 80 else primary[:77] + '...'
    desc = entry[f'{lang}_desc']
    if desc:
        return desc if len(desc) <= 80 else desc[:77] + '...'
    return ''


def html_page(title, body, extra_head='', include_search=False, theme='../theme.css'):
    """Wrap body in a full HTML page."""
    search = SEARCH_JS if include_search else ''
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="stylesheet" href="{theme}">
<style>{CSS}</style>
{extra_head}
{search}
</head>
<body>
<div class="container">
{body}
</div>
</body>
</html>
"""


def nav_bar(lang, slug='all', from_site=True):
    """Navigation bar."""
    s = L10N[lang]
    other = 'fr' if lang == 'en' else 'en'
    prefix = '' if from_site else 'site/'
    index_href = f'{prefix}index_{lang}.html' if not from_site else f'index_{lang}.html'
    other_suffix = f'_{slug}' if slug != 'index' else ''
    other_href = f'index_{other}{other_suffix}.html'
    if not from_site:
        other_href = f'site/{other_href}'
    all_href = f'index_{lang}_all.html'
    if not from_site:
        all_href = f'site/{all_href}'
    parts = [
        '<div class="nav">',
        f'<a href="{index_href}">{s["home"]}</a>',
        f' | <a href="{all_href}">{s["all_link"]}</a>',
        f' | <a href="{other_href}">{s["other_lang"]}</a>',
        '</div>',
    ]
    return ''.join(parts)


def entry_link(bdb_id, lang, from_site=True):
    """Return the href for an entry."""
    prefix = '../' if from_site else ''
    has_fr = os.path.exists(f"Entries_fr/{bdb_id}.html")
    has_en = os.path.exists(f"Entries/{bdb_id}.html")
    if lang == 'fr' and has_fr:
        return f'{prefix}Entries_fr/{bdb_id}.html'
    elif has_en:
        return f'{prefix}Entries/{bdb_id}.html'
    return '#'


def sort_for_display(entries):
    """Return entries sorted alphabetically with Hebrew before Aramaic.

    Primary key: language (Hebrew = 0 before Aramaic = 1).
    Secondary key: alphabetic sort of head_word with vowels stripped.
    Tertiary key: BDB number — stable tiebreaker for entries that
    normalize to the same letters.
    """
    return sorted(entries, key=lambda e: (e['language'], e['sort_key'],
                                          e['num']))


POS_LIMIT = 40


def short_pos(text):
    """The category as shown in the lists: cut at POS_LIMIT characters with "…"."""
    text = ' '.join(text.split())
    if len(text) <= POS_LIMIT:
        return text
    return text[:POS_LIMIT - 1].rstrip(' ,;[(') + '…'


def entry_table(entries, lang, from_site=True):
    """Build an HTML table of entries, alphabetical, Hebrew before Aramaic.

    The language of each entry is a column (so a search can use it too).
    """
    s = L10N[lang]
    rows = []
    for e in sort_for_display(entries):
        if 'see' in e:          # a cross-reference
            pos = s['xref']
            gloss = s['see']
            if e['see']:
                gloss += f' <span class="hw" lang="he">{html.escape(e["see"])}</span>'
        else:
            gloss = html.escape(entry_gloss(e, lang))
            pos = html.escape(short_pos(e[f'{lang}_pos']))
        bdb = e['id']
        link = entry_link(bdb, lang, from_site)
        if e['head_word'].strip():
            word = f'<span class="hw">{html.escape(e["head_word"])}</span>'
        else:
            word = f'<span class="hw-note">{html.escape(s["note"])}</span>'
        rows.append(
            f'<tr>'
            f'<td><a href="{link}">{word}</a></td>'
            f'<td class="col-lang">{s["lang_short"][e["language"]]}</td>'
            f'<td class="pos">{pos}</td>'
            f'<td class="gloss">{gloss}</td>'
            f'<td class="bdb-id">{bdb}</td>'
            f'</tr>'
        )
    return (
        f'<table><thead><tr>'
        f'<th>{s["col_word"]}</th><th class="col-lang">{s["col_lang"]}</th>'
        f'<th>{s["col_pos"]}</th><th>{s["col_gloss"]}</th><th class="bdb-id">ID</th>'
        f'</tr></thead><tbody>\n'
        + '\n'.join(rows)
        + '\n</tbody></table>'
    )


def count_line(rows, s):
    """The number of entries and of cross-references in a list."""
    refs = sum('see' in r for r in rows)
    text = f'{len(rows) - refs:,} {s["subtitle_entries"]}'
    if refs:
        text += f' + {refs:,} {s["xref_count"]}'
    return f'<p class="count-info">{text}</p>'


def search_bar(s, placeholder):
    """The search box, which stays at the top of the window while the list scrolls."""
    return (f'<div class="toolbar" id="toolbar">'
            f'<input type="text" id="search" class="search-box" placeholder="{s[placeholder]}">'
            f'<p class="search-hint">{s["search_hint"]} <span id="result-count"></span></p>'
            f'</div>')


def generate_all_page(entries, lang):
    """Single page with all entries + search box."""
    s = L10N[lang]
    body = (
        nav_bar(lang, 'all')
        + f'<h1>{s["all_title"]}</h1>'
        + count_line(entries, s)
        + search_bar(s, 'search_all')
        + entry_table(entries, lang)
    )
    return html_page(s['all_title'], body, include_search=True)


def generate_letter_page(entries, letter, letter_name, slug, lang):
    """Page for a single Hebrew letter."""
    s = L10N[lang]
    title = f'{letter_name} ({letter}) — BDB {s["label"]}'
    body = (
        nav_bar(lang, slug)
        + f'<h1><span class="hw" style="font-size:1.4em">{letter}</span> '
        + f'{letter_name} — {s["label"]}</h1>'
        + count_line(entries, s)
        + search_bar(s, 'search_short')
        + entry_table(entries, lang)
    )
    return html_page(title, body, include_search=True)


def generate_index_page(entries, lang, letter_counts, from_site=True):
    """Index page with alphabet grid. Used for both site/ and root."""
    s = L10N[lang]
    other = 'fr' if lang == 'en' else 'en'
    prefix = '' if from_site else 'site/'

    cards = []
    for letter, name, slug in HEBREW_ALPHABET:
        count = letter_counts.get(letter, 0)
        if count == 0:
            continue
        cards.append(
            f'<a class="alpha-card" href="{prefix}index_{lang}_{slug}.html">'
            f'<span class="alpha-letter">{letter}</span>'
            f'<span class="alpha-name">{name}</span>'
            f'<span class="alpha-count">{count:,}</span>'
            f'</a>'
        )

    other_index = f'{prefix}index_{other}.html'
    all_href = f'{prefix}index_{lang}_all.html'

    body = f"""\
<h1>{s['title']}</h1>
<p class="subtitle">{s['subtitle_prefix']} {len(entries):,} {s['subtitle_entries']} &mdash;
    <a href="{all_href}">{s['all_link']}</a> |
    <a href="{other_index}">{s['other_lang']}</a>
</p>

<h2>{s['by_letter']}</h2>
<div class="alpha-grid">
{''.join(cards)}
</div>
<p><a href="{entry_link(f'BDB{ARAMAIC_START}', lang, from_site)}#intro">{s['aramaic_intro']}</a></p>
"""
    return html_page(s['title'], body, theme='../theme.css' if from_site else 'theme.css')


def main():
    print('Loading entries...')
    entries = load_entries()
    print(f'Loaded {len(entries)} entries.')

    os.makedirs(SITE_DIR, exist_ok=True)

    by_letter = {}
    for e in entries:
        ch = e['first_letter']
        by_letter.setdefault(ch, []).append(e)

    letter_counts = {ch: len(lst) for ch, lst in by_letter.items()}

    # Cross-references go in the lists, but are not counted as entries.
    refs = load_cross_references(entries)
    print(f'Found {len(refs)} cross-references.')
    refs_by_letter = {}
    for r in refs:
        refs_by_letter.setdefault(r['first_letter'], []).append(r)

    # site/index_fr.html and site/index_en.html
    for lang in ('fr', 'en'):
        fname = f'{SITE_DIR}/index_{lang}.html'
        print(f'Writing {fname}')
        with open(fname, 'w') as f:
            f.write(generate_index_page(entries, lang, letter_counts,
                                        from_site=True))

    # index.html in project root — same content as site/index_fr.html
    # but with links prefixed by site/
    print('Writing index.html')
    with open('index.html', 'w') as f:
        f.write(generate_index_page(entries, 'fr', letter_counts,
                                    from_site=False))

    # All-entries pages
    for lang in ('fr', 'en'):
        fname = f'{SITE_DIR}/index_{lang}_all.html'
        print(f'Writing {fname}')
        with open(fname, 'w') as f:
            f.write(generate_all_page(entries + refs, lang))

    # Per-letter pages
    for letter, name, slug in HEBREW_ALPHABET:
        letter_entries = by_letter.get(letter, [])
        if not letter_entries:
            continue
        for lang in ('fr', 'en'):
            fname = f'{SITE_DIR}/index_{lang}_{slug}.html'
            print(f'Writing {fname} ({len(letter_entries)} entries)')
            with open(fname, 'w') as f:
                f.write(generate_letter_page(
                    letter_entries + refs_by_letter.get(letter, []),
                    letter, name, slug, lang
                ))

    # Entries with non-standard first chars
    alphabet_keys = {ch for ch, _, _ in HEBREW_ALPHABET}
    misc = [e for e in entries if e['first_letter'] not in alphabet_keys]
    if misc:
        for lang in ('fr', 'en'):
            fname = f'{SITE_DIR}/index_{lang}_misc.html'
            print(f'Writing {fname} ({len(misc)} entries)')
            with open(fname, 'w') as f:
                f.write(generate_letter_page(
                    misc, '?', 'Other', 'misc', lang
                ))

    # 1 root index + 2 site indexes + 2 all + per-letter + misc
    total_files = 1 + 2 + 2 + sum(
        2 for l, _, _ in HEBREW_ALPHABET if l in by_letter
    ) + (2 if misc else 0)
    print(f'Done. Generated {total_files} HTML files.')

    # Validation: every Entries/*.html and Entries_fr/*.html must be indexed
    indexed_ids = {e['id'] for e in entries}
    errors = []

    for d in ('Entries', 'Entries_fr'):
        if not os.path.isdir(d):
            continue
        html_ids = {Path(p).stem for p in glob.glob(f'{d}/BDB*.html')}
        missing = sorted(html_ids - indexed_ids,
                         key=lambda x: int(x[3:]))
        if missing:
            errors.append(f'{d}/: {len(missing)} entries not in index: '
                          f'{", ".join(missing[:10])}'
                          f'{"..." if len(missing) > 10 else ""}')

    # Check per-letter pages cover all entries
    letter_total = sum(len(lst) for ch, lst in by_letter.items()
                       if ch in alphabet_keys)
    if letter_total != len(entries):
        unassigned = len(entries) - letter_total
        errors.append(f'{unassigned} entries not assigned to any '
                      f'Hebrew letter page')

    if errors:
        for err in errors:
            print(f'ERROR: {err}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
