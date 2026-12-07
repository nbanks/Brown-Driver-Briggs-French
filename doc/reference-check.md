# Scripture references that name a verse that does not exist

Found on 2026-12-06 by checking all 138,454 `<ref>` elements in `Entries/` against
the verse list of the Open Scriptures Hebrew Bible (WLC): 1,089 name a verse
that is not there. Many of these are not errors in the data (Ben Sira is cited
under "Eccl", and a few books are numbered differently in English and Hebrew
Bibles), so they need sorting by hand.

27 of them are in chapter 1, which is the signature of a book abbreviation read
wrongly: the verse number is usually right, and the book (sometimes the chapter)
is wrong. Seven entries in this group were really line numbers of the Mesha
Inscription and have been fixed (unfoldingWord#6, BDB3494, 3599, 3774, 3804,
6679, 7434, 7656, then 4056, 4669, 7678). The 25 below have **not** been changed.

Why they are not fixed yet: a wrongly read book can leave the neighbouring
references looking valid (an "Exod 4:2" that is really "Num 4:2" exists), so
fixing only the impossible one can make a list less obviously wrong without making
it right. Each needs the printed page.

Note on `BDB.pdf`: it is a typeset rendering of a digital text, not a photograph of
the 1906 pages. It often prints the correct reading (for example "l" for line) but
sometimes carries the same error as the data (BDB3599, BDB2752), so it is a good
witness, not the final one.

"Candidate" is a verse that exists, has the same verse number, and contains a word
quoted next to the reference.

| Entry | Data now | Candidate | Evidence |
|---|---|---|---|
| BDB511 | Deut 1:52 b | 1Kgs 1:52 | BDB.pdf prints "Dt 19:8 f. 1 K 1:52 b" (the data lost "Dt 19:8 f.") |
| BDB3995 | Gen 1:39 | 1Sam 14:39 | BDB.pdf prints "1 S 14:39"; the verse contains כי מות |
| BDB9220 | Jer 1:27 | Judg 1:27 | BDB.pdf prints "Ju 1:27" (Taanach, Manasseh) |
| BDB5112 | 2Sam 1:37 | 1Kgs 2:37 | verse contains קדרון |
| BDB3755 | Amos 1:37 | 1Kgs 8:37 | verse contains שדפון (mildew) |
| BDB6904 | Jer 1:27 | 2Sam 7:27 | "= 1Chr 17:24" is its parallel; BDB.pdf prints "1 S 7:27" |
| BDB3717 | 1Sam 1:38 | Gen 42:38 | verse contains ירד |
| BDB5385 | Exod 1:49 | Num 1:49 | census passage; the following "Exod 4:2" is probably Num 4:2 too |
| BDB522 | Exod 1:31 | 1Kgs 7:31 | cubit-and-a-half measurements; the next "1Kgs 17:32" is probably 7:32 |
| BDB601 | 1Sam 1:31 | Prov 11:31? | only a weak match (גבה); the list is 1Sam references, so check |
| BDB877 | 2Kgs 1:28 | Amos 5:5? | BDB.pdf prints "12:2 ; 23:8 Am 5:5" at this spot |
| BDB627 | Hab 1:25 | not found | the nearby Hebrew gives no clear match |
| BDB1237 | Ezek 1:33 | not found | |
| BDB1744 | Josh 1:41 | not found | |
| BDB2752 | Judg 1:37 | Judg 1:31? | BDB.pdf also prints 1:37; Judges 1 has 36 verses |
| BDB3423 | 1Sam 1:39 | 1Kgs 2:39? | no Hebrew nearby |
| BDB3494 | Mal 1:17 | Mal 3:17? | לים (day); weak |
| BDB4076 | Ps 1:8 | not found | |
| BDB4127 | Neh 1:54 | 1 Macc 1:54 | the entry says "I Makk", which is not in the Hebrew Bible |
| BDB4305 | Joel 1:35 | Gen 30:35? | the passage is about speckled goats, Gen 30:35 |
| BDB4391 | Judg 1:52 | not found | |
| BDB5894 | Nah 1:16 | Jer 49:16? | locusts, eagle; weak |
| BDB7525 | Isa 1:40 | not found | |
| BDB7668 | Dan 1:26, 1:27 | not found | the printed "1:5, 13" before them are real |
| BDB7718 | Hag 1:18 | Hag 2:18? | the list is of days of the month; check |
