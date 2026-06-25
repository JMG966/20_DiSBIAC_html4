## 02_00_normalize_structure.py — Orchestrateur des transformations structurelles.
# Normalisation structurelle - ne concerne pas l'odt
Enchaîne les modules 02a → 02b → 02c → 02d → 02e sur un seul objet BeautifulSoup
en mémoire, puis écrit le HTML résultant.

Entrée  : pandoc_flattened.html  (produit par 01_00_flatten_html.py)
Chaîne  :
  02_01_flatten_nested_strong    : dissout les <strong> imbriqués
  02_02_absorb_leading           : absorbe le texte arabe/√ initial dans le premier <strong>
  02_03_wrap_bare_arabic         : enveloppe l'arabe nu restant dans <strong>
  02_04_merge_strongs            : fusionne les <strong> adjacents du même groupe
  02_05_absorb_sup               : absorbe les <sup><strong>…</strong></sup>
Sortie  : normalized.html

Note sur l'ordre : 02b doit précéder 02c car il traite le texte brut
initial avant que 02c ne l'enveloppe partiellement.

Les modules 02x_ restent autonomes (exécutables individuellement avec
--input / --output / --csv). Cet orchestrateur est le seul à connaître
l'ordre d'exécution et à les enchaîner.
L'enchaînement 01_ → 02_ → 03_ … est géré par 00_pipeline.py.
==============================

## 03_00_postprocess.py — Orchestrateur des transformations post-structurelles.
Enchaîne les modules 03a → 03b → 03c → 03d → 03e → 03f → 03g sur un seul objet
BeautifulSoup en mémoire, puis écrit le HTML résultant.

Entrée  : docs/20260318_DiSBIAC_normalized.html  (produit par 02_00_normalize_structure.py)
Chaîne  :
  03_01_restructure_blocks            : blockquote→em, ul/li Séquence→p>strong
  03_02_normalize_strong_chars        : NFC, U+201B→ʿ, U+2019→ʾ (normalisation des hamza et ayn dans les strong)
  03_03_normalize_residual_hamza      : U+0027/U+2018→ʾ résiduels
  03_04_normalize_alif_initial        : اَ→ا (global), اِ/اُو initial → i/ū ==> Faire dans l'odt pour le اَ
  03_05_normalize_translit_chars      : ğ→ǧ, ḡ→ġ, ḑ→ḍ, ẖ→ḫ, ʽ→ʿ, ᾽→ʾ ==> Faire dans l'odt pour ğ→ǧ, ḡ→ġ, ḑ→ḍ, ẖ→ḫ
  03_06_normalize_apostrophes_outside : U+0027/U+2018/U+02BC/U+02BE/U+02BF→' hors <strong>
  03_07_fix_tanwin_spacing            : tanwīn espacé « a n »→«an» dans <strong>
  03_08_cleanup_inline                : fusion <em> adjacents, suppression balises vides, <p> doublons
Sortie  : docs/20260318_DiSBIAC_03h.html

Les modules 03x_ restent autonomes (exécutables individuellement).
Cet orchestrateur est le seul à connaître l'ordre d'exécution.
L'enchaînement 01_00 → 02_00 → 03_00 est géré par 00_pipeline.py.
==============================

## 03b_normalize_strong_chars.py
Normalise les caractères dans TOUS les nœuds texte descendants de <strong>.

Opérations (dans cet ordre) :
    1. NFC — normalisation Unicode des diacritiques arabes
    2. U+201B ‛ → U+02BF ʿ  (ayin DIN)
    3. U+2019 ' → U+02BE ʾ  (hamza DIN)

Non traités (signalés dans le CSV mais non modifiés) :
    - U+0027 ' ASCII apostrophe
    - U+2018 ' LEFT SINGLE QUOTATION MARK

I/O
---
    IN  : docs/20260318_DiSBIAC_03a.html
    OUT : docs/20260318_DiSBIAC_03b.html
    CSV : travail/03b_normalize_strong_chars.csv
================================

## 03c_normalize_residual_hamza.py
Normalise les caractères résiduels U+0027 ' et U+2018 ' → ʾ U+02BE (hamza DIN)
dans les <strong>.

Contexte
--------
Après 03b, les ayin (U+201B → ʿ) et hamza typographiques (U+2019 → ʾ)
sont normalisés. Restent U+0027 (ASCII apostrophe) et U+2018 (LEFT SINGLE
QUOTATION MARK), tous des hamza résiduels.

