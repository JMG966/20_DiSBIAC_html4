# Le Processus DiSBIAC — Pipeline complet

## Vue d'ensemble

```
ODT source
 │
 ├─ 01_00_flatten_html.py       →  _pandoc_flattened.html
 ├─ 02_00_normalize_structure.py →  _normalized.html
 ├─ 03_00_postprocess.py        →  _03h.html
 ├─ 04_00_tag.py                →  _04.html        (29 989 entrées balisées)
 │
 │  [Cascade CSV — classification des lexical_entry_header]
 │
 ├─ 04_01_sqrt_header.py        →  04_01_racine_explicite.csv         (9 814)
 ├─ 04_02_emprunts.py           →  04_02_emprunts.csv                   (750)
 ├─ 04_03a_sqrt_body.py         →  04_03a_racine_corps_renvoi.csv       (426)
 │                                 04_03a_racine_corps_directe.csv      (312)
 │   └─ 04_03a_corresp.py       →  orchestrateur
 │       ├─ 04_03aa.py          →  04_03aa_renvoi_schemas.csv (350) + 04_03aa_renvoi_manuel.csv (2)
 │       └─ 04_03ab.py          →  04_03ab_renvoi_quadri.csv  (55)
 │                                 04_03a_racine_corps_renvoi.csv (résiduel: 19)
 ├─ 04_03b_renvois_nosqrt.py    →  04_03b_renvois_sans_racine.csv     (3 655)
 ├─ 04_04_tri_nosqrt.py         →  04_04_triliteres.csv             (10 671)
 ├─ 04_05_corresp.py            →  orchestrateur
 │   ├─ 04_05a.py               →  04_05a_schemas.csv (1 681) + 04_05a_manuel.csv (107)  [trilitères]
 │   ├─ 04_05b.py               →  04_05b_quadriliteres.csv (1 958)  [quadrilitères]
 │   └─ 04_05c.py               →  [à venir — mono- et bilitères]
 │                                 residuel.csv                       (615)
 │                                                                ──────────
 │                                 TOTAL                          29 989 ✓
 │
 ├─ 05_00_nav.py                →  _05.html       (+ panneau de navigation)
 ├─ 07_diag_correspondances.py  →  travail/diag_correspondances.html
 ├─ 08_filter_pipeline.py       →  filtre par lettre radicale (08a/b/c)
 ├─ 09_extract_renvois.py       →  les_refs/renvois.json
 └─ 10_merge.py                 →  docs/10_DiSBIAC_merged.html
```

L'orchestrateur `00_pipeline.py` enchaîne les phases 01_00 → 02_00 → 03_00 → 04_00_tag → 05_00_nav → 06.
Les scripts de classification `04_0x_` et `07–10` s'exécutent séparément.

---

## Phase A — Aplatissement ODT → HTML

### `01_00_flatten_html.py`  →  `_pandoc_flattened.html`

**Pré-traitements sur l'ODT** (décompressé comme ZIP/XML, avant appel à Pandoc) :

| # | Opération |
|---|---|
| 1 | Normalisation des espaces Unicode (U+00A0, U+202F, U+2009… → U+0020 ; caractères de largeur nulle supprimés) dans tous les nœuds texte XML |
| 2 | Résolution de l'héritage gras ODT : quand un style de paragraphe porte `fo:font-weight="bold"`, Pandoc n'émet pas de `<strong>` pour les nœuds texte nus ; ce traitement rend ce gras explicite dans l'XML avant que Pandoc ne lise le fichier |

→ Appel **Pandoc** ODT → HTML

**Post-traitement sur le HTML Pandoc** :

| # | Opération |
|---|---|
| 3 | Espacement inline : ajoute un espace entre un séparateur (–, —, -, ,, ;…) et une balise inline ouvrante directement collée |

---

## Phase B — Normalisation structurelle

### `02_00_normalize_structure.py`  →  `_normalized.html`

Orchestre 5 sous-modules sur un seul objet BeautifulSoup (un seul parse, un seul write) :

| Sous-module | Opération |
|---|---|
| `02_01_flatten_nested_strong` | Dissout les `<strong>` imbriqués dans `<strong>` (artefact Pandoc) ; normalise les espaces internes |
| `02_02_absorb_leading` | Absorbe dans le premier `<strong>` le texte nu de tête contenant de l'arabe (U+0600–U+06FF) ou le signe √ (U+221A) |
| `02_03_wrap_bare_arabic` | Enveloppe dans `<strong>` l'arabe nu restant mid-paragraphe |
| `02_04_merge_strongs` | Fusionne les `<strong>` adjacents appartenant au même groupe typographique |
| `02_05_absorb_sup` | Absorbe les `<sup><strong>…</strong></sup>` dans le `<strong>` principal |

Ordre obligatoire : 02b doit précéder 02c (texte brut initial traité avant enveloppement partiel).

---

## Phase C — Post-traitement des caractères

### `03_00_postprocess.py`  →  `_03h.html`

Orchestre 8 sous-modules sur un seul objet BeautifulSoup :

#### `03_01_restructure_blocks` — Restructuration des blocs

Deux opérations indépendantes :

- **`<blockquote>` → `<em>`** : Pandoc convertit les paragraphes en retrait de l'ODT (style « Corps de texte en retrait ») en `<blockquote>`. Ce module les renomme en `<em>` pour conserver le sens « citation/commentaire » sans la sémantique HTML de blockquote.
- **`<ul><li>Séquence…` → `<p><strong>…</strong></p>`** : Les titres de séquence dans l'ODT sont parfois des listes à puces. Si tous les `<li>` d'un `<ul>` commencent par le mot « Séquence », chaque `<li>` est remplacé par un `<p><strong>…</strong></p>` et le `<ul>` est supprimé. Les listes non-séquence (introduction) sont conservées intactes.

#### `03_02_normalize_strong_chars` — Normalisation Unicode dans `<strong>`

Appliqué à tous les nœuds texte descendants de `<strong>` :

