# TODO — llm_verify test suite and txt verification

## Context

We updated `scripts/llm_verify_txt.md` (the verification prompt) and `AGENTS.md`
to improve accent detection on biblical proper names (Ésaü, Ézéchiel, etc.).
Changes made on 2026-02-20:

- Added "RÈGLE ABSOLUE" table of biblical names requiring accents in llm_verify_txt.md
- Moved section E (Victorian English) next to sections A–D
- Removed duplicate "Biais de détection" section
- Strengthened bias: "En cas de doute, répondez WARN ou ERROR — jamais CORRECT"
- Added Example 11 (BDB956, père d'Ezechiel → ERROR for missing accent)
- Updated AGENTS.md with Ésaü, Éphraïm, Égypte examples and errata workflow

## Step 1: Run the test suite with updated prompt ✅

- [x] Run: `python3 test/run_test.py --fresh`
- [x] Results saved as `test/llm_verify_test_results_qwen3.5-v3.txt`

## Step 2: Save and document the test results ✅

- [x] Results saved and compared against expected.txt
- [x] Key test case BDB1136.txt (Esau without accent) confirmed as ERROR

## Step 3: Run llm_verify on actual translations (txt only) ✅

- [x] Ran `python3 scripts/llm_verify.py --mode txt` on two machines:
  - Remote server (4-bit quantization, Qwen 3.5 397B) → `llm_verify_txt_results.txt` (5925 entries)
  - Local machine (2-bit quantization) → `llm_verify_txt_results-local.txt` (3810 entries)
- [x] First 3336 lines were identical (started as the same file before forking)
- [x] Merged into `llm_verify_txt_results-new.txt` (6222 entries, sorted by BDB number):
  - All entries from Q4 (remote/4-bit) as the primary source
  - 297 unique entries supplemented from Q2 (local/2-bit)
  - 177 entries verified by both → saved in `llm_verify_txt_results-dual.txt`
    with Q4/Q2 prefix for comparison
- [ ] Rename `llm_verify_txt_results-new.txt` → `llm_verify_txt_results.txt`
- [ ] Continue running llm_verify until all ~10022 entries are checked
  (~3800 remaining)

## Step 4: Analyse quantization accuracy (Q4 vs Q2) ✅

See `doc/quantization-comparison.md` for full writeup.

- [x] 87% agreement rate (154/177 entries)
- [x] All 23 disagreements manually reviewed against actual files
- [x] Q4 (mxfp_moe) correct in 70% of disagreements, Q2 (IQ2_XS) in 30%
- [x] Q2's dominant failure: too picky (flagging French words as English)
- [x] Conclusion: Q4 alone is sufficient for remaining entries; Q2 adds noise

## Step 5: Fix ERROR/WARN entries with agent team

After llm_verify is complete, use Claude Code with a team of sub-agents to
review and fix flagged entries. Split work by last digit of BDB number
(matching `untranslated.py` convention) for parallel processing.

- [ ] Write a script to extract ERROR/WARN counts per digit from
  `llm_verify_txt_results.txt`
- [ ] Spawn sub-agents (one per digit or group of digits) to review and fix
  flagged translations
- [ ] Re-run llm_verify on fixed entries to confirm corrections

## Step 6: Validate and fix Entries_fr/ HTML output

The `scripts/validate_html.py` script has been improved and tested (14 test
cases in `test/validate_html/`). Current corpus results (2,393 files):
- 1,738 clean (73%), 655 with issues (27%)
- Most common issues: missing French text, missing refs, missing Hebrew

Known false positives to fix in the validator:
- [ ] HTML entities not decoded (`&amp;` vs `et` in txt_fr)
- [ ] Subscript `_N_` notation not stripped from txt_fr comparison
- [ ] C1 control characters in some HTML files

After fixing false positives:
- [ ] Re-run validator on full corpus to get accurate error count
- [ ] Review and fix flagged Entries_fr/ files (or regenerate them)
- [ ] Generate remaining ~7,600 Entries_fr/ files

HTML assembly improvements (llm_html_assemble.py):
- [x] `extract_html`: strip trailing-only markdown fences (LLM omits opening fence)
- [x] `check_llm_errata`: recover HTML placeholder from errata responses
- [ ] Sub-split oversized HTML chunks (see below)

### Sub-splitting oversized HTML chunks

**Problem:** 79 chunks exceed 30KB of HTML. The largest is BDB2162 chunk 1 at
190KB. Hebrew text inflates token counts ~2-3x vs Latin text, so a 130KB
prompt can exceed the LLM's context window. These entries consistently FAIL
because the LLM returns no output or truncated garbage.

**Top offenders (>60KB HTML):**
```
BDB2162 chunk 1/6  190KB stem   (9 sense, 17 subsense divs inside)
BDB2145 chunk 1/3  148KB stem   (SKIP-FAILED in current run)
BDB4264 chunk 5/8  146KB sense
BDB5441 chunk 1/4  122KB stem
BDB8185 chunk 1/4   84KB stem
BDB8502 chunk 1/6   81KB stem
```

**Approach — implemented with dot notation (1.1, 1.1.3, etc.):**

- [x] `subsplit_html()` added to `split_entry.py` — recursive splitting at
  div.sense/div.subsense boundaries, unlimited depth, 10KB target
- [x] Split marker format changed from `@@SPLIT:type@@` to `## SPLIT N type`
  (numbered, markdown-style). Both `Entries_txt/` and `Entries_txt_fr/` converted.
- [x] All scripts and tests updated to new format.
- [x] Sub-split markers (`## SPLIT N.M type`) injected into `Entries_txt/` for
  278 oversized entries. Hierarchical: `1.1`, `1.1.1`, `1.1.2`, `1.2`, etc.
  5 entries reach depth 3 (BDB2162, BDB4264, BDB5277, BDB5441, BDB8502).
- [x] `inject_split_markers()` in `extract_txt.py` uses two-pass approach:
  depth-1 `subsplit_html` for intermediate markers, full depth for leaf markers.
- [x] `determine_split_divs()` consolidated as single canonical split-finder in
  `split_entry.py`. Both `split_html()` and `extract_txt.py` use it.
- [x] `subsplit_txt()` added to `split_entry.py` — splits at leaf markers only
  (skips intermediate grouping markers).
- [x] `split_txt()` regex narrowed to `\d+` (integer only) so sub-split markers
  are ignored at top level.
- [x] All 116 tests pass. 10022 `Entries_txt/` files regenerated.
- [ ] Inject matching sub-split markers into `Entries_txt_fr/` (280 entries).
  Use team of sonnet agents + `check_splits.py` verification.
- [ ] Integrate sub-splitting into `llm_html_assemble.py`
- [ ] Enhance `check_hebrew.py` to support per-subsection Hebrew comparison.
  Currently it compares whole files; with sub-split markers it could compare
  Hebrew preservation section-by-section, making it easier to pinpoint where
  a translation dropped or mangled Hebrew text in large entries.

## Data fixes

- [x] BDB1045: `MaÁÁeba` → `Maṣṣeba` (mojibake from HTML extraction;
  confirmed against PDF page 320). Fixed in Entries/, Entries_txt/,
  Entries_txt_fr/, Entries_fr/. See `doc/pdf-lookup.md` for the technique.
- [x] BDB1045: `dans à l'intérieur de` → `à l'intérieur de` in Entries_txt_fr/
  (pléonasme from literal translation of BDB's compressed "in within").

## Passe latin/allemand (doc/improvements.md §1 et §8) ✅ 2026-07-29

- [x] Balayage `find_latin.py --recall --german` (2 250 lignes / 1 504 fichiers)
  trié par 10 agents Opus (un par chiffre BDB final).
- [x] ~340 entrées corrigées : gloses latines des lexiques (Freytag, Castell,
  Thesaurus), citations latines (Jérôme), prose allemande, anglais résiduel.
  Corrections journalisées dans `errata-0.txt` … `errata-9.txt`.
- [x] Politique fixée en cours de passe (à confirmer par Nathan) : les leçons
  des versions anciennes (ᵑ9/Vulgate) restent en latin, comme les leçons
  grecques ᵐ5 — données de critique textuelle, pas des gloses. Idem titres
  d'ouvrages, comparanda allemands, noms botaniques, équivalences
  interlangues de BDB (« = quod, ὅτι », « = senescere »).
- [x] Vérifié sur arbre fusionné : `validate_html.py` 10 022/10 022 propres ;
  `check_preserved.py` 0 écart ; `find_latin.py` (mode précis) 89 → 15
  lignes, toutes des conservations volontaires documentées.
- [x] Installé le 2026-07-29 après ouverture des permissions par Nathan :
  343 paires txt+html copiées dans `Entries_txt_fr/` et `Entries_fr/`,
  `staging_latin/` supprimé, 10 JSON déjà modifiés en place dans
  `json_output_fr/`. Vérifié sur l'arbre réel : `validate_html.py`
  10 022/10 022 propres, `check_preserved.py` 0 écart. Index du site
  régénéré (`generate_index.py`, 6 pages françaises modifiées).

## Notes

- The llama.cpp server must be running before any verification steps
- If the machine is turned off, resume from wherever you left off — the scripts
  are idempotent (results append, duplicates resolved by newest-wins)
- Only check `--mode txt` for now — html and json verification will come later
  once those translation steps are further along
- Previous test results are saved in `test/llm_verify_test_results_*.txt` for
  comparison across models and prompt versions
- Post-pipeline improvement ideas (Latin glosses, review backlog, site
  features, …) are catalogued in `doc/improvements.md`; the Latin/German
  finder is `scripts/find_latin.py`

## Open items (added 2026-12-06 by Jacques Boulet, who now oversees the repo)

- [ ] **Trouble cases: references that name a verse that does not exist.** 25 in
      chapter 1 are listed with candidate corrections in `doc/reference-check.md`;
      the other ~1,060 of the 1,089 flagged are not yet sorted (many are Ben Sira
      cited under "Eccl", or English/Hebrew verse numbering). A wrongly read book
      can leave neighbouring references valid-looking, so each needs the printed
      page. Do these with the owner's review, not in bulk.
- [ ] BDB3494: the printed text has a final "l. 8" after ימה that the data lost.
- [x] Click a Bible reference to see the Hebrew text: done (`bible/`). No verse-number
      conversion was needed: BDB cites the Hebrew numbering (checked on 138,000 references).
- [x] Entry navigation (2026-12-07): Home, letter list, search, other language, previous/next
      entry with the arrow keys, clickable cross-references. Built in the browser from
      `site/nav-data.js`; run `python3 scripts/build_nav_data.py` after adding or removing entries.
- [x] One shared palette (`theme.css`), blue; orange only for data-quality flags.
- [x] Doubled `<html><head>` and stray `</html>` left in 14 French entries by the translation
      chunks removed; `<meta charset="utf-8">` added to every entry. (The `˝` before the title of
      BDB4046 is in the text layers too, so it was left.)
- [x] "Same root" strip on every entry (2026-12-07), with a proper-names toggle and Shift + arrow
      keys to the previous/next family. Families follow the print order of BDB (a verb or bare
      root, then its derivatives); Strong's "from …" derivations correct nouns printed before their
      verb (572 entries). Rebuild with `python3 scripts/build_root_families.py PATH/TO/HebrewLexicon`.
- [ ] Root families: review `doc/root-families-moves.csv` (1,713 entries where Strong's names another
      family; 572 applied because the verb is printed nearby, 1,141 not applied). Correct a family
      in `doc/root-families-overrides.csv`. Known weak spots: names without a part of speech and
      unvowelled look like root headings; a bare root can be a name.
- [ ] A page showing a whole family at once (left out for now).
- [ ] Verse pane: possible additions are a French or English translation of the verse (needs a
      public-domain source), and showing the whole chapter.
- [ ] The three working folders `Entries_txt_fr_bad/`, `json_output_fr_bad/` and
      `json_output.fr/` look like leftovers: confirm with Nathan before removing.
