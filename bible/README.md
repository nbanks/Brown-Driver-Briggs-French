# Hebrew Bible text for the verse pane

When a reader clicks a Bible reference in an entry, a pane at the bottom of the window
shows the Hebrew text of that verse. It stays open, showing the same verse, until another
reference is clicked or the pane is closed (the × button or the Escape key).

- `bible.js` is the pane. Every page in `Entries/` and `Entries_fr/` loads it.
- `Gen.js`, `Exod.js` ... `Mal.js` hold the text of one book each. They are loaded only when
  a verse of that book is requested, and work from a local folder as well as from the website.
- A link such as `Entries/BDB6.html#v=Num.21.30` (or `#v=Num.21.30-32`) opens the pane on
  load, which makes a verse easy to point to.

## Source and licence

The text is from the [Open Scriptures Hebrew Bible](https://github.com/openscriptures/morphhb)
(OSHB), which is the Westminster Leningrad Codex (public domain) with the OSHB project's
corrections and markup, licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Built from morphhb commit
`db6c5c9b46b8f39346f10915ddb1a70dcd429901`. The pane shows this credit.

Changes made to the text: cantillation accents, meteg, rafe and paseq are removed; holam haser
and qamats qatan are written as the ordinary holam and qamats; where the written (ketiv) and
read (qere) forms differ, the qere follows the ketiv in square brackets. Verse numbers are those
of the Hebrew Bible. BDB cites the Hebrew numbering (references to Psalms, Joel, Malachi and
the other books with different English numbering find their cited words in the verse the lexicon
names about as often as references to other books do), so no conversion is applied.

## Rebuilding

```bash
git clone --depth 1 https://github.com/openscriptures/morphhb.git
python3 scripts/build_bible_data.py morphhb/wlc
```

## What the pane does with a reference it cannot show

- A book that is not in the Hebrew Bible (Tobit, the New Testament...): it says so.
- A verse that does not exist in the Hebrew text: it says so and that the lexicon's reference
  may be wrong. Several such references are listed in `doc/reference-check.md`.
- The entry's own word is highlighted in the verse, whatever its inflection. Each word in the data
  carries the Strong's number of its OSHB lemma; the pane marks the words whose number is one of
  those in the entry's title line (the `sn('H…')` links). If the verse has no such word, or the
  entry has no number, it falls back to matching the word cited before the reference (or the
  headword) on its consonants. In a sample of 40,000 references, 94% of the verses contain a word
  of the entry's lemma. Treat the highlight as a guide.
- The pane belongs to the entry on which it was opened: it does not carry over to another entry.