1. **NFC** : recomposition Unicode canonique — assure que les lettres avec diacritiques sont stockées sous forme composée (ex : é = U+00E9 plutôt que e + U+0301). Élimine les artefacts de copier-coller entre systèmes.
2. **U+201B ‛ → ʿ (U+02BF)** : le guillemet-virgule inversé (souvent saisi en lieu d'ayin par erreur typographique) est remplacé par le signe DIN ayin ʿ.
3. **U+2019 ' → ʾ (U+02BE)** : l'apostrophe droite typographique (guillemet fermant) est remplacée par le signe DIN hamza ʾ. Cette substitution est fiable car dans le contexte des `<strong>`, ce caractère est toujours du hamza.

*Non modifiés ici (signalés en CSV)* : U+0027 ' (apostrophe ASCII) et U+2018 ' (guillemet ouvrant) — ces cas restent ambigus et sont traités par `03c`.

#### `03_03_normalize_residual_hamza` — Hamzas résiduels dans `<strong>`

Traite U+0027 ' et U+2018 ' restés dans `<strong>` après `03b`, selon une cascade de 4 méthodes :

1. **Titres « Séquence »** : le contexte confirme que c'est un hamza → remplacement direct par ʾ.
2. **`<strong>` avec arabe, hamza confirmé** : si le nombre de hamzas dans la partie arabe est ≥ nombre de caractères ambigus dans la translit → remplacement systématique.
3. **Alignement lettre-à-lettre** : chaque consonne arabe est appariée à sa translittération correspondante ; hamza arabe (ء أ إ ئ ؤ) → ʾ, ayin (ع) → ʿ. Cette méthode résout les cas ambigus sans accès au dictionnaire.
4. **`<strong>` sans arabe** (hors Séquence) : remplacement systématique → ʾ.

Si aucune méthode ne résout → cas signalé dans le CSV, fichier inchangé.

#### `03_04_normalize_alif_initial` — Alif et hamza initial

Cinq règles (R1–R5), appliquées dans l'ordre :

- **R2 (globale)** : اَ (alif + fatha, U+0627 + U+064E) → ا (alif simple). La fatha sur un alif ordinaire est une erreur orthographique systématique dans le fichier source.
- **R3** : اِ initial (alif + kasra, *pas* إ qui est alif-hamza-below) dans un mot arabe → la translittération commence par ʾi ; le ʾ est supprimé → i ou ī. L'alif porte ici une kasra de construction, pas un hamza.
- **R4** (sous-cas de R3) : اِي initial (alif + kasra + ya) → ʾī → ī.
- **R5** : اُو initial (alif + damma + waw) → ʾū → ū.
- **R1 (principe)** : en cas de désaccord sur le hamza initial entre arabe et translit, c'est l'arabe qui fait autorité.

R2 est appliquée à tous les nœuds texte du document. R3–R5 uniquement dans les `<strong>`.

#### `03_05_normalize_translit_chars` — Caractères de translittération mal saisis

Dans les `<strong>`, 6 substitutions de caractères saisis par erreur (confusion de clavier ou de police) :

| Saisi | Correct | Lettre arabe |
|---|---|---|
| ğ U+011F (g turc) | ǧ U+01E7 (g-caron DIN) | ج |
| ḡ U+1E21 (g macron) | ġ U+0121 (g-point) | غ |
| ḑ U+1E11 (d cédille) | ḍ U+1E0D (d-point souscrit) | ض |
| ẖ U+1E96 (h ligne souscrite) | ḫ U+1E2B (h-x souscrit) | خ |
| ʽ U+02BD (virgule inversée) | ʿ U+02BF (ayin DIN) | ع |
| ᾽ U+1FBD (koronis grec) | ʾ U+02BE (hamza DIN) | hamza |

#### `03_06_normalize_apostrophes_outside` — Apostrophes hors `<strong>`

Dans le texte français hors `<strong>`, toutes les formes d'apostrophe sont ramenées à U+2019 ' (RIGHT SINGLE QUOTATION MARK, apostrophe typographique française) :

| Source | Description |
|---|---|
| U+0027 ' | apostrophe ASCII (saisie clavier standard) |
| U+2018 ' | guillemet ouvrant (copier-coller Word) |
| U+02BC ʼ | modificateur lettre apostrophe |
| U+02BE ʾ | hamza DIN égaré hors `<strong>` |
| U+02BF ʿ | ayin DIN égaré hors `<strong>` |

#### `03_07_fix_tanwin_spacing` — Tanwīn espacé

Le tanwīn (nunation) désigne la voyelle casuelle courte finale doublée d'un « n » dans certaines formes de l'arabe classique (ex. : كِتَابٌ *kitābun*, نَهْرًا *nahran*). Il existe deux façons dont il apparaît dans le fichier source :

- **`<sup>an</sup>` ou `<sup>in</sup>`** dans le `<strong>` : notation structurée utilisée par l'auteur pour le tanwīn comme marque de cas. Elle est détectée et enregistrée dans la colonne `tanween` dès `04_01`, puis traitée par la règle 7 de `normalise_ar`. Ce module `03g` ne la touche pas.
- **Deux tokens espacés dans la translittération** : Pandoc a parfois transformé le tanwīn en deux mots séparés, ex. `bad i n` au lieu de `badin` ou `ṯat a n` au lieu de `ṯatan`. La regex `\b(a|i|u) (n)\b` fusionne ces deux tokens.

#### `03_08_cleanup_inline` — Nettoyage structural final

Trois opérations dans l'ordre :

1. **Fusion des `<em>` adjacents** : deux `<em>` consécutifs séparés par rien ou des espaces seuls sont fusionnés en un seul, avec insertion d'une espace à la jonction si nécessaire.
2. **Suppression des balises inline vides** (`<strong></strong>`, `<em></em>`) : remplacées par une espace si les voisins immédiats sont deux mots distincts (évite la soudure de tokens).
3. **Suppression des `<p>` doublons** : deux `<p>` consécutifs dont le texte normalisé est identique → le second est supprimé.

---

## Phase D — Balisage structurel

### `04_00_tag.py`  →  `_04.html`

Transforme le HTML linéaire en arborescence de `<div class="TYPE" id="…">`.

**Étapes internes :**

1. **Extraction des footnotes** : `<li id="fnN">` → dict `{fnN: texte_plain}` ; les `<a class="footnote-ref">` sont remplacés par des `<span class="fn-ref"><sup>N</sup><span class="fn-tip">…</span></span>` (tooltip CSS)

2. **`fix_lexical_entry_bold()`** : dans `_03h.html`, Pandoc a parfois omis d'envelopper dans `<strong>` la totalité du groupe arabe+translit en tête de `lexical_entry_header` (les styles ODT correspondants étaient fragmentés). Cette fonction reconstruit le `<strong>` attendu. Six cas traités :

   | Cas | Situation | Avant | Après |
   |---|---|---|---|
   | ARABIC_end | L'arabe est nu, la translit est déjà en `<strong>` | `أرم <strong>'arm</strong>…` | `<strong>أرم 'arm</strong>…` |
   | ROOT_√ | L'arabe + le symbole √ sont nus avant un `<strong>` translit | `قري √<strong>qry</strong>…` | `<strong>قري √qry</strong>…` |
   | HAMZA | L'arabe est suivi d'une apostrophe-hamza nue avant un `<strong>` | `أمت '<strong>amata</strong>` | `<strong>أمت 'amata</strong>` |
   | FULL_NO_STR | Tout le groupe est nu, aucun `<strong>` présent | `جنح √ǧnḥ – جناح ǧunāḥ…` | `<strong>جنح √ǧnḥ</strong>…` |
   | MULTI_PAIR | Plusieurs paires arabe+translit séparées par des virgules | `زرنيخ zarnīḫ, زرنيق zarnīq…` | `<strong>زرنيخ zarnīḫ, زرنيق zarnīq</strong>…` |
   | EM_wrap | L'arabe est dans un `<em>` suivi d'un `<strong>` translit | `<em>ياه</em><strong> yāh</strong>` | `<strong>ياه yāh</strong>` |

   La détection s'appuie sur deux regex : `_AR_WORD` (séquence de caractères U+0600–U+06FF) et `_PAIR_RE` (groupe arabe + séparateur optionnel √/' + translit latine). La fonction retourne `inner` inchangé si l'arabe est déjà dans un `<strong>`.

