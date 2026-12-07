#!/usr/bin/env python3
"""Tests for the sorting and headword fallbacks in scripts/generate_index.py."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.generate_index import alphabetic_key, html_summary


def test_sin_sorts_after_resh_and_before_shin():
    words = ['תֵּבָה', 'שָׁר', 'רֵעַ', 'שָׂר', 'רִשְׁעָה']
    assert sorted(words, key=alphabetic_key) == ['רֵעַ', 'רִשְׁעָה', 'שָׂר', 'שָׁר', 'תֵּבָה']


def test_points_geresh_and_final_forms_do_not_affect_the_order():
    assert alphabetic_key('׳ יְהוֺ') == 'יהו'
    assert alphabetic_key('מֶ֫לֶךְ') == alphabetic_key('מלכ')


def test_headword_after_a_big_letter_prefers_the_paragraph_with_a_part_of_speech(tmp_path):
    p = tmp_path / 'e.html'
    p.write_text('<h1>x</h1><p>intro</p><p><bdbheb><big>א</big></bdbheb></p>'
                 '<p>[<bdbarc>אָב</bdbarc>] see</p>'
                 '<p>[<bdbarc>אֵב</bdbarc>] <pos>noun masculine</pos> <primary>fruit</primary></p>',
                 encoding='utf-8')
    assert html_summary(str(p)) == ('אֵב', 'noun masculine', 'fruit')


def test_geresh_headword_is_completed_with_the_next_word(tmp_path):
    p = tmp_path / 'e.html'
    p.write_text('<h1>x</h1><p><bdbheb>׳</bdbheb> <bdbheb>יְהוֺ</bdbheb> <pos>proper name</pos></p>',
                 encoding='utf-8')
    assert html_summary(str(p)) == ('׳ יְהוֺ', 'proper name', '')
