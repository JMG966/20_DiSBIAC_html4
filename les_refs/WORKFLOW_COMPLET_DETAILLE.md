# DiSBIAC — Workflow Complet et Détaillé

## Vue d'ensemble

Le pipeline DiSBIAC se déploie en **deux phases** :

1. **Phase automatique initiale** : `00_pipeline.py` (phases 01-04_01)
2. **Phase hybride** : `00_pipeline_A.py` + traitement manuel + `00_pipeline_B.py` (phases 04_01-04_04)

---

## Phase 1 : Pipeline Principal (00_pipeline.py)

### Lancement
```bash
python scripts/00_pipeline.py [--stop-after ETAPE]
```

### Étapes (automatiques, séquentielles)

| # | Script | Entrée | Sortie | Description |
|---|---|---|---|---|
| 01 | `01_00_flatten_html.py` | 20260602_DiSBIAC.odt | `_pandoc_flattened.html` | Pandoc ODT→HTML + normalisations préalables |
| 02 | `02_00_normalize_structure.py` | `_pandoc_flattened.html` | `_normalized.html` | Normalise structure HTML (balises, espacements) |
| 03 | `03_00_postprocess.py` | `_normalized.html` | `_03h.html` | 8 sous-modules : Unicode, hamza, alif, caractères |
| 04 | `04_00_tag.py` | `_03h.html` | `_04.html` | Balisage structurel (29 regex), IDs stables |
| 04_01 | `04_01_classify_entries.py` | `_04.html` | 3 CSVs | Classification initiale : racines explicites / emprunts / résiduel |

### Fichiers générés

```
docs/
  └─ 20260602_DiSBIAC_04.html          (29 989 entrées balisées)

travail/resolus/
  ├─ 04_01a_racine_explicite.csv       (9 814 entrées)
  └─ 04_01b_emprunts.csv               (750 entrées)

travail/residuels/
  └─ 04_01c_residuel.csv               (20 175 entrées)
```

### Point d'arrêt
**Important** : Le pipeline s'arrête ici. La suite nécessite lancement manuel.

---

## Phase 2 : Workflows Manuels

### 2.1 Pipeline A (00_pipeline_A.py)

#### Lancement
```bash
python scripts/00_pipeline_A.py
```

#### Prérequis
- `docs/20260X_DiSBIAC_04.html` (produit par phase 1)
- `travail/manuels/corrections.csv` (trésor manuel, pré-existant)

#### Étapes 1-5 : Traitement automatique des résiduels

| # | Script | Entrée | Sortie | Description |
|---|---|---|---|---|
| 04_01 | `04_01_classify_entries.py` | `_04.html` | Resolus A, B / Residuel C | Classe entrées |
| 04_02a | `04_02a_norm.py` | Residuel C | `04_02a.csv` | Applique normalise_ar/tr |
| 04_02b | `04_02b_classify_quad.py` | `04_02a.csv` | Resolus B / Residuel B | Détecte quadrilitères |
| 04_02c | `04_02c_find_pattern.py` | Residuel B | Resolus C / Residuel C | Applique schèmes YAML |
| 04_02d | `04_02d_split_residuel.py` | Residuel C | `flag.csv` | Sépare entrées à traiter manuellement |

#### Fichiers générés

```
travail/resolus/
  ├─ 04_02b_resolus.csv                (~20 000 entrées : quadrilitères)
  └─ 04_02c_resolus.csv                (~1 700 entrées : schèmes YAML)

travail/residuels/
  ├─ 04_02a.csv                        (20 175 entrées après norm)
  ├─ 04_02b_residuel.csv               (~9 500 entrées non-quadri)
  └─ 04_02c_residuel.csv               (~750 entrées impasse technique)

travail/manuels/
  └─ flag.csv                          (Généré : entrées à traiter manuellement)
```

### 2.2 Point d'intervention manuelle #1 (Optionnel)

#### Vérification du flag.csv

```
IF flag.csv contient N entrées (N > 0):
  → Pipeline A lancera make_flag_review.py
  → Revue interactive : proposer/affiner les racines
  → Résultats versés dans travail/manuels/corrections.csv
ELSE:
  → Aucune action, continue vers Pipeline B
```

### 2.3 Point d'intervention manuelle #2 (Possible)

#### Enrichissement direct du corrections.csv

Toute entrée résiduelle non traitée automatiquement peut être enrichie directement :

```
travail/manuels/corrections.csv

Colonnes clés:
  - id: identifiant stable de l'entrée
  - mot_ar: mot arabe
  - racine_decidee: VOTRE RACINE (à remplir manuellement)
```

Exemple d'ajout manuel :
```
"f1-q1-k1-i1-x6","أبردي",...,"brd",...  # Ajouter ou modifier
```

### 2.4 Pipeline B (automatique, enchaîné)

Après flag.csv et/ou corrections.csv, Pipeline A enchaîne automatiquement :

| # | Script | Entrée | Sortie | Description |
|---|---|---|---|---|
| 04_02e | `04_02e_extract_root.py` | Resolus B + C | `04_02_resolus.csv` | Fusionne quad + pattern |
| 04_03 | `04_03_appliquer_corrections.py` | `corrections.csv` | Residuel enrichi | Applique corrections manuelles |
| 04_04 | `04_04_inject_racine.py` | `04.html` + racines | `04.html` (modifié) | Injecte √racine dans HTML |

#### Fichiers générés

```
travail/resolus/
  └─ 04_02_resolus.csv                 (~22 700 entrées finales résolues)

docs/
  └─ 20260602_DiSBIAC_04.html          (Mis à jour avec √ racines)
```