3. **`BlockCollector`** (sous-classe de `html.parser.HTMLParser`, sans BeautifulSoup) : premier parcours du document pour collecter, dans l'ordre d'apparition, tous les blocs `<p>`, `<table>`, `<section>` et `<ul>` de **premier niveau** (non imbriqués). Chaque bloc est stocké comme un triplet `(tag_name, attrs, inner_html)`. La balise `<em>` (ex-blockquote) est transparente : les `<p>` qu'elle contient remontent au premier niveau.

   Après collecte, chaque bloc est traité séquentiellement :
   - Les `<table>` sont réémis verbatim.
   - Les `<section>` (section de footnotes générée par Pandoc) sont **supprimées** : les notes ont été transformées en tooltips inline à l'étape précédente.
   - Les `<ul>` restants sont réémis verbatim.
   - Les `<p>` commençant par `>` (ex-sous-thèmes de sens en retrait) → `<p class="sens_desc list-continuation">`.
   - Tous les autres `<p>` passent dans `classify()` puis dans la machine d'ouverture/fermeture de `<div>`.

4. **`classify()`** : 29 regex dans `RULES`, testées **dans l'ordre** sur le texte brut du bloc (du plus spécifique au plus général). La première qui correspond détermine le type :

   | # | Regex (simplifiée) | Type retourné | Exemple |
   |---|---|---|---|
   | 1 | `^Fascicule` | `fascicule` | « Fascicule I » |
   | 2 | `^Séquences?\b` | `sequence` | « Séquence 23 » |
   | 3 | `^NB` / `^Note(s?)` / `^Remarque(s?)` | `nb_note_remarque` | « NB : … » |
   | 4 | `^Sens N.M.P` (3 niveaux) | `sub_sub_sens` | « Sens 1.2.3 » |
   | 5 | `^Sens N.M` (2 niveaux) | `sub_sens` | « Sens 1.2 » |
   | 6 | `^N.M.` (numérique seul, 2 niveaux) | `sub_sens` | « 1.2. … » |
   | 7 | `^Sens N :` | `sens` | « Sens 1 : » |
   | 8 | `^(I\|II\|III\|IV\|…\|X)\. ` (numération romaine + espace + non-vide) | `semantisme` | « III. Mouvement » |
   | 9 | `^Autres items` | `autres_items` | |
   | 10 | `^Noms-bases` | `noms_bases` | |
   | 11 | `^Formations? onomatop…` | `form_onomatop` | |
   | 12 | `^Interjections?` | `interjections` | |
   | 13 | `^Mots? isol…` | `mot_isole` | |
   | 14 | `^Termes? (scientifiques\|techniques?)` | `termes_scitech` | |
   | 15 | `^Termes? de (botanique\|agriculture\|zoologie\|élevage)` | `bota_zoo` | |
   | 16 | `^Termes? d'habillement` | `habil` | |
   | 17 | `^Autres termes` | `autres_termes` | |
   | 18 | `^Terminologie grammaticale` | `term_gram` | |
   | 19 | `^Emprunts` | `emprunts` | |
   | 20 | `^Renvois? (vers\|à).*séquence inv…` | `renvoi_seqinv` | « Renvois vers la séquence inverse » |
   | 21 | `^Renvois? (vers\|à)` | `renvoi_vers` | « Renvois vers séq. 45 » |
   | 22 | `^Renvois?` (sans « vers » ni « à ») | `renvois` | « Renvois : » |
   | 23 | `^Autres renvois` | `autres_renvois` | |
   | 24 | `^Inexpliqués` | `inexpliques` | |
   | 25 | `^Diverses sortes` | `diverses` | |
   | 26 | `^Le cas de` | `le_cas` | |
   | 27 | `^Mots compos…` | `mots_composes` | |
   | 28 | `^Formes? compos…` | `formes_composees` | |
   | 29 | `^[U+0600–U+06FF]{2,}` (2+ caractères arabes) | `lexical_entry` | « حزّاز ḥazzāz … » |

   Si aucune règle ne correspond → `None` ; le bloc est alors testé comme `ref_flottante` (Variante, Extension, Rapprochement…) ou émis comme `<p class="sens_desc">` ou `<p>` ordinaire selon le contexte.

5. **`pop_until_accepts()`** : maintient une pile de blocs ouverts selon `CHILDREN` (hiérarchie stricte document → fascicule → sequence → sens → lexical_entry)

6. **ID stables** : chaque `<div>` reçoit un attribut `id` qui encode son emplacement exact dans l'arborescence du document.

   **Principe** : une pile de `(type, index)` est maintenue en parallèle de la pile des blocs ouverts. Chaque fois qu'un bloc de type T ouvre, le compteur de T dans le parent courant est incrémenté de 1 ; ce compteur devient l'index. Le chemin complet (depuis la racine) est concaténé avec `-`.

   **Table des préfixes** (`TYPE_PREFIX`) :

   | Type | Préfixe | Exemple d'ID |
   |---|---|---|
   | `fascicule` | `f` | `f1` |
   | `sequence` | `q` | `f1-q3` |
   | `semantisme` | `m` | `f1-q3-m2` |
   | `sens` | `s` | `f1-q3-m2-s1` |
   | `sub_sens` | `ss` | `f1-q3-m2-s1-ss2` |
   | `sub_sub_sens` | `sss` | `f1-q3-m2-s1-ss2-sss1` |
   | `lexical_entry` | `x` | `f1-q3-m2-s1-ss2-sss1-x4` |
   | `autres_items` | `k` | `f1-q3-k1` |
   | `noms_bases` | `n` | — |
   | `emprunts` | `e` | — |
   | `term_gram` | `g` | — |
   | `interjections` | `j` | — |
   | `form_onomatop` | `o` | — |
   | `mot_isole` | `t` | — |
   | `mots_composes` | `c` | — |
   | `inexpliques` | `p` | — |
   | `termes_scitech` | `i` | — |
   | `le_cas` | `l` | — |
   | `diverses` | `d` | — |
   | `bota_zoo` | `z` | — |
   | `habil` | `h` | — |
   | `autres_termes` | `a` | — |
   | `renvois` | `r` | — |
   | `autres_renvois` | `u` | — |
   | `renvoi_vers` | `v` | — |
   | `renvoi_seqinv` | `y` | — |

   Ces ID sont stables entre deux exécutions du pipeline sur le même document source : ils ne dépendent pas d'un compteur global mais de la position hiérarchique réelle. Le panneau de navigation (`05_00_nav.py`) et le filtre par racine (`08_filter_pipeline.py`) utilisent ces ID comme ancres de liens.

**Résultat : 29 989 `lexical_entry_header`** avec arabe détecté en tête.

---

## Phase E — Cascade CSV (classification des entrées)

Le mécanisme d'exclusion repose sur `residuel.csv`, qui joue le rôle de file d'attente décroissante. Seul `04_01_sqrt_header.py` lit `_04.html` directement et initialise `residuel.csv` avec la totalité des entrées. Chaque script suivant lit `residuel.csv`, en extrait les entrées qui remplissent sa condition, et réécrit `residuel.csv` sans elles. L'ordre des scripts est donc impératif.

#### `04_01_sqrt_header.py` — Entrées à racine explicite (9 814)

