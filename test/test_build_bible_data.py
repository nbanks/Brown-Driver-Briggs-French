#!/usr/bin/env python3
"""Tests for scripts/build_bible_data.py (the Hebrew verses shown by the verse pane)."""

import os
import sys
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.build_bible_data import NS, book_verses, clean, js_file, strong, verse_parts, verse_text

OSIS = '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace"><osisText><div type="book">%s</div></osisText></osis>'


def verse(xml):
    return ET.fromstring(f'<verse xmlns="{NS[1:-1]}" osisID="Gen.1.1">{xml}</verse>')


def test_cantillation_is_removed_and_vowels_kept():
    # bet with dagesh and sheva, resh with tsere and a cantillation mark (U+0596)
    assert clean("בְּרֵ֖אשִׁ֖ית") == "בְּרֵאשִׁית"


def test_morpheme_slashes_are_removed():
    assert clean("בְּ/רֵאשִׁית") == "בְּרֵאשִׁית"


def test_holam_haser_and_qamats_qatan_are_written_as_holam_and_qamats():
    assert clean("אֺ") == "אֹ"
    assert clean("אׇ") == "אָ"


def test_words_maqaf_and_sof_pasuq():
    v = verse('<w>כָּל</w><seg type="x-maqqef">־</seg><w>הָאָרֶץ</w><seg type="x-sof-pasuq">׃</seg>')
    assert verse_text(v) == "כָּל־הָאָרֶץ׃"
    v = verse("<w>אֵת</w><w>הָאָרֶץ</w>")
    assert verse_text(v) == "אֵת הָאָרֶץ"


def test_ketiv_is_followed_by_the_qere_in_brackets():
    v = verse('<w type="x-ketiv">הוצא</w><note type="variant"><catchWord>הוצא</catchWord>'
              '<rdg type="x-qere"><w>הַיְצֵ֖א</w></rdg></note><w>אִתָּךְ</w>')
    assert verse_text(v) == "הוצא [הַיְצֵא] אִתָּךְ"


def test_letters_inside_child_elements_are_kept():
    # a large or suspended letter is written as a child element of <w>
    v = verse('<w>שְׁמַ<seg type="x-large">ע</seg></w>')
    assert verse_text(v) == "שְׁמַע"


def test_book_verses_and_output_format(tmp_path):
    xml = ('<chapter osisID="Gen.1"><verse osisID="Gen.1.1"><w>אֵת</w></verse>'
           '<verse osisID="Gen.1.2"><w>אֵת</w></verse></chapter>')
    p = tmp_path / "Gen.xml"
    p.write_text(OSIS % xml, encoding="utf-8")
    chapters = book_verses(p)
    assert chapters == {1: [["אֵת", "-"], ["אֵת", "-"]]}
    assert js_file("Gen", chapters) == 'BDBBible.add("Gen",{"1":[["אֵת","-"],["אֵת","-"]]});\n'


def test_a_gap_in_verse_numbers_is_an_error(tmp_path):
    xml = '<chapter osisID="Gen.1"><verse osisID="Gen.1.1"><w>אֵת</w></verse><verse osisID="Gen.1.3"><w>אֵת</w></verse></chapter>'
    p = tmp_path / "Gen.xml"
    p.write_text(OSIS % xml, encoding="utf-8")
    with pytest.raises(ValueError):
        book_verses(p)


def test_strong_numbers_ignore_prefixes_and_letter_suffixes():
    assert strong("c/b/3605") == "3605"
    assert strong("d/776") == "776"
    assert strong("1254 a") == "1254"
    assert strong("") == "-" and strong(None) == "-"


def test_lemmas_follow_the_displayed_words():
    v = verse('<w lemma="b/7225">בְּ/רֵאשִׁית</w><w lemma="1254 a">בָּרָא</w><seg type="x-maqqef">־</seg>'
              '<w lemma="430">אֱלֹהִים</w><w type="x-ketiv" lemma="3318">הוצא</w>'
              '<note type="variant"><rdg type="x-qere"><w lemma="d/3318">הַיְצֵא</w></rdg></note>'
              '<seg type="x-sof-pasuq">׃</seg>')
    text, lemmas = verse_parts(v)
    assert text == "בְּרֵאשִׁית בָּרָא־אֱלֹהִים הוצא [הַיְצֵא]׃"
    assert lemmas == "7225 1254 430 3318 3318"