### 2.5 Phases finales (05-10)

| Script | Sortie | Description |
|---|---|---|
| `05_00_nav.py` | `_05.html` | Ajoute panneau navigation latéral |
| `07_diag_correspondances.py` | `diag_correspondances.html` | Diagnostic renvois |
| `08_filter_by_radical.py` | `08_filter_by_radical.html` | Filtre par racine arabe |
| `09_extract_renvois.py` | `renvois.json` | Extraction renvois structurée |
| `10_merge.py` | `10_DiSBIAC_merged.html` | **Fusion finale (37 MB autonome)** |

---

## Flux de données complet

```
20260602_DiSBIAC.odt
  │
  ├─ [00_pipeline.py : 01→04_01]
  │  ├─ HTML 04 (29 989 entrées balisées)
  │  ├─ Resolus A/B (10 564)
  │  └─ Residuels 01c (20 175)
  │
  ├─ [00_pipeline_A : 04_02a→04_02d]
  │  ├─ Resolus B (20 000 quad)
  │  ├─ Resolus C (1 700 schèmes)
  │  └─ Residuels 02c (750)
  │        ↓
  │      flag.csv (optionnel)
  │        ↓
  │      make_flag_review.py (si nécessaire)
  │
  ├─ [Intervention manuelle (optionnelle)]
  │  └─ corrections.csv (enrichi)
  │
  ├─ [00_pipeline_A : 04_02e→04_04]
  │  ├─ 04_02_resolus.csv (22 700)
  │  ├─ Corrections appliquées
  │  └─ HTML 04 mis à jour (√ injectés)
  │
  └─ [Phases 05-10]
     └─ 20260602_DiSBIAC_merged.html (30 005 entrées, autonome)
```

---

## Résumé des fichiers clés

### Entrée/Sortie par étape

| Étape | Type | Fichier | Rôle |
|---|---|---|---|
| 01 | ODT | `20260602_DiSBIAC.odt` | Source |
| 02-04 | HTML | `_04.html` | Checkpoint structurel |
| 04_01 | CSV | `04_01a,b,c.csv` | Classification initiale |
| 04_02a-d | CSV | `04_02a.csv`, `flag.csv` | Traitements intermédiaires |
| 04_02b-c | CSV | `04_02b_resolus.csv`, `04_02c_resolus.csv` | Resolus partiels |
| Manuelle | CSV | `corrections.csv` (trésor) | **POINT CRITIQUE** |
| 04_02e-04 | CSV/HTML | `04_02_resolus.csv`, `_04.html` | Finaux avant navigation |
| 05-10 | HTML | `_05.html`, `_merged.html` | Outputs publics |

---

## Points d'intervention manuelle (Résumé)

### Point #1 : flag.csv (généré, optionnel)
- **Généré par** : `04_02d_split_residuel.py`
- **Contient** : Entrées non résolues par automatisation
- **Nombre** : 0-800 entrées selon la complétude des schèmes YAML
- **Action** : Si non vide → `make_flag_review.py` propose revue interactive
- **Résultat** : Racines saisies → `corrections.csv`

### Point #2 : corrections.csv (pré-existant, peut être enrichi)
- **Nature** : Trésor manuel, persistant entre runs
- **Format** : CSV avec colonnes `id, mot_ar, ..., racine_decidee, ...`
- **Action** : Vous pouvez ajouter/modifier des racines directement
- **Utilisation** : Scripts 04_03-04 appliquent ces corrections au HTML final

---

## Dépendances critiques

### Avant de lancer 00_pipeline_A.py
- ✓ `docs/20260X_DiSBIAC_04.html` doit exister (produit par 00_pipeline.py)
- ✓ `travail/manuels/corrections.csv` doit exister (peut être vide)

### Avant les phases finales (05-10)
- ✓ `04_02_resolus.csv` complété
- ✓ Racines injectées dans `_04.html`

---

## Checklist d'exécution

```
[ ] 1. Lancer 00_pipeline.py
      python scripts/00_pipeline.py

[ ] 2. Vérifier docs/20260X_DiSBIAC_04.html produit

[ ] 3. Lancer 00_pipeline_A.py
      python scripts/00_pipeline_A.py

[ ] 4. SI flag.csv non vide :
      → make_flag_review.py lancé automatiquement
      → Saisir les racines à la main
      → Quitter (racines versées dans corrections.csv)

[ ] 5. SI flag.csv vide OU après traitement :
      → Pipeline B continue automatiquement (04_02e-04)
      → HTML 04 est mis à jour avec √

[ ] 6. Vérifier HTML final dans docs/20260X_DiSBIAC_04.html

[ ] 7. Lancer phases finales (05-10) via Pipeline A continuation
      → Produit 20260602_DiSBIAC_merged.html (final)
```

---

## Cas d'erreur / Debugging

### Q: flag.csv reste vide, mais je veux traiter manuellement ?
**A** : Ajoutez directement dans `travail/manuels/corrections.csv` avec le bon ID.

### Q: Une entrée a changé de racine entre deux runs ?
**A** : Modifiez dans `corrections.csv` (elle sera appliquée au prochain run).

### Q: Pourquoi y a-t-il 30 005 entrées dans le HTML final au lieu de 29 989 ?
**A** : Les 16 supplémentaires proviennent probablement de:
- Doublons structuraux du balisage
- Variantes du même mot dans différentes séquences

---

**Documentation générée** : Jean-Marc Guyetand + Claude
**Date** : Juin 2026