C'est **l'unique script** qui lit le HTML source (`_04.html`) directement et construit `residuel.csv` à partir de zéro. Tous les autres scripts lisent et réécrivent `residuel.csv`.

Pour chaque `<p class="lexical_entry_header">` :
- Extraction de `ar_word` : premier run de caractères arabes (U+0600–U+06FF + diacritiques) dans le `<strong>`
- Extraction de `translitt` : mot latin qui suit immédiatement le premier mot arabe
- Détection du `tanween` : si le `<strong>` contient un `<sup>an</sup>` ou `<sup>in</sup>` juste après la paire arabe/translit, sa valeur est enregistrée (utilisée plus tard par `normalise_ar` règle 7)

**Condition de capture** : le texte brut du `<strong>` contient le caractère √ (U+221A). Ces entrées sont les racines explicitement marquées par l'auteur dans l'ODT. Elles sont directement exploitables sans inférence morphologique → `04_01_racine_explicite.csv`.

Les 20 175 entrées restantes vont dans `residuel.csv`.

#### `04_02_emprunts.py` — Mots d'origine non-arabe (750)

Lit `les_refs/foreign_languages_markers.txt` (liste de marqueurs entre guillemets, ex : `"empr. grec"`, `"< latin"`, `"pers."`, etc.) et vérifie si l'un d'eux apparaît dans `texte_entree`. Si oui → `02_emprunts.csv`. Ces entrées sont exclues de toute analyse morphologique arabe.

#### `04_03a_sqrt_body.py` — Racine dans le corps (738)

Detecte √ dans `texte_entree` **hors du `<strong>` d'en-tête** (les entrées avec √ dans le header ont déjà été traitées par `04_01`). Pour chaque √ trouvé, la regex `(mot_arabe_optionnel)(√)(suite_non_espace)` extrait la racine.

Subdivision selon le contexte du √ :
- **`04_03a_racine_corps_renvoi.csv`** (426) : un mot de la liste `les_refs/les_renvois.txt` (« voir », « cf. », « comparer »…) figure quelque part **avant** le √ dans `texte_entree` → le √ introduit une racine de renvoi, pas la racine propre de l'entrée. Ces cas sont traités à part par `04_03a_corresp.py`.
- **`04_03a_racine_corps_directe.csv`** (312) : √ présent mais aucun mot de renvoi → racine secondaire mentionnée dans le corps de l'entrée.

#### `04_03a_corresp.py` — Mini-pipeline renvois (orchestrateur, 426 → 407 résolus + 19 résiduels)

Orchestre deux sous-scripts en séquence sur `04_03a_racine_corps_renvoi.csv`. Miroir de `04_05_corresp.py` appliqué aux entrées de renvoi. Chaque sous-script lit le CSV, produit ses propres sorties, et réécrit `04_03a_racine_corps_renvoi.csv` avec les entrées non traitées.

- **`04_03aa.py`** — trilitères par schèmes YAML (miroir de `04_05a.py`)
- **`04_03ab.py`** — quadrilitères (miroir de `04_05b.py`)

##### `04_03aa.py` — Trilitères renvois (352)

Applique le même algorithme que `04_05a.py` sur le champ `ar_word` de `04_03a_racine_corps_renvoi.csv` : normalisation `normalise_ar`, correspondance avec les 125 schèmes YAML, décision certaine/ambiguë.

La racine extraite est convertie en translittération DIN via `ar_to_tr()` (voir `_01_norm.py`).

| Sortie | N | Contenu |
|---|---:|---|
| `04_03aa_renvoi_schemas.csv` | 350 | Correspondances certaines |
| `04_03aa_renvoi_manuel.csv` | 2 | Ambiguïtés — révision humaine |

##### `04_03ab.py` — Quadrilitères renvois (55)

Applique le même algorithme que `04_05b.py` : `normalise_ar`, puis `identifier_structure` sur les longueurs 4–6. La racine est convertie en translittération DIN via `ar_to_tr()`.

| Structure | N |
|---|---:|
| `C1C2C1C2` | 7 |
| `C1C2C1اC2` | 1 |
| `C1C2C3C3C4` | 2 |
| `C1C2C3C4` | 34 |
| `C1C2C3اC4` | 2 |
| `C1C2C3وC4` | 4 |
| `C1C2C3يC4` | 5 |
| **Total** | **55** |

Les 19 entrées restantes (non résolues par 03aa ni 03ab) demeurent dans `04_03a_racine_corps_renvoi.csv` pour révision manuelle.

#### `04_03b_renvois_nosqrt.py` — Renvois sans racine (3 655)

Contraposé de `04_03a` : un mot de renvoi est présent dans `texte_entree` MAIS √ est absent. Ces entrées font référence à une autre séquence sans donner de racine. Elles ne peuvent pas être analysées morphologiquement → `04_03b_renvois_sans_racine.csv`.

#### `04_04_tri_nosqrt.py` — Trilitères par translittération (10 671)

**Entrées / sorties :**
- Lit `travail/residuel.csv` (colonnes : `entry_id`, `ar_word`, `translitt`, `tanween`, `texte_entree`)
- Écrit `travail/04_04_triliteres.csv` avec une colonne supplémentaire `translitt_norm`
- Réécrit `residuel.csv` sans les entrées sélectionnées

**Algorithme :**

Pour chaque ligne de `residuel.csv`, applique `normalise_tr(translitt)` (importée de `_01_norm`) et mesure `len()` du résultat.

**Condition de capture** : `len(translitt_norm) == 3` → la translittération consonantique contient exactement 3 consonnes → le mot est présumé **trilitère** → versé dans `04_04_triliteres.csv`.

Les autres (len ≠ 3) restent dans `residuel.csv` pour les passes suivantes.

**`normalise_tr(t)`** — 5 règles dans l'ordre :

| # | Regex | Avant | Après | Raison |
|---|---|---|---|---|
| 1 | `āt$` → `` | `kātibāt` | `kātib` | translittération de ات (pluriel féminin régulier) ; jamais radicale |
| 2 | `aẗ$` → `` | `nisbaẗ` | `nisb` | translittération de ة (ta marbuta) ; jamais radicale |
| 3 | `iyy$` → `` | `ʿarabiyy` | `ʿarab` | translittération de يّ (suffixe de relation masculin) |
| 4 | `^ʾā` → `ʾ` | `ʾāmara` | `ʾmara` | l'alif long initial est de construction, non radicale ; `ʾ` seul = hamza initiale (R1) |
| 5 | `[aui]` → `` | `kataba` | `ktb` | voyelles courtes (fatha, damma, kasra) — seules les consonnes comptent |

Après ces 3 règles, la chaîne ne contient plus que des consonnes DIN (ḥ, ġ, ẓ, ṭ, ḫ…), des semi-voyelles (w, y), des marques diacritiques consonantiques (ʿ, ʾ) — tous comptés comme consonnes radicales potentielles.

**Exemples complets :**

