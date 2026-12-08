import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))

import cross_references as c  # noqa: E402


def h(word):
    return f'<bdbheb>{word}</bdbheb>'


def test_plain_line_with_numeral():
    line = f'{h("אָב")} see II. {h("<reflink>אבה</reflink>")}.'
    assert c.parse_line(line) == [('אָב', 'II', 'אבה', '', '')]


def test_two_words_and_two_clauses():
    line = (f'{h("מַּ")} see {h("מָה")}. [{h("מַאֲבוּס")}], {h("מַאֲכָל")} see below '
            f'{h("אכל")}.')
    assert [(r[0], r[2]) for r in c.parse_line(line)] == [
        ('מַּ', 'מָה'), ('מַאֲבוּס', 'אכל'), ('מַאֲכָל', 'אכל')]


def test_target_under_a_root_and_filler_words():
    line = f'{h("הָשְׁפוֺת")} see {h("אַשְׁפֹּת")} below {h("שׁפת")}.'
    assert c.parse_line(line) == [('הָשְׁפוֺת', '', 'אַשְׁפֹּת', '', 'שׁפת')]
    line = f'{h("גַּב")} back, etc., see below {h("גבב")}'
    assert c.parse_line(line)[0][2] == 'גבב'


def test_articles_are_not_cross_references():
    assert c.parse_line(f'{h("מוֺת")} <pos>noun</pos> death (see Hebrew)') == []
    assert c.parse_line(f'{h("אָב")} see <ref ref="Gen 1:1">Gen 1:1</ref>') == []


def test_resolver_roots_words_and_doubt():
    r = c.Resolver([(1, 0, 'זָנָה', '', True), (2, 0, 'אבה', 'I', False),
                    (3, 0, 'אָבָה', 'II', True), (4, 0, 'כֵּן', 'I', False),
                    (5, 0, 'כֵּן', 'II', False)])
    assert r.find(0, 'זנה') == 1          # a bare root finds the verb
    assert r.find(0, 'אבה', 'II') == 3
    assert r.find(0, 'אבה') is None       # two homographs, none named
    assert r.find(0, 'כֵּן', 'II') == 5
    assert r.resolve(0, ('לָכֵן', '', 'כֵּן', '', ''), 99) == 99