Cascade de résolution
---------------------
    1. Titres « Séquence XY » / « Séquences {X,w/y} » :
       remplacement direct → ʾ (position alphabétique DIN confirme).
    2. <strong> avec arabe :
       a) Remplacement systématique U+0027/U+2018 → ʾ si le nombre de
          hamza dans l'arabe ≥ nombre de caractères ambigus.
       b) Sinon, alignement lettre à lettre arabe↔translittération :
          chaque consonne arabe est appariée à sa translittération ;
          hamza arabe → ʾ, ayin arabe → ʿ.
    3. <strong> sans arabe et hors Séquence :
       remplacement systématique → ʾ.
    4. Si aucune méthode ne résout → CSV, pas de modification.

I/O
---
    IN  : docs/20260318_DiSBIAC_03b.html
    OUT : docs/20260318_DiSBIAC_03c.html
    CSV : travail/03c_normalize_residual_hamza.csv
==============================

## 03d_normalize_alif_initial.py
Règle 1 (principe) : en cas de différence de hamza initial entre arabe et
                     translittération, l'arabe a raison. ==> C'est un choix mais ça ne représente qu'une partie de la vérité.

Règle 2 : TOUS les alif-fatha (اَ = U+0627 + U+064E) du document sont
          transformés en alif simple (ا = U+0627) : la fatha sur l'alif
          ordinaire est une erreur orthographique systématique.

Règle 3 : alif-kasra initial (اِ = U+0627 + U+0650, PAS إ U+0625) dans un
          mot arabe → le ʾ de translittération disparaît :
          ʾi → i,  ʾī → ī.

Règle 4 : alif-kasra-ya initial (اِي = U+0627 + U+0650 + U+064A) →
          ʾī → ī.  (sous-cas de R3, prioritaire)

Règle 5 : alif-damma-waw initial (اُو = U+0627 + U+064F + U+0648) →
          ʾū → ū.

Précisions
----------
- R2 est appliquée globalement à tous les nœuds texte du document.
- R3/R4/R5 sont appliquées uniquement dans les éléments <strong>,
  en repérant le mot arabe initial qui précède la translittération.
- L'appariement arabe↔translittération est fait par split sur les
  runs arabes ; la correction s'applique au premier ʾ qui débute un
  mot dans le segment non-arabe suivant immédiatement le mot arabe.
- إ (U+0625, alif-hamza-below = hamzat al-qat') est explicitement
  exclu : il conserve son ʾ de translittération.

I/O
---
    IN  : docs/20260318_DiSBIAC_03c.html
    OUT : docs/20260318_DiSBIAC_03d.html
    CSV : travail/03d_normalize_alif_initial.csv
================================

## 03e_normalize_translit_chars.py
Substitutions (dans l'ordre) :
    ğ U+011F → ǧ U+01E7   (ج — g-turc confondu avec g-caron DIN)
    ḡ U+1E21 → ġ U+0121   (غ)
    ḑ U+1E11 → ḍ U+1E0D   (ض)
    ẖ U+1E96 → ḫ U+1E2B   (خ)
    ʽ U+02BD → ʿ U+02BF   (ع — virgule inversée modificatrice)
    ᾽ U+1FBD → ʾ U+02BE   (hamza — koronis grec saisi par erreur)

Seuls les nœuds texte descendants de <strong> sont modifiés.

I/O
---
    IN  : docs/20260318_DiSBIAC_03d.html
    OUT : docs/20260318_DiSBIAC_03e.html
    CSV : travail/03e_normalize_translit_chars.csv
=====================================

## 03f_normalize_apostrophes_outside.py
Le texte français hors <strong> peut contenir diverses formes d'apostrophe
selon la provenance du fichier source (ODT, saisie clavier, copier-coller).
Toutes sont ramenées à U+2019 RIGHT SINGLE QUOTATION MARK.

Sources → U+2019 ' :
    U+0027  '  ASCII apostrophe
    U+2018  '  LEFT SINGLE QUOTATION MARK
    U+02BC  ʼ  MODIFIER LETTER APOSTROPHE
    U+02BE  ʾ  MODIFIER LETTER RIGHT HALF RING  (hamza égaré hors <strong>)
    U+02BF  ʿ  MODIFIER LETTER LEFT HALF RING   (ayin égaré hors <strong>)

Seuls les nœuds texte NON descendants de <strong> sont modifiés.

I/O
---
    IN  : docs/20260318_DiSBIAC_03e.html
    OUT : docs/20260318_DiSBIAC_03f.html
    CSV : travail/03f_normalize_apostrophes_outside.csv
