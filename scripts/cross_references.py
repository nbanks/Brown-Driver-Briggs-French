#!/usr/bin/env python3
"""The unnumbered cross-references of the lexicon ("אָב see II. אבה").

BDB prints many words that have no article of their own, only a line pointing to
where they are treated. In the data these lines have no entry number: they sit in
the file of a neighbouring entry, so the search lists did not show them. This module
reads them from the English entry files so that generate_index.py can list them.

A line is taken only if it has the plain shape "word(s) see target" and holds no
Bible reference. A target is linked only when exactly one entry matches it;
otherwise the list links to the page that prints the line.
"""
import html
import re
import unicodedata

WORD = re.compile(r'<(bdbheb|bdbarc)\b[^>]*>(.*?)</\1>', re.S)
PARA = re.compile(r'<p\b[^>]*>(.*?)</p>', re.S)
LETTER = re.compile('[א-ת]')

_H = '\x01[^\x02]*\x02'
_NUM = r'(?:[IV]+\.?(?:\s*[,&]\s*[IV]+\.?)*(?<=\.)\s*,?\s*)?'
_HEAD = rf'[\[\(†\s]*{_NUM}[\[\(†\s]*{_H}[\]\)\?]*'
# Words that may stand between the head words and "see".
_DESCR = (r'(?:\s*(?:and similar )?proper names?(?:\s*,?\s*(?:masculine|feminine|'
          r'of a (?:people|location|deity|territory)))*\.?)?')
CLAUSE = re.compile(
    rf'(?P<heads>{_HEAD}(?:\s*(?:,|and|&|=)?\s*{_HEAD})*)'
    rf'{_DESCR}(?:\s+(?!see\b)[a-z]+\b)?(?:\s*,?\s*etc\.)?\s*,?\s*see\b\s*(?:also\s+)?(?:(?:below|above)\b\s*)?'
    rf'(?:(?P<num>[IV]+)\.\s*|{_NUM})?(?:\[?\s*\x01(?P<target>[^\x02]*)\x02\s*\]?)?'
    rf'(?:\s*,?\s*(?:below|above)\b\s*(?:(?P<unum>[IV]+)\.\s*)?'
    rf'(?:\[?\s*\x01(?P<under>[^\x02]*)\x02\s*\]?)?)?')
# What may separate two clauses of one line.
GAP = re.compile(r'(?:[\s.;,)\]]|below\b|above\b|and\b|p\.\s*\d+)*')


def _flat(fragment):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', '', fragment)).split())


def marked(paragraph):
    """The text of a paragraph, each Hebrew word wrapped in \\x01 ... \\x02."""
    out = WORD.sub(lambda m: '\x01' + _flat(m.group(2)) + '\x02', paragraph)
    return _flat(out)


def parse_line(paragraph):
    """[(word, numeral, target, under_numeral, under)] for one paragraph.

    Empty when the paragraph is not a plain cross-reference line."""
    if re.search(r'<ref\b|<big\b', paragraph):
        return []
    text = marked(paragraph)
    if len(text) > 300:
        return []
    found, pos = [], 0
    while pos < len(text):
        m = CLAUSE.match(text, pos)
        if not m:
            break
        for word in re.findall('\x01([^\x02]*)\x02', m['heads']):
            if LETTER.search(word):
                found.append((word.strip(' .,'), m['num'] or '',
                              (m['target'] or '').strip(' .,'),
                              m['unum'] or '', (m['under'] or '').strip(' .,')))
        pos = GAP.match(text, m.end()).end()
    return found


def references(entry_html):
    """All cross-references printed in one entry file."""
    body = entry_html.split('</language>', 1)[-1]
    out = []
    for p in PARA.findall(body):
        out.extend(parse_line(p))
    return out


def numeral(entry_html):
    """The homograph numeral that opens an entry ("II" of "II. אָבָה"), or ''."""
    body = entry_html.split('</language>', 1)[-1]
    m = PARA.search(body)
    n = m and re.match(r'[\[\(†\s]*([IV]+)\.', _flat(m.group(1)))
    return n.group(1) if n else ''


def pointed(word):
    """A word without accents, for exact comparison of consonants and vowels."""
    w = unicodedata.normalize('NFD', word)
    w = re.sub('[֑-ֽֿ֯]', '', w).replace('ֺ', 'ֹ')
    return w.strip('[]() .,†')


def consonants(word):
    """The letters of a word, keeping only the shin and sin dots."""
    return re.sub('[\u05b0-\u05bc\u05c7]', '', pointed(word))


class Resolver:
    """Finds the one entry a target names.

    Takes (number, language, headword, numeral, is_verb) for every entry. A target
    written without vowels is a root: it matches the verbs and bare roots with those
    consonants ("see זנה" leads to the verb זָנָה). A vocalised target must match a
    headword vowel for vowel."""

    def __init__(self, entries):
        self.words, self.roots = {}, {}
        for num, language, head, homograph, is_verb in entries:
            self.words.setdefault((language, pointed(head)), []).append((num, homograph))
            if is_verb or pointed(head) == consonants(head):
                self.roots.setdefault((language, consonants(head)), []).append((num, homograph))

    def find(self, language, target, homograph=''):
        if not target:
            return None
        word = pointed(target)
        if word == consonants(target):
            hits = self.roots.get((language, word)) or self.words.get((language, word), [])
        else:
            hits = self.words.get((language, word), [])
        if homograph:
            hits = [h for h in hits if h[1] == homograph]
        return hits[0][0] if len(hits) == 1 else None

    def resolve(self, language, ref, host):
        """The entry number a reference leads to; the host page if that is unclear."""
        _, num, target, unum, under = ref
        return (self.find(language, target, num)
                or self.find(language, under, unum)
                or host)
