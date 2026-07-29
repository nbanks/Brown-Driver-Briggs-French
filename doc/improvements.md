# Pistes d'amélioration du lexique français

Rédigé le 2026-07-05 après un état des lieux du corpus. Le pipeline principal
est terminé (10 022 entrées dans `Entries_txt_fr/`, `Entries_fr/` et
`json_output_fr/` ; `validate_html.py` : 0 problème structurel). Ce document
liste les améliorations restantes, par ordre de priorité, avec un flux de
travail utilisable par des agents LLM (Claude Opus, etc.).

## 1. Traduire les gloses latines (`scripts/find_latin.py`) — ✅ FAIT 2026-07-29

**Réalisé le 2026-07-29** (avec le §8 allemand) : ~340 entrées corrigées par
10 agents Opus, journal dans `errata-N.txt`, sortie en `staging_latin/`
(en attente de copie par Nathan — voir `doc/todo.md`). Précision apportée à
la politique : les leçons des versions anciennes (ᵑ9) restent en latin,
comme les leçons grecques (ᵐ5) — seules les gloses et la prose sont
traduites. Le mode précis de `find_latin.py` passe de 89 lignes à 15,
toutes des conservations volontaires.

**Problème.** Le BDB cite les lexiques des langues apparentées dans leur
langue de rédaction : les gloses arabes de Freytag, syriaques de Castell,
etc. sont en **latin** (p. ex. « efferbuit et commotus fuit (sanguis) »,
« puteus cujus aqua haurienti propinqua »). L'original anglais les laissait
telles quelles ; la passe de traduction les a correctement préservées, mais
un lecteur francophone moderne ne lit pas le latin.

**Portée et détection.** Deux modes dans `scripts/find_latin.py` :

```
python3 scripts/find_latin.py            # mode précis : ~90 lignes / 85 fichiers
python3 scripts/find_latin.py --recall   # mode exhaustif : ~2 175 lignes / 1 469 fichiers
python3 scripts/find_latin.py --count    # totaux seuls
python3 scripts/find_latin.py 3          # entrées finissant par 3
```

Le mode précis (liste de mots + morphologie latine) n'a pas de faux
positifs mais n'est **pas exhaustif**. Le mode `--recall` exploite le fait
que le latin a survécu tel quel à la traduction : tout token minuscule
ASCII présent à l'identique dans `Entries_txt/` ET `Entries_txt_fr/` de la
même entrée, et rejeté par le dictionnaire français d'aspell, est signalé
(en union avec le mode précis, qui rattrape les homographes latin-français
comme « fuit »). Le seul latin qui échappe aux deux filets est un mot
latin qui est AUSSI un mot français valide — donc lisible par le lecteur.
C'est ce mode qu'il faut utiliser pour la passe Opus : les faux positifs
(translittérations assyriennes comme *abu*, noms propres rares, lacunes
du vieux dictionnaire aspell-fr) sont triviaux à écarter pour un LLM.
Bonus : ce mode détecte aussi l'anglais oublié (p. ex. « makes » dans
BDB19) et les noms botaniques latins (*capparis spinosa*, BDB14).

Optionnel : installer `hunspell-la` (AUR — il n'existe pas d'aspell-la)
fait marquer d'un `*` les tokens confirmés par le dictionnaire latin —
pure aide au tri, le rappel n'en dépend pas (`aspell-fr` et le binaire
`hunspell` sont déjà installés).

**Format retenu (décision de Nathan, 2026-07-05) : remplacer carrément** le
latin par sa traduction française — pas de conservation de la citation :

```
Avant : [placeholder530: Placeholders/530.gif], efferbuit et commotus fuit (sanguis),
Après : [placeholder530: Placeholders/530.gif], (le sang) entra en ébullition et s'agita,
```

La passe est destinée à Claude Opus : la sortie de `find_latin.py` fournit
directement la liste fichier:ligne à traiter (~85 fichiers).