| `translitt` brut | Après R1 | Après R2 | Après R3 | Après R4 | Après R5 | len | Décision |
|---|---|---|---|---|---|---|---|
| `kataba` | `kataba` | `kataba` | `kataba` | `kataba` | `ktb` | 3 | ✓ trilitère |
| `ẖāzin` | `ẖāzin` | `ẖāzin` | `ẖāzin` | `ẖāzin` | `ẖzn` | 3 | ✓ trilitère |
| `ʾāmara` | `ʾāmara` | `ʾāmara` | `ʾāmara` | `ʾmara` | `ʾmr` | 3 | ✓ trilitère |
| `nisbaẗ` | `nisbaẗ` | `nisb` | `nisb` | `nisb` | `nsb` | 3 | ✓ trilitère |
| `kātibāt` | `kātib` | `kātib` | `kātib` | `kātib` | `ktb` | 3 | ✓ trilitère |
| `ʿarabiyy` | `ʿarabiyy` | `ʿarabiyy` | `ʿarab` | `ʿarab` | `ʿrb` | 3 | ✓ trilitère |
| `zarnīẖ` | `zarnīẖ` | `zarnīẖ` | `zarnīẖ` | `zarnīẖ` | `zrnẖ` | 4 | ✗ → residuel |
| `ẖnb` | `ẖnb` | `ẖnb` | `ẖnb` | `ẖnb` | `ẖnb` | 3 | ✓ trilitère |
| `ǧ` | `ǧ` | `ǧ` | `ǧ` | `ǧ` | `ǧ` | 1 | ✗ → residuel |
| `maktūb` (مكتوب) | `maktūb` | `maktūb` | `maktūb` | `maktūb` | `mktūb` | 5 | ✗ → residuel (sera traité par `04_05_corresp` via le schème مَفْعُول) |

**Pourquoi la translittération plutôt que l'arabe ?** La colonne `translitt` est saisie par l'auteur et reflète son analyse consonantique (il a déjà décidé ce qui est radical). `normalise_tr` ne fait que supprimer les marques casuelles et vocaliques — elle n'interprète pas. On évite ainsi les ambiguïtés de l'arabe (hamza, alif de prolongation, mater lectionis) qui nécessitent normalise_ar (8 règles) et sont réservées à `04_05` et `04_06`.

**Colonne `translitt_norm`** : la valeur de `normalise_tr(translitt)` est conservée dans le CSV pour le diagnostic — permet de vérifier d'un coup d'œil pourquoi un mot a été capturé ou non, et de détecter des erreurs de saisie dans la translittération originale.

#### `04_05_corresp.py` — Correspondance par schèmes YAML (orchestrateur, 2 028)

Orchestre les trois sous-scripts en séquence. Chaque sous-script lit `residuel.csv`, produit ses CSV propres, et réécrit `residuel.csv` avec les entrées non traitées.

- **`04_05a.py`** — trilitères (déjà implémenté)
- **`04_05b.py`** — quadrilitères
- **`04_05c.py`** — mono- et bilitères [à venir]

| Script | CSV produit | N |
|---|---|---:|
| `04_01_sqrt_header.py` | `04_01_racine_explicite.csv` | 9 814 |
| `04_02_emprunts.py` | `04_02_emprunts.csv` | 750 |
| `04_03a_sqrt_body.py` | `04_03a_racine_corps_renvoi.csv` (entrée 426) + `04_03a_racine_corps_directe.csv` (312) | 738 |
| `04_03a_corresp.py` | orchestrateur | — |
| `04_03aa.py` | `04_03aa_renvoi_schemas.csv` | 350 |
| `04_03aa.py` | `04_03aa_renvoi_manuel.csv` | 2 |
| `04_03ab.py` | `04_03ab_renvoi_quadri.csv` | 55 |
| — | `04_03a_racine_corps_renvoi.csv` (résiduel) | **19** |
| `04_03b_renvois_nosqrt.py` | `04_03b_renvois_sans_racine.csv` | 3 655 |
| `04_04_tri_nosqrt.py` | `04_04_triliteres.csv` | 10 671 |
| `04_05_corresp.py` | orchestrateur | — |
| `04_05a.py` | `04_05a_schemas.csv` (correspondances certaines) | 1 681 |
| `04_05a.py` | `04_05a_manuel.csv` (ambiguïtés — révision humaine) | 107 |
| `04_05b.py` | `04_05b_quadriliteres.csv` | 1 958 |
| — | `residuel.csv` | **615** (dont 129 quintilitères) |
| **TOTAL** | | **29 989** ✓ |

#### `04_05a.py` — Trilitères (détail)

**`normalise_ar(s, translitt='', tanween='')`** — but : réduire un mot arabe vocalisé à sa séquence consonantique nue, pour pouvoir la comparer à un schème lui aussi réduit.

| # | Règle | Avant | Après | Raison |
|---|---|---|---|---|
| 1 | Supprimer ات final | كلمات → كلم | — | féminin pluriel régulier, jamais radicale |
| 2 | Supprimer ة final | قصة → قص | — | ta marbuta : suffixe féminin, jamais radicale. Les mots en اة (3e radicale faible) ne sont pas traités ici ; ils atterrissent dans `residuel.csv` |
| 3 | Supprimer يّ final | علويّ | علو | suffixe de relation masculin |
| 4 | آ → ء | آكل | ءكل | alif madda : ā de construction supprimé (parallèle à `^ʾā → ʾ` dans `normalise_tr`) |
| 5 | Shadda → doublement de la **consonne** porteuse | فعّال | فععال | la shadda marque le redoublement consonantique |
| 6 | Hamza unification : أ إ ئ ؤ → ء | أكل / إبل / ئ / ؤ | ءكل / ءبل / … | toutes les formes de hamza sont un même phonème |
| 7 | Tanween (selon `translitt` + `tanween`) | (complexe, voir ci-dessous) | — | le tanwīn est une marque casuelle de construction |
| 8 | Supprimer voyelles courtes : fatha, damma, kasra, sukun | فَعِلَ | فعل | non pertinentes pour la structure consonantique |

**Détail règle 7 (tanween)** — n'est activée que si `tanween` vaut `'an'` ou `'in'` :

