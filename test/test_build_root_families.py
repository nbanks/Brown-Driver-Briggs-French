#!/usr/bin/env python3
"""Tests for scripts/build_root_families.py (the "Same root" strip)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scripts.build_root_families import families, is_head, is_name


def entry(num, hw, pos):
    return {'id': f'BDB{num}', 'num': num, 'head_word': hw, 'en_pos': pos}


def test_verbs_and_bare_roots_start_a_family_but_names_and_nouns_do_not():
    assert is_head('יָקַר', 'verb')
    assert not is_head('יָקָר', 'adjective')
    assert is_head('יקב', '')                     # bare root heading
    assert not is_head('יֶ֫קֶב', '')              # has vowels: not a root heading
    assert not is_head('יקב', 'proper name, masculine')
    assert not is_head('יָרֵא', 'verbal adjective')
    assert is_name('proper name, masculine') and is_name('adjective [of a people]')
    assert not is_name('noun masculine')


def test_print_order_groups_derivatives_under_the_last_verb():
    es = [entry(1, 'יָקַר', 'verb'), entry(2, 'יָקָר', 'adjective'), entry(3, 'יְקָר', 'noun masculine'),
          entry(4, 'יָרֵא', 'verb'), entry(5, 'יִרְאָה', 'noun feminine')]
    head_of, moves = families(es, {}, {}, {})
    assert head_of == {1: 1, 2: 1, 3: 1, 4: 4, 5: 4} and moves == []


def test_strongs_moves_a_noun_printed_before_its_verb_and_logs_it():
    es = [entry(1, 'אָבַל', 'verb'), entry(2, 'אָבָק', 'noun masculine'), entry(3, 'אָבַק', 'verb')]
    strongs = {1: ['H56'], 2: ['H80'], 3: ['H79']}
    sources = {'H80': (['H79'], 'from root of 79;')}
    head_of, moves = families(es, sources, strongs, {})
    assert head_of[2] == 3
    assert moves[0][0] == 2 and moves[0][-1] == 'yes'


def test_far_away_strongs_derivations_are_logged_but_not_applied():
    es = [entry(1, 'אָבַל', 'verb'), entry(2, 'אֶ֫בֶן', 'noun feminine')]
    es += [entry(100 + i, 'x', 'noun') for i in range(30)] + [entry(200, 'בָּנָה', 'verb')]
    strongs = {2: ['H68'], 200: ['H1129']}
    head_of, moves = families(es, {'H68': (['H1129'], 'from the root of 1129;')}, strongs, {})
    assert head_of[2] == 1 and moves[0][-1] == 'no'


def test_compounds_and_manual_overrides():
    es = [entry(1, 'a', 'verb'), entry(2, 'b', 'proper name, masculine'), entry(3, 'c', 'verb')]
    head_of, _ = families(es, {'H2': (['H1', 'H3'], 'from 1 and 3;')}, {2: ['H2'], 1: ['H1'], 3: ['H3']}, {})
    assert head_of[2] == 1                         # two sources: left where the print puts it
    head_of, _ = families(es, {}, {}, {2: 3})
    assert head_of[2] == 3                         # a manual override wins


def test_a_family_stops_at_the_start_of_a_letter():
    rows = [{'num': 1, 'head_word': 'תָּשַׁע', 'en_pos': 'verb'},
            {'num': 2, 'head_word': 'אֵב', 'en_pos': 'noun'},      # opens a letter
            {'num': 3, 'head_word': 'ב', 'en_pos': ''},            # article on a letter
            {'num': 4, 'head_word': 'בְּ', 'en_pos': 'preposition'}]
    head_of, _ = families(rows, {}, {}, {}, openings={2, 3})
    assert head_of == {1: 1, 2: 2, 3: 3, 4: 4}
