# CLAUDE.md — Directives de collaboration

## Communication avant action

**RÈGLE CRITIQUE :** Avant toute modification de code, expliquez d'abord :
- **Quoi** : Qu'allez-vous modifier exactement ?
- **Où** : Dans quel(s) fichier(s) ?
- **Pourquoi** : Quelle est la raison technique de cette modification ?
- **Impact** : Quels fichiers générés ou comportements seront affectés ?

**NE PAS FAIRE :** Appliquer des modifications directement, puis expliquer après coup.

**EXEMPLE CORRECT :**
```
Trouvé un bug dans 04_02e_extract_root.py :
- Fichier : scripts/04_02e_extract_root.py (ligne 130-145)
- Problème : Fusion de seulement 2 sources (quad + pattern), mais omet les emprunts simples
- Solution : Ajouter une 3e source 04_01b_emprunts.csv
- Impact : Les emprunts seront désormais inclus dans 04_02_resolus.csv et marqués correctement
- Besoin de confirmation avant de procéder ?
```

## Contexte du projet

- **Source de données :** 20260602_DiSBIAC.odt
- **Pipeline :** 00_pipeline.py (étapes 01 → 04_01 → A → B → C)
- **Disques :** HDD interne (venv), SSD NTFS externe (projet)
- **Venv :** `/Users/jean-marcguyetand/venvs/disbiac` (Python 3.12.13)
- **Outils :** pandoc (via `/opt/homebrew/bin/pandoc`)

## Dépendances documentées

**Python packages** (requirements.txt) :
- beautifulsoup4==4.14.3
- PyYAML>=6.0
- nltk>=3.8

**Outils externes :**
- pandoc (Homebrew)
- osascript (système macOS)

