# Fields in the JSON data that need fixing

Found 2026-12-07 while working on the search pages, and **repaired the same day** except
where marked "open". The entry pages (HTML) were right in all these cases; the errors were
in the structured JSON (`json_output/`, `json_output_fr/`), which the search pages, the
navigation and the root strip read. Repairs move text within the JSON or copy it from the
entry's own page.

## Decided: BDB9264 stays whole

BDB9264 holds the introduction to the Aramaic section, the cross-reference אָב and the
entry אֵב "fruit". It is not split (decision of 2026-12-08): unnumbered headings and
cross-references sit inside neighbouring entries throughout the data. The page now sets
the introduction off as a preface (`BDB9264.html#intro`, linked from the home page).
BDB1 was missing the large א that the printed page 1 has; it was added.

## 1. A category that swallowed the entry

| Entry | Word | Files | Problem |
|---|---|---|---|
| BDB2204 | הֵן | `json_output/`, `json_output_fr/` | `pos` holds about 2,000 characters: the category and then much of the article. **Repaired:** the category is now "adverb or interjection" / "adverbe ou interjection" and the rest of the text is in `description` (the `senses` list stays empty). |

All `pos` and `primary` fields of both languages were checked for over-long values and
for text that belongs elsewhere (Hebrew, references, "see"). BDB2204 is the only case.
The other categories longer than 40 characters are genuine (for example "proper name,
masculine, feminine [also of a people]") and are only shortened in the lists.

## 2. French JSON file empty, although the English one has content (repaired)

| Entry | Word | English category |
|---|---|---|
| BDB897 | בָּבָה | noun feminine |
| BDB1542 | מָגוֺג | proper name [of a territory] |
| BDB2982 | חָסַן | verb |
| BDB5311 | נָפַשׁ | verb |
| BDB8168 | שִׂדִּים | noun [masculine] plural |

(693 French JSON files remain empty because the English entry has no category, gloss
or senses either.)

## 3. No usable headword (repaired)

`head_word`, and the category and gloss where the entry page has them, were filled from
the HTML, in both languages.

- BDB9264, 9358, 9395, 9422, 9463, 9501, 9553, 9566, 9603, 9631, 9647, 9683, 9729,
  9745, 9806, 9832, 9846, 9876, 9911, 9922, 9994: the first entry of each Aramaic
  letter. The file starts with the big letter, and `head_word` is empty.
- BDB3475, BDB3489: `head_word` is only the geresh (׳) that stands for the divine-name
  element; the element itself (יְהוֺ, יו) is left out.