**Flux de travail par entrée** (mêmes règles que la revue d'erreurs) :

1. `find_latin.py` donne le fichier et la ligne.
2. Lire le contexte dans `Entries_txt_fr/BDBnnn.txt` ; vérifier dans
   `Entries_txt/BDBnnn.txt` que le latin vient bien de l'original.
3. Traduire le latin (attention : latin de lexicographe du XIXe, souvent
   elliptique ; « sc. » = scilicet, « i.q. » = idem quod).
4. Corriger **les deux fichiers** : `Entries_txt_fr/BDBnnn.txt` puis le
   passage correspondant dans `Entries_fr/BDBnnn.html` (texte visible
   seulement, balises intactes). Attention : `Entries_fr/` appartient à
   nathan ; utiliser un répertoire de sortie intermédiaire si l'écriture
   directe échoue (voir la note mémoire sur les permissions).
5. Consigner dans `errata-N.txt` : `BDBnnn latin  glose latine traduite`.

**Ne pas toucher :** les abréviations latines standard de la lexicographie
française (`id.`, `q.v.`, `l.c.`, `sic`, `ibid.`) — 1 800+ occurrences,
toutes correctes ; et les locutions passées en français (`a fortiori`,
`passim`).

## 2. Finir la revue des entrées signalées (126 restantes)

`python3 scripts/review_errors.py 0 1 2 3 4 5 6 7 8 9 --count` →
372/498 revues. Suivre le flux de travail « Revue des erreurs » d'AGENTS.md
pour les 126 restantes (une note par entrée dans `Entries_notes/`).

## 3. Reprendre les 22 verdicts UNKNOWN de llm_verify

`llm_verify_txt_results.txt` contient 22 lignes `UNKNOWN(Analyse…)`
(réponse LLM mal formée). Relancer `llm_verify.py --mode txt` sur ces
entrées, ou les revoir à la main comme en §2.

## 4. Vérification sémantique du HTML (`llm_verify.py --mode html`)

`validate_html.py` garantit la **structure** (balises, hébreu, refs) mais pas
le **sens**. La passe `--mode html` de llm_verify (prompt :
`scripts/llm_verify_html.md`) n'a pas encore tourné sur le corpus. Nécessite
le serveur llama.cpp (Qwen 3.5, quantization Q4 — voir
`doc/quantization-comparison.md` : Q2 ajoute du bruit).

## 5. Cohérence json_output_fr ↔ Entries_txt_fr

Les gloses JSON et les textes ont été traduits par des passes indépendantes :
la même glose anglaise peut avoir deux rendus français (p. ex. « mourn » →
« pleurer, porter le deuil » dans le JSON mais « être en deuil » dans le
txt). Si le site affiche les deux, l'incohérence se voit. Idée : un script
qui, pour chaque entrée, vérifie que `primary` du JSON français apparaît
(mot à mot ou approximativement) dans le txt_fr, et signale les divergences
pour arbitrage par LLM. À écrire seulement si le site combine les deux
sources.

## 6. Améliorations du site (`scripts/generate_index.py`, `scripts/serve/`)

- **Index inverse français → hébreu** : chercher « épée » et trouver חֶרֶב.
  Les gloses `primary` de `json_output_fr/` suffisent pour le construire.
- **Page de légende** : les sigles des versions anciennes (ᵐ5 = Septante,
  ᵑ9 = Vulgate, etc.), les ~337 codes savants (Dl = Delitzsch, …) et les
  abréviations françaises (ss., c.-à-d., q.v.). Les codes sont dans les
  balises `<lookup>` ; une table code → nom complet rendrait le lexique
  utilisable sans le BDB papier.
- **Attribut alt des placeholders** : `placeholders.csv` donne la langue de
  chaque GIF ; `embed_placeholder_images.py` pourrait émettre
  `alt="arabe"` etc. (accessibilité + infobulle).

## 7. Transcrire les images Placeholders/ en Unicode (vision LLM)

**Problème.** Les ~6 200 GIF de `Placeholders/` contiennent les mots
apparentés en écritures que l'extraction d'origine n'a pas su encoder.
Répartition (`placeholders.csv`, colonne LanguageGuess) : 2 111 arabe,
629 syriaque, 568 éthiopien, 277 araméen, ~2 545 sans étiquette, plus
quelques samaritain/persan/mandéen. L'OCR classique (Tesseract…) échoue
sur ces bitmaps minuscules (typographie du XIXe, texte vocalisé, syriaque
serto quasi non supporté). **Un LLM à vision y arrive** — preuve de concept
du 2026-07-05, 3/3 lectures correctes vérifiées par le contexte :

| GIF | Langue | Transcription | Vérification |
|---|---|---|---|
| `1.gif` | arabe | أَبٌّ | cognat connu de אֵב « herbage » (BDB3) |
| `3.gif` | syriaque | ܐܰܒܕܳܢܳܐ | = ʾabdānā « destruction » (BDB10) |
| `5.gif` | éthiopien | አበየ፡ | = ʾabaya, glose « refuse » (BDB12) |

**Prétraitement indispensable pour le syriaque** (illisible à taille
native, 53×27 px) :

```
magick Placeholders/N.gif -filter Lanczos -resize 600% -unsharp 0x1 N.png
```

**Trois leviers qui rendent la tâche fiable** (à mettre dans le prompt) :

1. **La langue** : colonne LanguageGuess de `placeholders.csv` (les 2 545
   sans étiquette : demander au modèle d'identifier l'écriture d'abord).
2. **Le contexte** : la colonne `concordance` du CSV donne le texte
   environnant ; la glose (souvent latine ou anglaise) du mot est
   généralement juste à côté du placeholder.
3. **La racine attendue** : le mot cité est presque toujours un cognat du
   mot-vedette hébreu — le squelette consonantique est donc prédictible
   par les correspondances régulières (ex. hébreu דלף → arabe دلف). Un
   vérificateur peut rejeter toute transcription dont la racine ne
   correspond pas.

**Vérification en aval** (réutiliser le schéma Q4/Q2 du projet, voir
`doc/quantization-comparison.md`) :

- Double transcription par deux modèles indépendants (p. ex. Claude +
  Qwen3-VL local) ; accord → accepté, désaccord → revue manuelle.
- Re-rendu : composer la transcription Unicode avec une fonte adaptée
  (Scheherazade/Amiri pour l'arabe, Serto Jerusalem pour le syriaque,
  Abyssinica SIL pour l'éthiopien) et faire comparer image originale et
  rendu par une passe vision.

**Sortie proposée :** `placeholders_unicode.csv` — colonnes
`placeholder, language, unicode, confidence, model`. Ne PAS toucher aux
balises `<placeholder* />` des fichiers HTML/txt : l'intégration se fait
côté site (p. ex. `embed_placeholder_images.py` qui émettrait le texte
Unicode avec le GIF en `title`/fallback), ce qui reste réversible tant
que la qualité n'est pas prouvée sur tout le corpus.

**Volume :** ~6 200 images ; trivial pour une API vision en lot, ou
gratuit en local si Qwen3-VL est disponible.

## 8. Citations allemandes (facultatif, faible priorité) — ✅ FAIT 2026-07-29

**Réalisé le 2026-07-29** avec le §1 : la prose allemande est traduite, les
titres d'ouvrages et les mots cités comme comparanda restent en allemand.
Détail dans les `errata-N.txt`.

`python3 scripts/find_latin.py --german` signale ~60 fichiers contenant des
mots allemands. La plupart sont des **titres d'ouvrages** (à laisser tels
quels, comme les noms de savants) ; quelques gloses en prose pourraient
mériter une traduction entre guillemets, comme le latin du §1. À trier à la
main — le drapeau `--german` est une aide de tri, pas un verdict.
