# Brown-Driver-Briggs Hebrew and English Lexicon, in French

*Lexique hébreu-anglais de Brown, Driver et Briggs, traduit en français.*

The Brown-Driver-Briggs lexicon (BDB, 1906) is the standard reference
dictionary of Biblical Hebrew and Aramaic. This project provides all of its
roughly 10,000 entries in a structured, searchable form and **translates the
English definitions into modern, clear French**, while leaving every Hebrew and
Aramaic headword, citation and morphological notation untouched.

**Browse it online:** <https://nbanks.github.io/Brown-Driver-Briggs-French/>

*En bref : les définitions anglaises victoriennes du BDB sont rendues en
français moderne ; tout le texte hébreu et araméen est conservé tel quel. Les
données sont libres de droits d'usage (CC BY 4.0), y compris pour un usage
commercial ; les scripts sont sous licence MIT.*

## Status

Work in progress. The French was produced with large language models under
human direction and checked automatically, so it can still contain mistakes.
For scholarly citation, check it against the English original. Known problems
are listed in `errata.txt`, and the current task list is in `doc/todo.md`.

## What is in the repository

**The lexicon**

| Folder / file | Contents |
|---|---|
| `Entries/` | The English entries, one HTML file per entry. |
| `json_output/` | The English entries as structured JSON (senses, stems, glosses). |
| `Entries_fr/` | **The French entries**, one HTML file per entry. |
| `json_output_fr/` | **The French entries** as structured JSON. |
| `Placeholders/`, `placeholders.csv` | Images of the ancient scripts other than Hebrew and Aramaic. They are not yet transcribed into Unicode. |
| `bdbToStrongsMapping.csv` | Mapping from BDB entry numbers to Strong's numbers. |
| `BDB.pdf` | Scan of the printed lexicon, for checking. |
| `bible/` | The Hebrew text of the Bible and the pane that shows a verse when a reference is clicked (see `bible/README.md`). |
| `site/`, `index.html` | The generated website, published on GitHub Pages. `site/entry-nav.js` and `site/nav-data.js` give each entry its navigation bar (previous and next entry, Home, letter list, search, other language; left and right arrow keys). |
| `site/roots-fr.js`, `site/roots-en.js` | The root families behind the "Same root" strip on each Hebrew entry (none for Aramaic) (built by `scripts/build_root_families.py`; how the families are decided and checked is in its header, and every correction is logged in `doc/root-families-moves.csv`). |
| `theme.css` | The colours of the whole site (entries and index pages), with the dark-mode variants. |

**Working files** (kept for transparency; most people can ignore them)

`Entries_txt/`, `Entries_txt_fr/` (plain-text versions used during
translation), `Entries_notes/`, `Entries_old_notes/`, `json_output_notes/`
(review notes), `Entries_qwen3_fr/`, `Entries_txt_fr_bad/`,
`json_output_fr_bad/`, `json_output.fr/` (rejected or experimental output),
and the `llm_verify_*` files (results of the automatic checks).

**Software**

`scripts/` holds the tools that split entries, validate the HTML and JSON,
check that the Hebrew text was preserved, run the automatic verification, and
generate the website (`generate_index.py` for the index pages, `build_nav_data.py` for the entry navigation, `build_bible_data.py` for the Hebrew verses; the index pages also list the unnumbered cross-references, read by `cross_references.py`). `test/` holds their tests. To run them:

```bash
pip install -r requirements.txt
python3 test/run_tests.py        # the suites that need no language model
pytest test                      # the unit tests (some need the full data folders)
```

`AGENTS.md` (also read as `CLAUDE.md` and `GEMINI.md`) is the detailed
translation guide: rules, examples and workflow. It is written in French.

## How the French was made

Each entry was split into pieces, translated into French by an LLM following
the rules in `AGENTS.md`, reassembled, and then checked: the HTML structure
must match the English, the Hebrew and Aramaic text must be unchanged, and a
second (local) model flags suspect passages, which are then reviewed.

## Using the data

You may use it freely, commercially or not, as long as you credit the project
and link to this repository. See [LICENSE.md](LICENSE.md).

## Sources and credits

- **Brown, Driver and Briggs**, *A Hebrew and English Lexicon of the Old
  Testament* (1906), public domain.
- **Eliran Wong**, [unabridged-BDB-Hebrew-lexicon](https://github.com/eliranwong/unabridged-BDB-Hebrew-lexicon):
  the digital text this project started from, released as public domain. His
  source was Tim Morton (Bible Analyzer), with supplementary data from John
  Isett (BibleHub).
- **Open Scriptures Hebrew Bible** ([morphhb](https://github.com/openscriptures/morphhb)): the
  Hebrew text shown when a reference is clicked, CC BY 4.0 (the Westminster Leningrad Codex
  itself is public domain).
- **Strong's Hebrew Dictionary**, as edited in the [OSHB HebrewLexicon](https://github.com/openscriptures/HebrewLexicon)
  (public domain text, CC BY 4.0 edition): its "from …" derivations are used to check the root families.
- **Stephen Ku**, who with Eliran Wong created and maintained the dataset this project started from.
- **[unfoldingWord/Brown-Driver-Briggs-Enhanced](https://github.com/unfoldingWord/Brown-Driver-Briggs-Enhanced)**
  (Joel Ruark, J. de Joode): the sense and stem markup that this repository is
  forked from, offered under a CC BY licence.
- **Nathan Banks** and contributors: the French translation, verification
  tools and website.

## Contributing and maintenance

Corrections and suggestions are welcome through pull requests. This
repository is now overseen by Jacques Boulet. Please read the
[Code of Conduct](Code%20of%20Conduct.md) first.