| Cas | Condition | Action |
|---|---|---|
| 7.1 | Mot se termine par ةً | Supprimer ةً (ta marbuta + tanwīn) : la règle 2 a laissé ة intacte car elle portait encore le tanwīn ; c'est ici qu'on la supprime |
| 7.2 | Mot se termine par ًا ou اً | Si len(translit sans voyelles) ≥ 3 → supprimer ً + ا (alif = construction) ; sinon supprimer ً seul (l'alif est la 3e radicale و) |
| 7.3 | Mot se termine par ًى ou ىً | Même logique que 7.2 (ى = construction ou radicale ي) |
| 7.4 | tanween='in', tous cas restants | Supprimer ٍ seul (une seule branche `elif tanween == 'in'` dans le code) |

**`normalise_tr(t)`** — but : réduire une translittération latine à ses seules consonnes pour mesurer le nombre de radicales.

| # | Règle | Avant | Après | Raison |
|---|---|---|---|
| 1 | Supprimer `āt` final | `kātibāt` | `kātib` | ≡ ات$ — pluriel féminin régulier |
| 2 | Supprimer `aẗ` final | `nisbaẗ` | `nisb` | translittération de ة (ta marbuta) |
| 3 | Supprimer `iyy` final | `ʿarabiyy` | `ʿarab` | ≡ يّ$ — suffixe de relation masculin |
| 4 | `ʾā` initial → `ʾ` | `ʾāmir` | `ʾmir` | l'alif long initial est de construction, pas une radicale |
| 5 | Supprimer `a`, `u`, `i` | `katab` | `ktb` | voyelles courtes — seules les consonnes comptent |

Ces deux fonctions sont centralisées dans `_01_norm.py` et importées directement par tous les scripts `04_xx`.

**Chargement des schèmes YAML** (`load_yaml` dans `_01a_trilit.py`) :
- Le YAML contient 142 entrées brutes (patterns vocalisés comme `فَعِيل`).
- Chaque pattern est normalisé via `normalise_ar()`.
- **`04_05a.py`** : seuls ceux dont le résultat contient exactement les 3 lettres {ف, ع, ل} sont conservés. Après déduplication → **125 schèmes utilisables**.
- **`04_05c.py`** (à venir) : les patterns réduits à **1 ou 2 lettres** {ف, ع, ل} (racines défectueuses, assimilées).

`04_05b` (quadrilitères) n'utilise **pas** `load_yaml` : il applique une analyse structurelle directe via `_01b_quadri.py`.

**Algorithme de correspondance** (`corresp_yaml(word_norm, pat_norm)` dans `_01a_trilit.py`) :
1. Si `len(word_norm) ≠ len(pat_norm)` → pas de correspondance (longueurs différentes).
2. Repérer dans `pat_norm` les indices des **lettres de construction** (tout caractère ∉ {ف, ع, ل}).
3. Vérifier que `word_norm` porte les **mêmes lettres** à ces mêmes indices. Si un seul écart → pas de correspondance.
4. Les lettres de `word_norm` aux indices restants (ceux de ف, ع, ل dans le schème) sont les **radicales extraites**.

Exemple : schème normalisé `فاعل`, mot normalisé `كاتب`
- indices de construction : {1} (ا)
- vérification : `word_norm[1]` = ا ✓
- radicales : `word_norm[0]`=ك, `word_norm[2]`=ت, `word_norm[3]`=ب → racine كتب

**Validation des radicales** (`valid_radicales` dans `_01a_trilit.py`) — rejet si :
- len ≠ 3 (exactement 3 radicales requises)
- R1 = ا (lettre de construction, jamais radicale initiale)
- R1 = ي (ambigu entre radicale et semi-voyelle)
- R2 = ا (alif médian = construction)
- R3 = ا ou ى (alif/alif maqsura finals = construction)

**Décision finale** (`decision_finale` dans `_01a_trilit.py`) pour chaque entrée :
- **`'aucune'`** → reste dans `residuel.csv` (aucun schème n'a donné de résultat valide)
- **`'certaine'`** → `04_05a_schemas.csv` (racine et schème enregistrés avec certitude)
- **`'ambigue'`** → `04_05a_manuel.csv` (toutes les paires racine/schème candidates listées en colonnes dynamiques : `racine1`, `scheme1`, `racine2`, `scheme2`, …)

**Pourquoi `manuel.csv` et non `residuel.csv` ?** Ces entrées ont été *identifiées* : plusieurs racines sont morphologiquement valides (ex : un même mot peut correspondre à deux schèmes différents selon l'interprétation). Ce n'est pas un échec de l'analyse, c'est une ambiguïté réelle qui nécessite une décision humaine. Les regrouper dans `04_05a_manuel.csv` permet une révision ciblée, sans mélanger avec les entrées qui n'ont pas trouvé de piste du tout.

**34 schèmes réellement matchés** dans `04_05a_schemas.csv` sur les 124 utilisables (1 681 entrées, soit 94 % des entrées avec correspondance de la passe `04_05a`).

#### `04_05b.py` — Quadrilitères (détail)

Applique `normalise_ar(ar_word)` (mêmes 8 règles). Mots normalisés de longueur **4, 5 ou 6** acceptés. La racine extraite est toujours une chaîne de 4 consonnes. Contraintes communes : C1, C2, C3, C4 ∉ {ا, ي} (semi-voyelles) ; **و autorisé en C1** (verbes assimilés : وجد، وقف…) ; C1 ∉ {م, ن, ت} (lettres de construction initiales).

**Longueur 4** — mots purement consonantiques :

| Structure | Condition | Racine |
|---|---|---|
| `C1C2C1C2` | w[0]==w[2] et w[1]==w[3] | w[0:4] |
| `C1C2C1C3` | w[0]==w[2] et w[1]≠w[3] | w[0:4] |
| `C1C2C3C3` | w[2]==w[3] et w[0]≠w[2] | w[0:4] |
| `C1C1C2C3` | w[0]==w[1] (C1 géminé en tête) | w[0:4] |
| `C1C2C3C4` | 4 consonnes toutes distinctes | w[0:4] |

**Longueur 5** — un ا ou و d'extension, ou C3 géminée :

| Structure | Condition | Racine extraite |
|---|---|---|
| `C1C2C1اC2` | w[0]==w[2], w[3]==ا, w[4]==w[1] | C1+C2+C1+C2 |
| `C1C2اC1C2` | w[2]==ا, w[0]==w[3], w[1]==w[4] | C1+C2+C1+C2 |
| `C1C2يC1C2` | w[2]==ي, w[0]==w[3], w[1]==w[4] | C1+C2+C1+C2 |
| `C1C2C1وC3` | w[0]==w[2], w[3]==و, C2≠C3 | C1+C2+C1+C3 |
| `C1C2C3وC3` | w[2]==w[4], w[3]==و, C1≠C3 | C1+C2+C3+C3 |
| `C1C2C3وC4` | w[3]==و, 4 consonnes distinctes | C1+C2+C3+C4 |
| `C1C2C3اC4` | w[3]==ا, 4 consonnes distinctes | C1+C2+C3+C4 |
| `C1C2C3يC4` | w[3]==ي, 4 consonnes distinctes | C1+C2+C3+C4 |
| `C1C2C3C3C4` | 5 consonnes, w[2]==w[3] (C3 géminée) | C1+C2+C3+C4 |

**Longueur 6** — deux lettres de construction :

| Structure | Condition | Racine extraite |
|---|---|---|
| `C1C2C1C2ان` | w[0]==w[2], w[1]==w[3], w[4]==ا, w[5]==ن | C1+C2+C1+C2 |
| `C1C2اC3يC4` | w[2]==ا, w[4]==ي, 4 consonnes distinctes | C1+C2+C3+C4 |

Si aucune structure ne correspond → reste dans `residuel.csv`.

#### `04_05c.py` — Mono- et bilitères (détail)

À venir.

### Bug résolu — `expand_shadda` dans les schèmes vocalisés

**Cause racine** : en Unicode, les diacritiques (voyelles, shadda) **suivent** toujours la lettre de base à laquelle ils se rattachent. Dans `فَعَّال`, la séquence réelle des caractères est :

| pos | caractère | code | rôle |
|---|---|---|---|
| 0 | ف | U+0641 | consonne |
| 1 | ع | U+0639 | consonne |
| 2 | َ | U+064E | fatha (voyelle courte sur ع) |
| 3 | ّ | U+0651 | shadda (redoublement de ع) |
| 4 | ا | U+0627 | consonne |
| 5 | ل | U+0644 | consonne |

La shadda (pos. 3) est donc **précédée dans la chaîne par la fatha** (pos. 2), pas par ع (pos. 1).

**Ce que faisait le code bugué** : `result.append(result[-1])` — duplique le **dernier élément** de `result`. Mais à ce moment la fatha est déjà en tête, pas la consonne :

| itération | `c` | action | `result` |
|---|---|---|---|
| 0 | ف | append | [ف] |
| 1 | ع | append | [ف, ع] |
| 2 | َ | append (pas shadda) | [ف, ع, َ] |
| 3 | ّ | `result[-1]` = **َ** → append َ | [ف, ع, َ, **َ**] |
| 4 | ا | append | [ف, ع, َ, َ, ا] |
| 5 | ل | append | [ف, ع, َ, َ, ا, ل] |

Puis la règle 8 supprime toutes les voyelles → **`فعال`** (4 chars). Identique à la normalisation de `فِعَال` — le schème `فَعَّال` disparaissait silencieusement.

**Pourquoi « inverser les étapes 5 et 8 » est une mauvaise solution** : la règle 7 (tanwīn) se situe entre 5 et 8 et nécessite les voyelles encore présentes.

**Correction appliquée** (`_01_norm.py`, règle 5) : remonter dans `result` pour trouver la **dernière consonne** (∉ VOWELS) et dupliquer celle-ci :

```python
result = []
for c in s:
    if c == SHADDA:
        last_cons = next(
            (prev for prev in reversed(result) if prev not in VOWELS), None
        )
        if last_cons is not None:
            result.append(last_cons)
    else:
        result.append(c)
s = ''.join(result)
```

Avec cette correction : `فَعَّال` → `فَعَعَال` → (règle 8) → **`فعال`** (5 chars), distinct de `فعال` (4 chars).

**Correction complémentaire** (`corresp_yaml` dans `_01a_trilit.py`) : même après correction de `normalise_ar`, le pattern `فعال` (5 chars) produit 4 positions radicales — ce qui extrairait 4 radicales du mot, rejeté par `valid_radicales` (len ≠ 3). La fonction `corresp_yaml` détecte les paires de lettres radicales **identiques consécutives** (géminée) et les absorbe comme **une seule radicale** :

| itération `corresp_yaml('حززاز', 'فعال')` | pat | word | action |
|---|---|---|---|
| i=0 | ف (radical) | ح | radical simple → [ح], i=1 |
| i=1 | ع (radical) | ز | pat[2]=ع==ع **et** word[2]=ز==ز → géminée → [ح,ز], i=3 |
| i=3 | ا (construction) | ا | ✓ match, i=4 |
| i=4 | ل (radical) | ز | radical simple → [ح,ز,ز], i=5 |

Résultat : radicales = [ح, ز, ز] → racine **حزز** ✓

---

## Phase F — Navigation et exports

### `05_00_nav.py`  →  `_05.html`

Injecte un **panneau de navigation** fixe à gauche (298 px) :
- Liste hiérarchique cliquable fascicules → séquences → sens
- Bouton toggle (masquer/afficher) avec transition CSS, sans FOUC
- Mode sombre (`body.dark-mode`) et palette Okabe-Ito (daltonisme)
- Les liens utilisent les ID stables produits par `04_00_tag.py`

---

## Phase G — Diagnostics et filtrage avancé

### `07_diag_correspondances.py`  →  `travail/diag_correspondances.html`

- Source : `renvois.json` + `_05.html`
- Pour chaque renvoi résolu (cible_seq_id renseigné) : cherche l'entrée cible dans la séquence cible par guidage sémantique ("voir sens N.M", "Emprunts"…) puis par similarité maximale
- Score 0–100 (`difflib.SequenceMatcher` + `nltk.SnowballStemmer`)
- Tableau HTML filtrable/triable

### `08_filter_pipeline.py` + `08a_index`, `08b_assets`, `08c_builder`

- Construit un index des `lexical_entry` par lettre radicale arabe
- Génère un HTML avec widget de filtrage (sélection lettre, position, longueur de racine)
- Export tableau / texte en ligne depuis la sélection

### `10_merge.py`  →  `docs/10_DiSBIAC_merged.html`

- Fond : `_05.html` (corpus complet avec navigation)
- Panneau latéral : filtre (08) embarqué en `<iframe>` via blob URL (base64 inline)
- Fichier **entièrement autonome** : fonctionne hors ligne depuis le Bureau (protocole `file://`)
- Communication corpus ↔ iframe via `postMessage`

### `09_extract_renvois.py`  →  `les_refs/renvois.json`

Extrait 4 types de renvois inter-séquences depuis `_05.html` :

| Source | Type |
|---|---|
| `<div class="renvois">` avec en-tête "Renvois vers X" | renvoi explicite |
| `<p class="ref-flottante">` avec `<em>cf. séq.</em>` | référence flottante |
| `<p class="ref-flottante">` avec `√radical` | renvoi par racine |
| `<p class="lexical_entry_header">` avec "voir séq." ou "cf. séq." | renvoi en-tête |

---

## Phase H — Insertion des racines manuelles

### Principe général

Certaines entrées du résiduel ne peuvent pas être résolues automatiquement (hapax, emprunts morphologiquement arabes, mots à structure atypique). Pour ces cas, la racine est assignée manuellement et stockée dans un fichier CSV persistant, indépendant du pipeline.

L'insertion dans le HTML se fait à la demande, en dehors de tout pipeline :

```
travail/add_racines.csv   ←  alimentation manuelle continue
        │
        ├─ scripts/06_add_racines.py      →  insère √racine dans docs/20260325_DiSBIAC_04_plus.html
        └─ scripts/06b_reapply_racines.py →  réalimentation automatique lors d'une nouvelle version
```

### `06_add_racines.py` — Insertion dans le HTML

**Source :** `travail/add_racines.csv` (colonnes : `entry_id`, `ar_word`, `translitt`, `racine`, `source`)

**Cible :** `docs/20260325_DiSBIAC_04_plus.html` (modification en place)

> **Pourquoi `_04_plus` et non `_04` ?** Le fichier `_04.html` est la sortie brute du pipeline de balisage ; il est recalculé à chaque exécution et écrasé. `_04_plus.html` est une copie enrichie manuellement (racines injectées via `add_racines.csv`) qui survit aux re-passes du pipeline.

**Résultat :** dans le premier `<strong>` de chaque `div.lexical_entry` ciblé, la racine est insérée juste après la translittération, à l'intérieur du `<strong>` :

```
<strong>شية šiyaẗ</strong>  →  <strong>شية šiyaẗ √šwy</strong>
```

**Idempotent** : les entrées contenant déjà `√racine` sont ignorées. Les `<strong>` s'étalant sur plusieurs lignes (cas rare) sont gérés par une fusion multi-lignes avant substitution.

Script **indépendant du pipeline** — lancé manuellement :
```
python3 scripts/06_add_racines.py
```

### `06b_reapply_racines.py` — Réapplication après nouvelle version

Lors de la livraison d'un nouvel ODT, le pipeline recalcule un nouveau `residuel.csv`. Ce script retrouve automatiquement toutes les racines déjà connues et repeuple `add_racines.csv` pour que `06_add_racines.py` puisse les réinsérer dans le nouvel HTML.

**Sources :** tous les fichiers `travail/_*.csv` (archives, convention préfixe `_`)

**Stratégie de correspondance (priorité décroissante) :**

1. **Par `entry_id` exact** — cas normal, si la structure de l'ODT n'a pas bougé.
2. **Fallback par `(ar_word, translitt)`** — si l'`entry_id` a été décalé par une insertion ou suppression dans l'ODT. L'ancienne clé est conservée dans la colonne `source` pour traçabilité.

**Rapport :**
- N correspondances par `entry_id`
- N correspondances par fallback (avec liste des `entry_id` modifiés)
- Entrées des archives sans correspondance dans le résiduel (résolues par le pipeline ou disparues de l'ODT)

**Flux complet lors d'une nouvelle version :**
```
1. Pipeline → nouveau residuel.csv
2. python3 scripts/06b_reapply_racines.py  →  add_racines.csv peuplé
3. python3 scripts/06_add_racines.py       →  racines réinsérées dans le nouvel HTML
```

### Convention `_*.csv` — Archives traitées

Quand un CSV d'extraction (ex. `nisba.csv`) a été entièrement traité et son contenu versé dans `add_racines.csv` ou inséré dans le HTML :

- Le fichier est **renommé** avec un préfixe `_` : `nisba.csv` → `_nisba.csv`
- Il est **conservé** (pas supprimé) : c'est la source utilisée par `06b_reapply_racines.py`
- `add_racines.csv` est **vidé** (en-tête seule) après chaque exécution de `06_add_racines.py`

| Fichier | État | Rôle |
|---|---|---|
| `add_racines.csv` | courant (vide entre deux sessions) | Tampon d'entrée pour `06_add_racines.py` |
| `_nisba.csv` | archivé (traité) | 51 nisbas en يّ/يّة — source pour réapplication |

---

## Utilitaires partagés

### `_01_norm.py`

Module de normalisation pur, sans dépendance externe (pas de bs4). Importable par tout script du pipeline.

| Symbole | Utilisé par | Rôle |
|---|---|---|
| `normalise_ar(s, translitt, tanween)` | 04_04, 04_05a, 04_05b, 04_03aa, 04_03ab | 8 règles sur le texte arabe |
| `normalise_tr(t)` | 04_01, 04_03a, 04_04, 04_05a | 5 règles sur la translittération |
| `ar_to_tr(s)` | 04_05a, 04_05b, 04_03aa, 04_03ab | Convertit consonnes arabes normalisées → translittération DIN 31635 |
| `FIELDS_CANON` | tous les 04_xx | Structure canonique des CSV (voir ci-dessous) |
| `canon_row(**kwargs)` | 04_01, 04_03a | Dict avec tous les champs canoniques à `''` par défaut |
| `RADICAL_LETTERS` | `_01a_trilit` | `frozenset('فعل')` |
| `SHADDA`, `VOWELS`, `TANWEEN_*`, `ALEF`, `WAW`… | `_01_norm` interne | Constantes diacritiques Unicode |

#### Structure canonique des CSV (`FIELDS_CANON`)

Tous les CSV produits par le pipeline (sauf `04_05a_manuel.csv`) partagent exactement les mêmes colonnes :

```
entry_id, ar_word, translitt, translitt_norm, racine, scheme, structure, tanween, texte_entree, strong
```

| Colonne | Remplie par | Contenu |
|---|---|---|
| `entry_id` | 04_01 | Attribut `id` du `<div class="lexical_entry">` |
| `ar_word` | 04_01 | Premier mot arabe du `<strong>` d'en-tête |
| `translitt` | 04_01 | Translittération extraite du `<strong>` d'en-tête |
| `translitt_norm` | 04_01, 04_03a | `normalise_tr(translitt)` — consonnes seules |
| `racine` | 04_03b, 04_05a, 04_05b | Racine identifiée (vide sinon) |
| `scheme` | 04_05a | Schème morphologique (vide sinon) |
| `structure` | 04_05b | Patron C1C2… (quadrilitères/+) (vide sinon) |
| `tanween` | 04_01 | `'an'` ou `'in'` si détecté, sinon `''` |
| `texte_entree` | 04_01 | Texte brut complet de l'entrée lexicale |
| `strong` | 04_01 | Sérialisation HTML du `<strong>` d'en-tête |

### `_01a_trilit.py`

Correspondance trilitère par schèmes YAML. Dépend de `_01_norm`. Importé directement par `04_05a.py`.

| Fonction | Rôle |
|---|---|
| `load_yaml(yaml_path)` | Charge et normalise les patterns YAML ; filtre aux trilitères ; dédoublonne |
| `corresp_yaml(word_norm, pat_norm)` | Correspondance lettre-à-lettre avec gestion des géminées (shadda expansé) |
| `valid_radicales(radicals)` | Valide le triplet extrait (longueur, R1/R2/R3 non-ambigus) |
| `decision_finale(candidates)` | `'aucune'` / `'certaine', racine, scheme` / `'ambigue', [(r,s)…]` |

### `_01b_quadri.py`

Identification des structures quadrilitères (longueurs 4, 5, 6). Aucune dépendance externe. Importé directement par `04_05b.py`.

| Symbole | Rôle |
|---|---|
| `SEMI_VOYELLES` | `frozenset('اي')` — jamais radicales en C2-C4 |
| `C1_REJETEES` | `frozenset('ايمت')` — rejetés en position C1 |
| `is_cons(c)` | `True` si `c ∉ SEMI_VOYELLES` |
| `len_4(w)` | Structures des mots normalisés de longueur 4 |
| `len_5(w)` | Structures des mots normalisés de longueur 5 (extensions ا, و, ي, géminée) |
| `len_6(w)` | Structures des mots normalisés de longueur 6 |
| `identifier_structure(w)` | Délègue à `len_4`/`len_5`/`len_6` selon la longueur ; retourne `(structure, racine)` ou `(None, None)` |

### `_02_utils.py`

Helpers HTML/DOM. Réexporte l'intégralité de `_01_norm`, `_01a_trilit` et `_01b_quadri` pour compatibilité ascendante.

| Symbole | Utilisé par | Rôle |
|---|---|---|
| `get_text(tag)` | 02x_, 03x_ | Texte brut d'un tag BeautifulSoup |
| `prepend_text_to_strong(p, text)` | 02_02 | Prépend du texte au premier `<strong>` |
| `merge_strongs(p)` | 02_04 | Fusionne les `<strong>` adjacents |

Les imports `bs4` sont **lazy** (à l'intérieur des fonctions) pour permettre l'import de `_02_utils` sans bs4 installé.

---

## Environnement technique

| Élément | Valeur |
|---|---|
| Python | `/usr/local/bin/python3` (3.14.2) |
| beautifulsoup4 | 4.14.3 |
| lxml | 6.0.2 |
| PyYAML | 6.0.3 |
| nltk | (07_diag uniquement) |
| Orchestrateur principal | `00_pipeline.py` |
| Fichier requirements | `requirements.txt` |

Installation des paquets : `pip install -r requirements.txt --break-system-packages`
