# Fields in the JSON data that need fixing

Found 2026-12-07 while working on the search pages. The entry pages (HTML) are right in
all these cases; the errors are in the structured JSON (`json_output/`,
`json_output_fr/`), which the search pages, the navigation and the root strip read.

## 1. A category that swallowed the entry

| Entry | Word | Files | Problem |
|---|---|---|---|
| BDB2204 | הֵן | `json_output/`, `json_output_fr/` | `pos` holds about 2,000 characters: the category and then much of the article. It should be only "adverb or interjection" / "adverbe ou interjection"; the rest belongs in the description and senses. |

All `pos` and `primary` fields of both languages were checked for over-long values and
for text that belongs elsewhere (Hebrew, references, "see"). BDB2204 is the only case.
The other categories longer than 40 characters are genuine (for example "proper name,
masculine, feminine [also of a people]") and are only shortened in the lists.

## 2. French JSON file empty, although the English one has content

| Entry | Word | English category |
|---|---|---|
| BDB897 | בָּבָה | noun feminine |
| BDB1542 | מָגוֺג | proper name [of a territory] |
| BDB2982 | חָסַן | verb |
| BDB5311 | נָפַשׁ | verb |
| BDB8168 | שִׂדִּים | noun [masculine] plural |

(711 other French JSON files are empty because the English entry has no category, gloss
or senses either.)

## 3. No usable headword

The index generator now reads these from the HTML, so the lists are right, but the JSON
is still wrong.

- BDB9264, 9358, 9395, 9422, 9463, 9501, 9553, 9566, 9603, 9631, 9647, 9683, 9729,
  9745, 9806, 9832, 9846, 9876, 9911, 9922, 9994: the first entry of each Aramaic
  letter. The file starts with the big letter, and `head_word` is empty.
- BDB9264 also holds, in one file, the introduction to the Aramaic section, the
  cross-reference אָב and the entry אֵב "fruit". It may need splitting.
- BDB3475, BDB3489: `head_word` is only the geresh (׳) that stands for the divine-name
  element; the element itself (יְהוֺ, יו) is left out.
